"""Run the frozen Phase 6 comparison and score the deployed QA API."""

import argparse
import hashlib
import json
import os
import platform
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from importlib.metadata import version
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator, FormatChecker
from pydantic import BaseModel, ConfigDict, ValidationError

from football_graph.chatbot.evidence import BASELINE, PHASE5_CORPUS, csv_rows, load_evidence_graph
from football_graph.chatbot.graph import normalize_entity_name
from slm_graphrag.corpus.build import BASELINE_MANIFEST, ROOT, checksum, read_json, read_jsonl, write_json, write_jsonl
from slm_graphrag.extraction.__main__ import endpoint_json
from slm_graphrag.retrieval.embedding import DEFAULT_MODEL_DIR, MODEL_SHA256, E5Embedder
from slm_graphrag.retrieval.neo4j_store import VECTOR_INDEX, Neo4jEvidenceStore, connect, database_name


CASES = ROOT / "evaluation/phase6/qa_cases.json"
SETTINGS = {"temperature": 0, "seed": 42, "max_tokens": 480}
K = 6
CONTEXT_BYTES = 4600
PROMPT = (
    "Bạn trả lời câu hỏi về hồ sơ bóng đá Việt Nam trong phạm vi snapshot. "
    "Chỉ dùng thông tin có trong ngữ cảnh. Nếu thiếu dữ kiện hoặc nguồn, trả insufficient_evidence cùng facts rỗng. "
    "Nếu người hỏi nêu tên chưa xác định được hoặc còn trùng tên trong ngữ cảnh, trả needs_clarification. "
    "Nếu trả answered, ghi những dữ kiện trực tiếp cần để chứng minh câu trả lời. "
    "Mỗi fact có subject là tên người, object là tên CLB hoặc đội tuyển, "
    "predicate là PLAYED_FOR, HEAD_COACH_OF, LOANED_TO, ASSISTANT_COACH_OF hoặc NATIONAL_TEAM_AFFILIATION. "
    "Dùng start_year, end_year bằng số hoặc null nếu nguồn để trống. Nguồn có một năm duy nhất được ghi ở cả hai đầu. "
    "Khi câu hỏi chỉ rõ một năm, từng cạnh cần có đủ hai mốc bao gồm năm đó. "
    "Câu hỏi 2-hop cần hai cạnh thi đấu. Câu 3-hop cần một cạnh thi đấu và hai cạnh tới cùng cấp đội tuyển "
    "của hai người khác nhau. Tôn trọng max_hops. source_ids chứa các ID đoạn thực sự hỗ trợ fact. Chỉ xuất JSON."
)


