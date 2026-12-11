"""Run the independent three-hop cases with their reviewed Wikipedia sources."""

import asyncio
import json
import unittest
from pathlib import Path
from unittest.mock import patch

from jsonschema import Draft202012Validator, FormatChecker

from football_graph.chatbot import app as chatbot
from football_graph.chatbot.evidence import BASELINE, EvidenceGraph, csv_rows
from slm_graphrag.corpus.phase5 import linked_years
from test_chatbot_evidence_api import post_json


ROOT = Path(__file__).resolve().parents[1]
QA = ROOT / "evaluation/phase6"
DIRECTIONS = ("reverse", "forward", "reverse")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


class ThreeHopQATest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = load_json(QA / "qa_3hop_cases.json")
        cls.gold = load_json(QA / "qa_3hop_gold_sources.json")
        cls.edges = csv_rows(BASELINE / "vn_football_edges_clean.csv")
        nodes = csv_rows(BASELINE / "vn_football_nodes_clean.csv")
        cls.graph = EvidenceGraph("qa-3hop", nodes, [
            (cls.edges[edge_id], {
                "id": row["id"], "chunk_id": row["id"], "document_id": row["document_id"],
                "title": row["title"], "language": "vi", "section": "Infobox", "kind": "infobox",
                "revision_id": row["revision_id"], "url": row["source_url"], "text": row["text"],
            }) for edge_id, row in cls.gold.items()
        ])
        schema = load_json(ROOT / "contracts/qa_v1.schema.json")
        cls.validator = Draft202012Validator(
            {"$defs": schema["$defs"], "$ref": "#/$defs/response"}, format_checker=FormatChecker(),
        )

    def test_gold_references_match_snapshot_and_exclude_development_edges(self):
        pilot = load_json(QA / "qa_cases.json")
        development_edges = {edge for case in pilot if case["split"] == "dev" for path in case["paths"] for edge in path}
        self.assertTrue(self.gold.keys().isdisjoint(development_edges))
        self.assertTrue({case["id"] for case in self.cases}.isdisjoint(case["id"] for case in pilot))
        self.assertEqual({case["split"] for case in self.cases}, {"test"})
        self.assertEqual(set(self.gold), {edge for case in self.cases for path in case["paths"] for edge in path})
        for edge_id, row in self.gold.items():
            with self.subTest(edge=edge_id):
                edge = self.edges[edge_id]
                self.assertEqual(
                    (row["source"], row["target"], row["predicate"], row["start_time"], row["end_time"], row["source_url"]),
                    tuple(edge[key] for key in ("Source", "Target", "relation", "start_time", "end_time", "evidence_url")),
                )
                self.assertEqual(row["source_url"], f"https://vi.wikipedia.org/w/index.php?oldid={row['revision_id']}")
                fields = [line.removeprefix("| ").split(" = ", 1) for line in row["text"].splitlines()]
                self.assertEqual([name for name, _ in fields], row["fields"])
                self.assertEqual(linked_years(fields[0][1]), (row["start_time"], row["end_time"]))

    def assert_answer(self, body, case):
        self.assertEqual(body["status"], case["status"])
        paths = {tuple(step["edge_id"] for step in path["steps"]) for path in body["paths"]}
        self.assertEqual(paths, set(map(tuple, case["paths"])))
        expected_edges = set().union(*case["paths"])
        edges = {row["id"]: row for row in body["edges"]}
        sources = {row["id"]: row for row in body["sources"]}
        self.assertEqual(set(edges), expected_edges)
        self.assertEqual(set(sources), {self.gold[edge_id]["id"] for edge_id in expected_edges})
        for path in body["paths"]:
            self.assertEqual(path["hops"], 3)
            self.assertEqual(len(set(path["node_ids"])), 4)
            self.assertEqual(path["node_ids"][0], case["club_id"])
            self.assertEqual(tuple(step["traversal"] for step in path["steps"]), DIRECTIONS)
            path_source_ids = set()
            for index, step in enumerate(path["steps"]):
                edge = edges[step["edge_id"]]
                gold = self.gold[edge["id"]]
                source = sources[gold["id"]]
                self.assertEqual(edge["source_ids"], [gold["id"]])
                self.assertEqual((edge["source"], edge["target"], edge["relation"]),
                                 (gold["source"], gold["target"], gold["predicate"]))
                endpoints = [gold["source"], gold["target"]]
                if step["traversal"] == "reverse":
                    endpoints.reverse()
                self.assertEqual(path["node_ids"][index:index + 2], endpoints)
                self.assertEqual((edge["start_year"], edge["end_year"]), (int(gold["start_time"]), int(gold["end_time"])))
                self.assertLessEqual(edge["start_year"], case["expected_year"])
                self.assertLessEqual(case["expected_year"], edge["end_year"])
                self.assertEqual((source["revision_id"], source["url"], source["text"]),
                                 (gold["revision_id"], gold["source_url"], gold["text"]))
                path_source_ids.add(source["id"])
            self.assertEqual(set(path["source_ids"]), path_source_ids)

    def test_evidence_route_answers_held_out_paths_and_checks_year_bounds(self):
        with patch.object(chatbot, "evidence_graph", return_value=self.graph):
            for case in self.cases:
                with self.subTest(case=case["id"]):
                    payload = {key: case[key] for key in ("question", "year") if key in case}
                    status, body = asyncio.run(post_json("/api/v1/ask", payload))
                    self.assertEqual(status, 200)
                    self.validator.validate(body)
                    self.assertEqual(body["scope"]["year"], case["expected_year"])
                    self.assertEqual([row["id"] for row in body["entities"]], [case["club_id"]])
                    self.assert_answer(body, case)

    def test_automatic_route_answers_cases_with_inline_years(self):
        with patch.object(chatbot, "evidence_graph", return_value=self.graph):
            for case in (row for row in self.cases if "year" not in row):
                with self.subTest(case=case["id"]):
                    status, body = asyncio.run(post_json("/api/chat", {"question": case["question"]}))
                    self.assertEqual(status, 200)
                    self.assertEqual(body["intent"], "shared_team_path")
                    self.assert_answer(body, case)
