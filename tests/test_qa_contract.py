"""Check the three chatbot fixtures against the contract and baseline graph."""

import csv
import json
import unittest
from copy import deepcopy
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from jsonschema import Draft202012Validator, FormatChecker


ROOT = Path(__file__).resolve().parents[1]
CONTRACT = ROOT / "contracts"
BASELINE = ROOT / "football_graph" / "cleaned_2026_11_09"
DATASET = "vn_football_clean_20261109"
STATES = ("answered", "needs_clarification", "insufficient_evidence")


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def baseline_by_id(name):
    with (BASELINE / name).open(encoding="utf-8-sig", newline="") as file:
        return {row["Id"]: row for row in csv.DictReader(file)}


class QaContractTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        schema = load_json(CONTRACT / "qa_v1.schema.json")
        Draft202012Validator.check_schema(schema)
        cls.validators = {
            name: Draft202012Validator(
                {"$defs": schema["$defs"], "$ref": f"#/$defs/{name}"},
                format_checker=FormatChecker(),
            )
            for name in ("request", "response", "error")
        }
        cls.fixtures = {
            state: load_json(CONTRACT / "examples" / f"{state}.json") for state in STATES
        }
        cls.nodes = baseline_by_id("vn_football_nodes_clean.csv")
        cls.edges = baseline_by_id("vn_football_edges_clean.csv")

    def test_examples_validate_and_scope_matches_the_request(self):
        request_fields = {"max_hops": 3, "top_k": 8, "year": None, "evidence_policy": "source_supported"}
        for state, example in self.fixtures.items():
            with self.subTest(state=state):
                self.assertIs(example["mock"], True)
                request, response = example["request"], example["response"]
                self.validators["request"].validate(request)
                self.validators["response"].validate(response)
                self.assertEqual(response["status"], state)
                self.assertEqual(response["scope"]["dataset"], DATASET)
                for key, default in request_fields.items():
                    self.assertEqual(response["scope"][key], request.get(key, default))
                for entity in response["entities"]:
                    if entity["id"] is not None:
                        self.assertEqual(entity["entity_type"], self.nodes[entity["id"]]["entity_type"])
                    for candidate in entity["candidates"]:
                        node = self.nodes[candidate["id"]]
                        self.assertEqual(
                            (candidate["name"], candidate["entity_type"]),
                            (node["Label"], node["entity_type"]),
                        )

    def test_answer_walks_baseline_edges_and_cites_both_sources(self):
        response = self.fixtures["answered"]["response"]
        maps = {
            key: {item["id"]: item for item in response[key]}
            for key in ("nodes", "edges", "paths", "sources", "claims")
        }
        for key, items in maps.items():
            self.assertEqual(len(items), len(response[key]), f"Duplicate {key} ID")
        for node in maps["nodes"].values():
            baseline = self.nodes[node["id"]]
            self.assertEqual((node["name"], node["entity_type"]), (baseline["Label"], baseline["entity_type"]))
            self.assertEqual(node["dataset"], DATASET)
        for edge in maps["edges"].values():
            baseline = self.edges[edge["id"]]
            self.assertIn(edge["source"], maps["nodes"])
            self.assertIn(edge["target"], maps["nodes"])
            self.assertEqual(edge["dataset"], DATASET)
            for field, csv_field in (
                ("source", "Source"), ("target", "Target"), ("relation", "relation"),
                ("evidence_status", "evidence_status"),
            ):
                self.assertEqual(edge[field], baseline[csv_field])
            self.assertEqual(edge["directed"], baseline["Type"] == "Directed")
            self.assertEqual(edge["start_year"], int(baseline["start_time"]))
            self.assertEqual(edge["end_year"], int(baseline["end_time"]))
            for source_id in edge["source_ids"]:
                source = maps["sources"][source_id]
                self.assertEqual(source["url"], baseline["evidence_url"])
                self.assertEqual(parse_qs(urlsplit(source["url"]).query)["oldid"], [source["revision_id"]])
        for path in maps["paths"].values():
            source_ids = set()
            self.assertLessEqual(path["hops"], response["scope"]["max_hops"])
            for a, b, step in zip(path["node_ids"][:-1], path["node_ids"][1:], path["steps"], strict=True):
                edge = maps["edges"][step["edge_id"]]
                endpoints = (edge["source"], edge["target"])
                self.assertEqual((a, b), endpoints if step["traversal"] == "forward" else endpoints[::-1])
                source_ids.update(edge["source_ids"])
            self.assertEqual(source_ids, set(path["source_ids"]))
        for claim in maps["claims"].values():
            cited_edges = {
                step["edge_id"]
                for path_id in claim["path_ids"]
                for step in maps["paths"][path_id]["steps"]
            }
            self.assertEqual(set(claim["edge_ids"]), cited_edges)
            sources = {
                source_id
                for edge_id in claim["edge_ids"]
                for source_id in maps["edges"][edge_id]["source_ids"]
            }
            self.assertEqual(set(claim["source_ids"]), sources)
            self.assertGreaterEqual(len(sources), 2)

    def test_rejects_invalid_request_values(self):
        for data in (
            {"question": "  \t"},
            {"question": "a" * 1001},
            {"question": "Ai?", "max_hops": 4},
            {"question": "Ai?", "top_k": 0},
            {"question": "Ai?", "top_k": 21},
            {"question": "Ai?", "year": "2025"},
            {"question": "Ai?", "evidence_policy": "all_edges"},
        ):
            with self.subTest(data=data):
                self.assertFalse(self.validators["request"].is_valid(data))

    def test_rejects_inconsistent_answer_and_truncation(self):
        response = deepcopy(self.fixtures["answered"]["response"])
        response["scope"]["truncated"] = True
        self.assertFalse(self.validators["response"].is_valid(response))
        response["scope"]["completeness"] = "partial"
        self.validators["response"].validate(response)
        response["paths"][0]["steps"].pop()
        self.assertFalse(self.validators["response"].is_valid(response))
        response = deepcopy(self.fixtures["answered"]["response"])
        response["sources"] = []
        self.assertFalse(self.validators["response"].is_valid(response))

    def test_transport_failure_has_separate_contract(self):
        failure = {
            "schema_version": "1.0",
            "request_id": "test-timeout",
            "error": {"code": "upstream_timeout", "message": "Dịch vụ truy xuất phản hồi quá thời hạn."},
        }
        self.validators["error"].validate(failure)
        self.assertFalse(self.validators["response"].is_valid(failure))
        self.assertFalse(self.validators["error"].is_valid(self.fixtures["insufficient_evidence"]["response"]))


if __name__ == "__main__":
    unittest.main()
