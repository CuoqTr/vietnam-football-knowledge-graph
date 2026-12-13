"""Check the two HTTP contracts and the verified 2-hop response."""

import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker
from neo4j.exceptions import ServiceUnavailable

from football_graph.chatbot import app as chatbot
from football_graph.chatbot.evidence import BASELINE, CorpusUnavailable, EvidenceGraph, csv_rows
from football_graph.chatbot.llm import LLMError, LLMPlanError


ROOT = Path(__file__).resolve().parents[1]
QUESTION = "Cầu thủ nào từng thi đấu cho cả CLB Huế và Thể Công – Viettel?"


async def post_json(path, payload):
    return await request_json("POST", path, payload)


async def request_json(method, path, payload=None, query_string=b""):
    messages = []
    sent = False

    async def receive():
        nonlocal sent
        if sent:
            return {"type": "http.disconnect"}
        sent = True
        body = json.dumps(payload).encode("utf-8") if payload is not None else b""
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        messages.append(message)

    await chatbot.app(
        {
            "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1",
            "method": method, "scheme": "http", "path": path, "root_path": "",
            "query_string": query_string, "headers": [(b"content-type", b"application/json")],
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


class NetworkOverviewApiTest(unittest.TestCase):
    def test_overview_keeps_directed_and_undirected_neo4j_edges(self):
        nodes = [{"id": "CLB00046", "name": "Hải Phòng", "entity_type": "Club"},
                 {"id": "P00413", "name": "Trịnh Hoa Hùng", "entity_type": "Person"},
                 {"id": "P00256", "name": "Nguyễn Trọng Huy", "entity_type": "Person"}]
        edges = [{"id": "E1", "source": "P00413", "target": "CLB00046", "relation": "PLAYED_FOR", "directed": True},
                 {"id": "E2", "source": "P00413", "target": "P00256", "relation": "TEAMMATE_AT_CLUB", "directed": False}]
        with patch.object(chatbot.graph, "_read", return_value=[{"nodes": nodes, "edges": edges}]):
            status, overview = asyncio.run(request_json("GET", "/api/network/overview"))
        self.assertEqual(status, 200)
        self.assertEqual(overview["dataset"], "vn_football_clean_20261109")
        self.assertEqual(overview["edges"], edges)
        self.assertEqual(overview["nodes"][0]["name"], "Hải Phòng")
        self.assertIsInstance(overview["nodes"][0]["x"], float)
        self.assertIsInstance(overview["nodes"][0]["pagerank"], float)

    def test_overview_reports_unavailable_neo4j(self):
        with patch.object(chatbot.graph, "_read", side_effect=ServiceUnavailable), self.assertLogs(chatbot.logger, "ERROR"):
            status, _ = asyncio.run(request_json("GET", "/api/network/overview"))
        self.assertEqual(status, 503)


class NodeProfileApiTest(unittest.TestCase):
    def get(self, node_id="CLB00046", path="/profile", query=b""):
        return asyncio.run(request_json("GET", f"/api/network/nodes/{node_id}{path}", query_string=query))

    def test_profile_returns_snapshot_metrics_and_filtered_relationship_page(self):
        row = {
            "node": {"id": "CLB00046", "name": "Hải Phòng", "entity_type": "Club"},
            "groups": [{"relation": "HEAD_COACH_OF", "total": 2}, {"relation": "PLAYED_FOR", "total": 4}],
            "neighbors": [{
                "node": {"id": "P00413", "name": "Trịnh Hoa Hùng", "entity_type": "Person"},
                "relation": "PLAYED_FOR", "outgoing": False,
                "relationship": {"id": "E003253", "directed": True, "start_time": "2021", "end_time": "2023",
                                 "evidence_url": "https://vi.wikipedia.org/w/index.php?oldid=71567088"},
            }],
        }
        with patch.object(chatbot.graph, "_read", return_value=[row]) as read:
            status, profile = self.get(query=b"relation=PLAYED_FOR&limit=1&offset=2")
        self.assertEqual(status, 200)
        self.assertEqual(read.call_args.kwargs, {"id": "CLB00046", "relation": "PLAYED_FOR", "offset": 2, "limit": 1})
        self.assertEqual(profile["node"]["name"], "Hải Phòng")
        self.assertEqual(profile["relation_counts"], row["groups"])
        self.assertEqual(profile["total"], 4)
        self.assertEqual(profile["next_offset"], 3)
        self.assertEqual(profile["neighbors"][0]["direction"], "incoming")
        self.assertEqual(profile["neighbors"][0]["relationship"], row["neighbors"][0]["relationship"])
        self.assertIn("in_degree", profile["metrics"])
        previous_status, previous_metrics = self.get(path="")
        self.assertEqual(previous_status, 200)
        self.assertEqual(set(previous_metrics), {"dataset", "total_nodes", "pagerank", "rank", "community", "kcore"})
        self.assertEqual(profile["metrics"]["pagerank"], previous_metrics["pagerank"])

    def test_profile_handles_node_without_metrics_or_neighbors(self):
        row = {"node": {"id": "TESTNODE", "name": "Test", "entity_type": "Club"}, "groups": [], "neighbors": []}
        with patch.object(chatbot.graph, "_read", return_value=[row]):
            status, profile = self.get(node_id="TESTNODE")
        self.assertEqual(status, 200)
        self.assertIsNone(profile["metrics"])
        self.assertEqual(profile["neighbors"], [])
        self.assertIsNone(profile["next_offset"])

    def test_profile_rejects_invalid_limit_and_returns_not_found(self):
        with patch.object(chatbot.graph, "_read", return_value=[]) as read:
            status, _ = self.get(query=b"limit=31")
            self.assertEqual(status, 422)
            read.assert_not_called()
            status, _ = self.get(node_id="TESTNODE")
        self.assertEqual(status, 404)

    def test_profile_reports_unavailable_neo4j(self):
        with patch.object(chatbot.graph, "_read", side_effect=ServiceUnavailable), self.assertLogs(chatbot.logger, "ERROR"):
            status, _ = self.get()
        self.assertEqual(status, 503)


if __name__ == "__main__":
    unittest.main()
