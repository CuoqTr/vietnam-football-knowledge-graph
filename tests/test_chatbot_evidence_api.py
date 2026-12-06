"""Check the two HTTP contracts and the verified 2-hop response."""

import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from football_graph.chatbot import app as chatbot
from football_graph.chatbot.evidence import BASELINE, CorpusUnavailable, EvidenceGraph, csv_rows
from football_graph.chatbot.llm import LLMError, LLMPlanError


ROOT = Path(__file__).resolve().parents[1]
QUESTION = "Cầu thủ nào từng thi đấu cho cả CLB Huế và Thể Công – Viettel?"


async def post_json(path, payload):
    messages = []
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        return {"type": "http.request", "body": json.dumps(payload).encode("utf-8"), "more_body": False}

    async def send(message):
        messages.append(message)

    await chatbot.app(
        {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": "POST", "scheme": "http", "path": path, "root_path": "",
            "query_string": b"", "headers": [(b"content-type", b"application/json")],
        },
        receive, send,
    )
    body = b"".join(message.get("body", b"") for message in messages)
    return messages[0]["status"], json.loads(body)


class EvidenceApiTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        contract = json.loads((ROOT / "contracts/qa_v1.schema.json").read_text(encoding="utf-8"))
        cls.validators = {
            key: Draft202012Validator(
                {"$defs": contract["$defs"], "$ref": f"#/$defs/{key}"}, format_checker=FormatChecker(),
            )
            for key in ("response", "error")
        }
        mock = json.loads((ROOT / "contracts/examples/answered.json").read_text(encoding="utf-8"))["response"]
        nodes = csv_rows(BASELINE / "vn_football_nodes_clean.csv")
        edges = csv_rows(BASELINE / "vn_football_edges_clean.csv")
        cls.graph = EvidenceGraph(
            "test-corpus", nodes, [(edges[row["id"]], source)
                                   for row, source in zip(mock["edges"], mock["sources"], strict=True)],
        )

    def ask(self, payload):
        with patch.object(chatbot, "evidence_graph", return_value=self.graph):
            return asyncio.run(post_json("/api/v1/ask", payload))

    def test_answer_contains_direction_and_evidence_for_each_edge(self):
        status, body = self.ask({"question": QUESTION})
        self.assertEqual(status, 200)
        self.validators["response"].validate(body)
        self.assertIn("Vũ Văn Quyết", body["answer"])
        self.assertEqual(body["scope"]["completeness"], "partial")
        self.assertEqual([step["traversal"] for step in body["paths"][0]["steps"]], ["reverse", "forward"])
        self.assertEqual([edge["id"] for edge in body["edges"]], ["E003545", "E003546"])
        self.assertEqual(len(body["sources"]), 2)
        self.assertEqual({source["revision_id"] for source in body["sources"]}, {"75624361"})
        self.assertEqual(body["claims"][0]["source_ids"], body["paths"][0]["source_ids"])

    def test_filters_unknown_club_and_nonoverlapping_year(self):
        cases = [
            ({"question": "Cầu thủ nào từng thi đấu cho cả Huế và CLB Không Có?"}, "needs_clarification"),
            ({"question": QUESTION, "year": 2023}, "insufficient_evidence"),
            ({"question": QUESTION, "max_hops": 1}, "insufficient_evidence"),
        ]
        for payload, expected in cases:
            with self.subTest(payload=payload):
                status, body = self.ask(payload)
                self.assertEqual(status, 200)
                self.validators["response"].validate(body)
                self.assertEqual(body["status"], expected)
                self.assertEqual(body["sources"], [])

    def test_http_errors_follow_evidence_contract(self):
        status, body = self.ask({"question": QUESTION, "max_hops": 4})
        self.assertEqual(status, 422)
        self.validators["error"].validate(body)
        self.assertEqual(body["error"]["code"], "invalid_request")
        with patch.object(chatbot, "evidence_graph", side_effect=CorpusUnavailable):
            with self.assertLogs(chatbot.logger, level="ERROR"):
                status, body = asyncio.run(post_json("/api/v1/ask", {"question": QUESTION}))
        self.assertEqual(status, 503)
        self.validators["error"].validate(body)
        self.assertEqual(body["error"]["code"], "upstream_unavailable")

    def test_legacy_chat_still_uses_its_existing_response(self):
        plan = {"intent": "career", "entity": "Vũ Văn Quyết", "second_entity": None}
        result = {"evidence": [], "suggestions": []}
        with patch.object(chatbot.llm, "plan", return_value=plan), patch.object(
            chatbot.graph, "retrieve", return_value=result,
        ):
            status, body = asyncio.run(post_json("/api/chat", {"question": "Sự nghiệp Vũ Văn Quyết?"}))
        self.assertEqual(status, 200)
        self.assertEqual(body["intent"], "career")
        self.assertEqual(body["evidence"], [])
        self.assertNotIn("schema_version", body)

    def test_legacy_chat_asks_for_details_when_model_cannot_plan(self):
        with patch.object(chatbot.llm, "plan", side_effect=LLMPlanError("Missing name")), patch.object(
            chatbot.graph, "retrieve",
        ) as retrieve:
            status, body = asyncio.run(post_json("/api/chat", {"question": "Hai người này là ai?"}))
        self.assertEqual(status, 200)
        self.assertEqual(body["intent"], "clarify")
        self.assertEqual(body["evidence"], [])
        retrieve.assert_not_called()

    def test_legacy_chat_preserves_upstream_failures_as_502(self):
        with patch.object(chatbot.llm, "plan", side_effect=LLMError("Unavailable")):
            with self.assertLogs(chatbot.logger, level="WARNING"):
                status, body = asyncio.run(post_json("/api/chat", {"question": "Sự nghiệp Vũ Văn Quyết?"}))
        self.assertEqual(status, 502)
        self.assertEqual(body["detail"], "Unavailable")

    def test_legacy_chat_routes_two_clubs_to_evidence(self):
        with patch.object(chatbot, "evidence_graph", return_value=self.graph), patch.object(
            chatbot.llm, "plan",
        ) as plan:
            status, body = asyncio.run(post_json("/api/chat", {"question": QUESTION}))
        self.assertEqual(status, 200)
        self.assertEqual(body["intent"], "players_for_both_clubs")
        self.assertEqual(len(body["sources"]), 2)
        self.assertEqual(body["paths"][0]["hops"], 2)
        plan.assert_not_called()

    def test_two_club_baseline_results_are_only_used_in_automatic_chat(self):
        question = "Ai từng thi đấu cho Hà Nội và Hải Phòng?"
        evidence = [{
            "kind": "path",
            "nodes": [{"name": name} for name in ("Hà Nội", "Cầu thủ thử nghiệm", "Hải Phòng")],
            "edges": [{"evidence_url": "https://vi.wikipedia.org/w/index.php?oldid=123"}],
        }]
        with patch.object(chatbot, "evidence_graph", return_value=self.graph), patch.object(
            chatbot.graph, "players_for_both_clubs", return_value=evidence,
        ) as find_players:
            status, body = asyncio.run(post_json("/api/chat", {"question": question}))
            strict_status, strict = self.ask({"question": question})

        self.assertEqual((status, strict_status), (200, 200))
        self.assertIn("Cầu thủ thử nghiệm", body["answer"])
        self.assertEqual(body["paths"], [])
        self.assertEqual(body["evidence"], evidence)
        self.assertEqual(len(body["sources"]), 1)
        self.assertEqual(strict["status"], "insufficient_evidence")
        self.assertEqual(strict["sources"], [])
        find_players.assert_called_once_with("CLB00038", "CLB00046", None)

    def test_automatic_chat_keeps_the_year_in_the_baseline_query(self):
        with patch.object(chatbot, "evidence_graph", return_value=self.graph), patch.object(
            chatbot.graph, "players_for_both_clubs", return_value=[],
        ) as find_players:
            status, body = asyncio.run(post_json(
                "/api/chat", {"question": "Ai từng thi đấu cho Hà Nội và Hải Phòng năm 1900?"},
            ))
        self.assertEqual(status, 200)
        self.assertEqual(body["evidence"], [])
        self.assertEqual(body["sources"], [])
        find_players.assert_called_once_with("CLB00038", "CLB00046", 1900)


if __name__ == "__main__":
    unittest.main()