class Fact(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    subject: str
    predicate: str
    object: str
    start_year: int | None
    end_year: int | None
    source_ids: list[str]


class Prediction(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    status: str
    facts: list[Fact]


def integer_year(value):
    return int(value) if str(value).isdigit() else None


def compact_json(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def latency(values):
    values = sorted(values)
    if not values:
        return {}
    return {"median": round(median(values), 2), "p95": round(values[ceil(len(values) * 0.95) - 1], 2)}


def loopback(url):
    dest = urlsplit(url)
    if dest.scheme != "http" or dest.hostname not in {"localhost", "127.0.0.1", "::1"} or dest.username:
        raise ValueError("Evaluation endpoints must use HTTP loopback")


class Labels:
    def __init__(self, corpus, cases):
        graph = load_evidence_graph(corpus)
        self.proofs = {edge["Id"]: source for edge, source in graph.verified}
        self.nodes = graph.nodes
        self.edges = csv_rows(BASELINE / "vn_football_edges_clean.csv")
        self.aliases = defaultdict(set)
        for node_id, node in self.nodes.items():
            self.aliases[normalize_entity_name(node["Label"])].add(node_id)
        for aliases in (graph.clubs, graph.people):
            for alias, node_ids in aliases.items():
                self.aliases[alias].update(node_ids)
        for chunk in read_jsonl(corpus / "chunks.jsonl"):
            for node_id, proof in self.proofs.items():
                if proof["chunk_id"] == chunk["id"]:
                    for field in chunk["fields"]:
                        for link in field["wikilinks"]:
                            self.aliases[normalize_entity_name(link["label"])].add(self.edges[node_id]["Target"])
        for case in cases:
            for option in case["paths"]:
                if any(edge_id not in self.edges for edge_id in option):
                    raise ValueError(f"Unknown edge in {case['id']}")
                fully_covered = all(edge_id in self.proofs for edge_id in option)
                if fully_covered != (case["status"] == "answered"):
                    raise ValueError(f"Unexpected evidence coverage in {case['id']}")

    def edge_matches_fact(self, edge_id, fact):
        row = self.edges[edge_id]
        return (
            row["Source"] in self.aliases[normalize_entity_name(fact["subject"])]
            and row["Target"] in self.aliases[normalize_entity_name(fact["object"])]
            and row["relation"] == fact["predicate"]
            and integer_year(row["start_time"]) == fact["start_year"]
            and integer_year(row["end_time"]) == fact["end_year"]
        )

    def source_recall(self, case, source_ids):
        if case["status"] != "answered":
            return None
        alternatives = [{self.proofs[e]["id"] for e in path} for path in case["paths"]]
        return max(len(set(source_ids) & expected) / len(expected) for expected in alternatives)

    def assess_guess(self, case, prediction, available):
        facts = prediction["facts"]
        matched = [
            sorted(e for e in self.proofs if self.edge_matches_fact(e, fact)) for fact in facts
        ]
        correct_status = prediction["status"] == case["status"]
        supported = 0
        cited = 0
        for fact, candidates in zip(facts, matched, strict=True):
            expected = {self.proofs[e]["id"] for e in candidates}
            provided = set(fact["source_ids"])
            cited += bool(provided)
            supported += bool(provided) and provided <= set(available) and provided <= expected
        choices = list(map(frozenset, case["paths"]))
        found = {edges[0] for edges in matched if len(edges) == 1}
        predicted_answer = prediction["status"] == "answered"
        correct_facts = found in choices and len(facts) == len(found) if predicted_answer else not facts
        return {"correct": correct_status and correct_facts, "status": prediction["status"],
                "claims": len(facts), "cited_claims": cited, "supported_claims": supported, "matched": matched}

    def api_paths(self, response):
        node_ids = {node["id"] for node in response["nodes"]}
        edges = {row["id"]: row for row in response["edges"]}
        sources = {row["id"]: row for row in response["sources"]}
        paths = {}
        supported = set()
        for path in response["paths"]:
            assert len(path["steps"]) == path["hops"] == len(path["node_ids"]) - 1
            assert len(set(path["node_ids"])) == len(path["node_ids"])
            collected = set()
            path_edges = []
            for index, step in enumerate(path["steps"]):
                edge = edges[step["edge_id"]]
                base = self.edges[edge["id"]]
                assert (edge["source"], edge["target"], edge["relation"]) == (base["Source"], base["Target"], base["relation"])
                assert edge["directed"] and edge["evidence_status"] == base["evidence_status"]
                assert (edge["start_year"], edge["end_year"]) == (integer_year(base["start_time"]), integer_year(base["end_time"]))
                periods = edge["start_year"], edge["end_year"]
                query_year = response["scope"]["year"]
                assert query_year is None or (None not in periods and periods[0] <= query_year <= periods[1])
                pair = [edge["source"], edge["target"]]
                assert set(pair) <= node_ids
                if step["traversal"] == "reverse":
                    pair.reverse()
                assert pair == path["node_ids"][index:index + 2]
                gold_source = self.proofs[edge["id"]]
                assert edge["source_ids"] == [gold_source["id"]]
                assert sources[gold_source["id"]] == gold_source
                collected.update(edge["source_ids"])
                supported.add(edge["id"])
                path_edges.append(edge["id"])
            assert set(path["source_ids"]) == collected
            paths[path["id"]] = (tuple(path_edges), collected)
        assert set(edges) == supported
        assert set(sources) == {sid for _, items in paths.values() for sid in items}
        checked_claims = 0
        for claim in response["claims"]:
            claimed_paths = [paths[pid] for pid in claim["path_ids"]]
            assert set(claim["edge_ids"]) == {edge for edge_ids, _ in claimed_paths for edge in edge_ids}
            assert set(claim["source_ids"]) == {sid for _, items in claimed_paths for sid in items}
            assert claim["text"] in response["answer"]
            checked_claims += 1
        return {edge_ids for edge_ids, _ in paths.values()}, checked_claims


def pack(records):
    limited = []
    for row in records[:K]:
        if len(compact_json([*limited, row]).encode("utf-8")) <= CONTEXT_BYTES:
            limited.append(row)
    return limited


def payload_for(case):
    return {"question": case["question"], **{key: case[key] for key in ("year", "max_hops") if key in case}}


def graph_context(response, labels):
    ordered = {s["id"]: {"id": s["id"], "document": s["title"], "text": s["text"], "edges": []}
               for s in response["sources"]}
    for edge in response["edges"]:
        fact = {"subject": labels.nodes[edge["source"]]["Label"], "object": labels.nodes[edge["target"]]["Label"],
                "predicate": edge["relation"], "start_year": edge["start_year"], "end_year": edge["end_year"]}
        for source_id in edge["source_ids"]:
            ordered[source_id]["edges"].append(fact)
    return pack(list(ordered.values()))


def text_context(store, embedder, question):
    vector = embedder.encode("query: " + question)
    records = store.read("""
        CALL db.index.vector.queryNodes($index,64,$vector) YIELD node,score
        WHERE node.corpus_id=$corpus
        MATCH (node)-[:PART_OF_DOCUMENT]->(document:RAGDocumentV1 {corpus_id:$corpus})
        RETURN node.id AS id,document.title AS document,
               CASE WHEN node.kind='infobox' THEN node.quote ELSE node.text END AS text
        ORDER BY score DESC,id LIMIT 6
    """, index=VECTOR_INDEX, vector=vector, corpus=store.corpus)
    return pack(records)


def compare_model(args, case, method, context, labels, retrieval_ms=0, entities=()):
    began = perf_counter()
    context_payload = {"chunks": context}
    if entities:
        context_payload["resolved_entities"] = [{"mention": e["mention"], "status": e["status"]} for e in entities]
    prompt_context = compact_json(context_payload) if context or entities else ""
    messages = [
        {"role": "system", "content": PROMPT},
        {"role": "user", "content": compact_json(payload_for(case)) + ("\nNgữ cảnh: " + prompt_context if prompt_context else "")},
    ]
    available = [item["id"] for item in context]
    base = {"id": case["id"], "method": method, "group": case["group"], "split": case["split"],
            "gold_status": case["status"], "context_bytes": len(prompt_context.encode("utf-8")),
            "retrieval_ms": retrieval_ms, "context_ids": available, "source_recall_at_6": labels.source_recall(case, available)}
    raw, usage = None, {}
    try:
        reply = endpoint_json(args.model_url, "/chat/completions", os.getenv("EXTRACTION_API_KEY", "ollama"), {
            "model": args.model, **SETTINGS, "messages": messages,
            "response_format": {"type": "json_schema", "json_schema": {
                "name": "phase6_comparison", "strict": True, "schema": Prediction.model_json_schema(),
            }},
        })
        usage = reply.get("usage", {})
        raw = reply["choices"][0]["message"]["content"]
        prediction = Prediction.model_validate_json(raw).model_dump()
        assessed = labels.assess_guess(case, prediction, available)
    except (URLError, TimeoutError, ValidationError, KeyError, IndexError) as error:
        assessed = {"correct": False, "status": "error", "error_type": type(error).__name__, "error": str(error)[:300]}
    return {**base, **assessed, "prediction": raw, "prompt_tokens": usage.get("prompt_tokens"),
            "completion_tokens": usage.get("completion_tokens"), "generation_ms": round((perf_counter() - began) * 1000, 2)}


def deployed(args, validator, case, labels):
    began = perf_counter()
    response = empty_response = {"sources": [], "edges": [], "entities": []}
    base = {"id": case["id"], "method": "deployed_api", "group": case["group"], "split": case["split"],
            "gold_status": case["status"]}
    try:
        response = endpoint_json(args.api_url, "/api/v1/ask", "", payload_for(case))
        validator.validate(response)
        assert response["scope"]["corpus_id"] == args.corpus.name
        paths, grounded_claims = labels.api_paths(response)
        matches = paths & set(map(tuple, case["paths"]))
        path_ok = bool(matches) and paths <= set(map(tuple, case["paths"])) if case["status"] == "answered" else not paths
        source_ids = [source["id"] for source in response["sources"]]
        row = {"correct": response["status"] == case["status"] and path_ok, "status": response["status"],
               "source_recall_at_6": labels.source_recall(case, source_ids[:K]), "eligible_path_found": bool(matches),
               "valid_contract": True, "valid_provenance": True, "claims": len(response["claims"]),
               "cited_claims": grounded_claims, "supported_claims": grounded_claims, "answer": response["answer"],
               "response_paths": sorted(paths), "source_ids": source_ids, "timings": response["timings"],
               "warnings": response["warnings"]}
    except (HTTPError, URLError, TimeoutError, AssertionError, KeyError, ValueError) as error:
        row = {"correct": False, "status": "error", "error_type": type(error).__name__, "error": str(error)[:300]}
        response = empty_response
    return {**base, **row, "wall_ms": round((perf_counter() - began) * 1000, 2)}, response


def summarize(rows):
    report = {}
    for method in sorted({row["method"] for row in rows}):
        subset = [row for row in rows if row["method"] == method]
        answered = [row for row in subset if row["gold_status"] == "answered"]
        abstain = [row for row in subset if row["gold_status"] != "answered"]
        groups = {name: [row for row in subset if row["group"] == name] for name in sorted({row["group"] for row in subset})}
        recalls = [row["source_recall_at_6"] for row in answered if row.get("source_recall_at_6") is not None]
        report[method] = {
            "correct": sum(row["correct"] for row in subset), "n": len(subset),
            "answerable_correct": sum(row["correct"] for row in answered), "answerable_n": len(answered),
            "refusals_correct": sum(row["correct"] for row in abstain), "refusals_n": len(abstain),
            "false_refusals": sum(row["status"] in {"needs_clarification", "insufficient_evidence"} for row in answered),
            "groups": {name: {"correct": sum(row["correct"] for row in group), "n": len(group)}
                       for name, group in groups.items()},
            "source_recall_at_6": round(sum(recalls) / len(recalls), 4) if recalls else None,
            "claims": sum(row.get("claims", 0) for row in subset),
            "cited_claims": sum(row.get("cited_claims", 0) for row in subset),
            "supported_claims": sum(row.get("supported_claims", 0) for row in subset),
            "errors": sum(row["status"] == "error" for row in subset),
            "latency_ms": latency([row["wall_ms"] if "wall_ms" in row else row["generation_ms"] + row["retrieval_ms"]
                                   for row in subset]),
            "retrieval_ms": latency([row.get("retrieval_ms", row.get("timings", {}).get("retrieve_ms"))
                                    for row in subset if row.get("retrieval_ms", row.get("timings", {}).get("retrieve_ms")) is not None]),
            "generation_ms": latency([row.get("generation_ms", row.get("timings", {}).get("generate_ms"))
                                     for row in subset if row.get("generation_ms", row.get("timings", {}).get("generate_ms")) is not None]),
            "prompt_tokens": latency([row["prompt_tokens"] for row in subset if row.get("prompt_tokens") is not None]),
            "context_bytes": latency([row["context_bytes"] for row in subset if "context_bytes" in row]),
        }
    return report


def run(args):
    for url in (args.api_url, args.model_url):
        loopback(url)
    cases = read_json(args.cases)
    labels = Labels(args.corpus, cases)
    schema = read_json(ROOT / "contracts/qa_v1.schema.json")
    validator = Draft202012Validator({"$defs": schema["$defs"], "$ref": "#/$defs/response"}, format_checker=FormatChecker())
    manifest_path = args.corpus / "manifest.json"
    code = ["slm_graphrag/evaluate.py", "slm_graphrag/retrieval/neo4j_store.py", "football_graph/chatbot/app.py",
            "football_graph/chatbot/temporal.py", "football_graph/chatbot/evidence.py",
            "football_graph/chatbot/evidence_neo4j.py", "football_graph/chatbot/graph.py", "contracts/qa_v1.schema.json"]
    versions = {package: version(package) for package in ("neo4j", "onnxruntime", "tokenizers", "pydantic", "fastapi")}
    commit = None
    if (ROOT / ".git").exists():
        commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    args.output.mkdir(parents=True, exist_ok=False)
    rows = []
    with connect() as driver:
        store = Neo4jEvidenceStore(driver, database_name(), read_json(manifest_path)["corpus_id"])
        neo = store.check(checksum(manifest_path))
        embedder = E5Embedder(DEFAULT_MODEL_DIR)
        for case in cases:
            deployed_row, response = deployed(args, validator, case, labels)
            tested = [deployed_row]
            if case["split"] == "test":
                began = perf_counter()
                text = text_context(store, embedder, case["question"])
                text_ms = round((perf_counter() - began) * 1000, 2)
                graph_ms = response.get("timings", {}).get("retrieve_ms") or 0
                tested.extend([
                    compare_model(args, case, "slm", [], labels),
                    compare_model(args, case, "text_rag", text, labels, text_ms),
                    compare_model(args, case, "graph_rag", graph_context(response, labels), labels, graph_ms,
                                  entities=response["entities"]),
                ])
            rows.extend(tested)
            print(case["id"], " ".join(f"{row['method']}={row['status']}/{row['correct']}" for row in tested), flush=True)
    write_jsonl(args.output / "qa_results.jsonl", rows)
    report = {
        "run_id": args.output.name, "timestamp_utc": datetime.now(timezone.utc).isoformat(), "commit": commit,
        "source_sha256": {path: checksum(ROOT / path) for path in code},
        "baseline_sha256": read_json(BASELINE_MANIFEST)["csv_sha256"], "corpus_manifest_sha256": checksum(manifest_path),
        "case_manifest_sha256": checksum(args.cases), "protocol_sha256": checksum(CASES.parent / "protocol.md"),
        "neo4j": neo, "versions": versions, "platform": platform.platform(), "python": platform.python_version(),
        "cpu": platform.processor(), "model": args.model, "weights_sha256": checksum(args.weights),
        "embedding_sha256": MODEL_SHA256, "prompt_sha256": hashlib.sha256(PROMPT.encode("utf-8")).hexdigest(),
        "generator": SETTINGS, "retrieval": {"k": K, "context_budget_bytes_for_chunks": CONTEXT_BYTES},
        "coverage_gaps": [case["id"] for case in cases if case.get("reason") == "coverage_gap"],
        "dev": summarize([row for row in rows if row["split"] == "dev"]),
        "test": summarize([row for row in rows if row["split"] == "test"]),
        "result_sha256": checksum(args.output / "qa_results.jsonl"),
    }
    write_json(args.output / "qa_report.json", report)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cases", type=Path, default=CASES)
    parser.add_argument("--corpus", type=Path, default=PHASE5_CORPUS)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--api-url", default="http://127.0.0.1:8012")
    parser.add_argument("--model-url", default="http://127.0.0.1:11434/v1")
    parser.add_argument("--model", default="qwen2.5:7b")
    parser.add_argument("--weights", type=Path, required=True)
    run(parser.parse_args())
