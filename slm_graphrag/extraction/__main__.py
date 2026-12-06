"""Run a local SLM extraction batch with source checks and a review queue."""

import argparse
import csv
import json
import os
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from pydantic import ValidationError

from slm_graphrag.corpus.build import (
    BASELINE, BASELINE_MANIFEST, ROOT, checksum, read_json, read_jsonl, write_json, write_jsonl,
)
from .grounding import EntityLinker, Extraction, ground_extraction, rule_compare


PROMPT_VERSION = "phase3-extraction-vi-v2"
PROMPT_PATH = ROOT / "prompts" / "phase3_extraction_vi.txt"
DEFAULT_CORPUS = ROOT / "runtime" / "phase2" / "vnfootball_rag_v1"
DEFAULT_CASES = ROOT / "evaluation" / "phase3" / "dev_cases.json"
MODEL_SETTINGS = {
    "temperature": 0, "max_tokens": 500, "seed": 42,
    "response_format": {
        "type": "json_schema",
        "json_schema": {"name": "football_extraction", "schema": Extraction.model_json_schema(), "strict": True},
    },
}


def checked_csv(path, expected_hash):
    if checksum(path) != expected_hash:
        raise ValueError(f"Baseline SHA-256 does not match: {path}")
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def load_inputs(corpus, cases_path):
    baseline = read_json(BASELINE_MANIFEST)
    manifest = read_json(corpus / "manifest.json")
    if manifest["dataset"] != baseline["dataset"] or manifest["baseline_sha256"] != baseline["csv_sha256"]:
        raise ValueError("Corpus comes from a different baseline")
    outputs = {}
    for name in ("documents.jsonl", "chunks.jsonl"):
        path = corpus / name
        if checksum(path) != manifest["files_sha256"][name]:
            raise ValueError(f"Corpus SHA-256 does not match: {path}")
        outputs[name] = {row["id"]: row for row in read_jsonl(path)}
    nodes_file = "vn_football_nodes_clean.csv"
    edges_file = "vn_football_edges_clean.csv"
    nodes = checked_csv(BASELINE / nodes_file, baseline["csv_sha256"][nodes_file])
    edges = checked_csv(BASELINE / edges_file, baseline["csv_sha256"][edges_file])
    edge_index = defaultdict(list)
    for edge in edges:
        years = tuple(int(edge[key]) if edge[key].isdigit() else None for key in ("start_time", "end_time"))
        edge_index[(edge["Source"], edge["relation"], edge["Target"], *years)].append(edge["Id"])

    cases = []
    seen = set()
    for request in read_json(cases_path):
        identifier = request["id"]
        if identifier in seen:
            raise ValueError(f"Duplicate case ID: {identifier}")
        seen.add(identifier)
        chunk = outputs["chunks.jsonl"][request["chunk_id"]]
        document = outputs["documents.jsonl"][chunk["document_id"]]
        text = request.get("excerpt", chunk["text"])
        if not text.strip() or (text != chunk["text"] and chunk["text"].count(text) != 1):
            raise ValueError(f"Excerpt must identify one exact source span: {identifier}")
        if chunk["source_url"] != document["source_url"] or chunk["revision_id"] != document["revision_id"]:
            raise ValueError(f"Chunk provenance does not match its source document: {identifier}")
        cases.append({
            **request, "chunk": chunk, "document": document, "text": text,
            "offset": chunk["normalized_span"]["start"] + chunk["text"].index(text),
        })
    if not cases:
        raise ValueError("No extraction cases selected")
    return manifest, cases, EntityLinker({row["Id"]: row for row in nodes}), edge_index


def endpoint_json(base_url, path, api_key, payload=None):
    body = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    request = Request(
        base_url.rstrip("/") + path, data=body,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=90) as response:
        return json.load(response)


def model_extract(args, api_key, prompt, case):
    kind = case["chunk"]["kind"]
    user_input = f"Loại nguồn: {kind}\n"
    if kind == "infobox":
        user_input += f"Tiêu đề tài liệu: {case['document']['title']}\n"
    user_input += f"Văn bản:\n{case['text']}"
    return endpoint_json(args.endpoint, "/chat/completions", api_key, {
        "model": args.model, **MODEL_SETTINGS,
        "messages": [{"role": "system", "content": prompt}, {"role": "user", "content": user_input}],
    })


def metrics(tallies):
    correct, predicted, gold = (tallies[key] for key in ("correct", "predicted", "gold"))
    precision = correct / predicted if predicted else 0.0
    recall = correct / gold if gold else 0.0
    f1 = 2 * precision * recall / (precision + recall) if correct else 0.0
    return {
        "correct": correct, "predicted": predicted, "gold": gold,
        "precision": round(precision, 4), "recall": round(recall, 4), "f1": round(f1, 4),
    }


def compare(count, actual, expected):
    count.update({"correct": len(actual & expected), "predicted": len(actual), "gold": len(expected)})


def score_case(case, entities, relations, rule, scores):
    if "gold" not in case:
        return
    gold = case["gold"]
    entity_gold = {(mention, kind) for mention, kind, _ in gold["entities"]}
    entity_actual = {(row["mention"], row["type"]) for row in entities}
    compare(scores["entity"], entity_actual, entity_gold)
    actual_links = {(row["mention"], row["type"]): row["id"] for row in entities}
    for mention, kind, identifier in gold["entities"]:
        if identifier is not None:
            scores["links"]["gold_linkable_mentions"] += 1
            if (mention, kind) in actual_links:
                scores["links"]["mention_detected"] += 1
                if actual_links[mention, kind] == identifier:
                    scores["links"]["id_correct"] += 1
    relation_gold = {tuple(fields) for fields in gold["relations"]}
    prediction_keys = ("subject_id", "predicate", "object_id", "start_year", "end_year")
    predicted = {tuple(row[key] for key in prediction_keys) for row in relations}
    screened = {tuple(row[key] for key in prediction_keys) for row in relations if not row["issues"]}
    compare(scores["relation"], predicted, relation_gold)
    compare(scores["relation_screened"], screened, relation_gold)
    if case["chunk"]["kind"] == "infobox":
        compare(scores["model_infobox"], predicted, relation_gold)
        compare(scores["rule_infobox"], rule, relation_gold)


def run(args):
    url = urlsplit(args.endpoint)
    if url.scheme != "http" or url.hostname not in {"localhost", "127.0.0.1", "::1"} or url.username:
        raise ValueError("The model endpoint must be an HTTP loopback address")
    output = args.output.resolve()
    if output.exists():
        raise FileExistsError(f"Run output already exists: {output}")
    api_key = os.getenv("EXTRACTION_API_KEY", "ollama")
    manifest, cases, linker, edges = load_inputs(args.corpus, args.cases)
    prompt = PROMPT_PATH.read_text(encoding="utf-8")
    weights_sha256 = checksum(args.weights) if args.weights else None
    models = endpoint_json(args.endpoint, "/models", api_key)["data"]
    if args.model not in {entry["id"] for entry in models}:
        raise ValueError(f"Model alias unavailable at loopback endpoint: {args.model}")

    raw_rows, entity_rows, relation_rows = [], [], []
    scores = defaultdict(Counter)
    issue_counts = Counter()
    valid = 0
    for case in cases:
        start = perf_counter()
        reply = model_extract(args, api_key, prompt, case)
        elapsed = round((perf_counter() - start) * 1000, 1)
        choice = reply["choices"][0]
        content = choice["message"]["content"]
        error = None
        try:
            parsed = Extraction.model_validate_json(content)
        except ValidationError as exc:
            error = [{"path": ".".join(map(str, item["loc"])), "type": item["type"]} for item in exc.errors()]
            entities, relations = [], []
        else:
            valid += 1
            entities, relations = ground_extraction(parsed, case, linker, edges)

        chunk = case["chunk"]
        rule = rule_compare(case, linker)
        score_case(case, entities, relations, rule, scores)
        provenance = {
            "case_id": case["id"], "corpus_id": manifest["corpus_id"],
            "document_id": chunk["document_id"], "revision_id": chunk["revision_id"],
            "chunk_id": chunk["id"], "section": chunk["section"], "source_url": chunk["source_url"],
            "input_span": {"start": case["offset"], "end": case["offset"] + len(case["text"])},
            "source_processor": manifest["processor"]["version"], "model": args.model, "prompt": PROMPT_VERSION,
        }
        raw_rows.append({
            **provenance, "raw_model_output": content, "schema_errors": error,
            "finish_reason": choice.get("finish_reason"), "elapsed_ms": elapsed, "usage": reply.get("usage"),
            "rule_relation_keys": sorted(rule, key=repr),
        })
        entity_rows.extend({**provenance, **row} for row in entities)
        for index, row in enumerate(relations, 1):
            relation_rows.append({**provenance, "candidate_id": f"{case['id']}-{index:02d}", **row})
            issue_counts.update(row["issues"])
        print(f"{case['id']}: {len(entities)} entities, {len(relations)} relations, {elapsed:.0f} ms", flush=True)

    link_scores = scores["links"]
    report = {
        "dataset": manifest["dataset"], "corpus_id": manifest["corpus_id"],
        "corpus_manifest_sha256": checksum(args.corpus / "manifest.json"),
        "baseline_sha256": manifest["baseline_sha256"], "case_manifest_sha256": checksum(args.cases),
        "model": args.model, "weights_sha256": weights_sha256,
        "generation": {key: value for key, value in MODEL_SETTINGS.items() if key != "response_format"},
        "response_format": "json_schema", "prompt_version": PROMPT_VERSION, "prompt_sha256": checksum(PROMPT_PATH),
        "counts": {
            "chunks": len(cases), "valid_model_json": valid, "entity_predictions": len(entity_rows),
            "entities_by_status": dict(sorted(Counter(row["status"] for row in entity_rows).items())),
            "relation_candidates": len(relation_rows), "candidates_without_structural_issues": sum(
                not row["issues"] for row in relation_rows
            ), "issues": dict(sorted(issue_counts.items())), "approved_relations": 0,
        },
        "development_metrics": {
            "entities": metrics(scores["entity"]), "linking": dict(link_scores),
            "relations": metrics(scores["relation"]), "relations_after_screening": metrics(scores["relation_screened"]),
            "model_infobox": metrics(scores["model_infobox"]), "rule_infobox": metrics(scores["rule_infobox"]),
        },
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".extraction-", dir=output.parent) as temporary:
        completed = Path(temporary) / "run"
        completed.mkdir()
        tables = {
            "model_outputs.jsonl": raw_rows, "entities.jsonl": entity_rows, "relation_candidates.jsonl": relation_rows,
        }
        for name, rows in tables.items():
            write_jsonl(completed / name, rows)
        report["files_sha256"] = {name: checksum(completed / name) for name in tables}
        (completed / "prompt.txt").write_bytes(PROMPT_PATH.read_bytes())
        write_json(completed / "response_schema.json", MODEL_SETTINGS["response_format"]["json_schema"]["schema"])
        write_json(completed / "run.json", report)
        completed.rename(output)
    print(json.dumps(report["counts"], ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434/v1")
    parser.add_argument("--model", default="qwen2.5:7b")
    parser.add_argument("--weights", type=Path)
    args = parser.parse_args()
    try:
        run(args)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
