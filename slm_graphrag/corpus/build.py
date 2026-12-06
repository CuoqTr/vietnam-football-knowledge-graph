"""Build and verify an immutable local corpus from the frozen baseline."""

import csv
import hashlib
import json
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

import mwparserfromhell
import tokenizers
from tokenizers import Tokenizer

from .chunks import (
    CHUNKING_VERSION,
    OVERLAP_TOKENS,
    PROCESSOR_VERSION,
    TARGET_TOKENS,
    TOKEN_LIMIT,
    normalize_and_chunk,
)


ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "football_graph" / "cleaned_2026_11_09"
BASELINE_MANIFEST = ROOT / "evaluation" / "phase1" / "baseline_manifest.json"
PILOT_EVIDENCE = ROOT / "evaluation" / "phase2" / "pilot_evidence.json"
CORPUS_ID = "vnfootball_rag_v1"
TOKENIZER_SHA256 = "62c24cdc13d4c9952d63718d6c9fa4c287974249e16b7ade6d5a85e7bbb75626"
VERSION_URL = re.compile(r"https://(vi|en)\.wikipedia\.org/w/index\.php\?oldid=([1-9][0-9]*)")
TERMS_URL = "https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use"
ARTIFACTS = ("documents.jsonl", "chunks.jsonl", "edge_source_documents.jsonl", "pilot_evidence.jsonl")


def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def text_checksum(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write_json(path, content):
    path.write_text(json.dumps(content, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")


def read_jsonl(path):
    with path.open(encoding="utf-8") as file:
        yield from (json.loads(line) for line in file)


def write_jsonl(path, rows):
    with path.open("w", encoding="utf-8", newline="\n") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")


def load_tokenizer(path):
    if checksum(path) != TOKENIZER_SHA256:
        raise ValueError("Tokenizer checksum does not match the pinned multilingual E5-base revision")
    tokenizer = Tokenizer.from_file(str(path))
    tokenizer.no_truncation()
    tokenizer.no_padding()
    return tokenizer


def load_baseline(pilot, fixtures):
    baseline = read_json(BASELINE_MANIFEST)
    for name, expected in baseline["csv_sha256"].items():
        if checksum(BASELINE / name) != expected:
            raise ValueError(f"Baseline checksum changed for {name}")

    requested = {row["edge_id"] for row in fixtures}
    edges_by_revision = defaultdict(list)
    with (BASELINE / "vn_football_edges_clean.csv").open(encoding="utf-8-sig", newline="") as file:
        for edge in csv.DictReader(file):
            if edge["evidence_status"] != "infobox_source_supported" or (pilot and edge["Id"] not in requested):
                continue
            url = VERSION_URL.fullmatch(edge["evidence_url"])
            if not url:
                raise ValueError(f"Edge {edge['Id']} has no supported Wikipedia revision URL")
            edges_by_revision[url.groups()].append(edge)
    selected = {edge["Id"] for edges in edges_by_revision.values() for edge in edges}
    inventory = baseline["local_source_inventory"]
    if pilot and selected != requested:
        raise ValueError(f"Missing supported pilot edges: {sorted(requested - selected)}")
    if not pilot and (
        len(selected) != inventory["infobox_source_supported_edges"]
        or len(edges_by_revision) != inventory["unique_revisions_referenced_by_infobox_edges"]
    ):
        raise ValueError("Baseline source selection disagrees with the phase 1 inventory")
    return baseline, edges_by_revision


def snapshot_key(page):
    return page["lang"], str(page["revision_id"])


def load_snapshots(pages, required, pilot, fixtures):
    filenames = sorted({f"{row['language']}_{row['page_id']}.json" for row in fixtures})
    paths = [pages / name for name in filenames] if pilot else sorted(pages.glob("*.json"))
    snapshots = {}
    for path in paths:
        page = read_json(path)
        key = snapshot_key(page)
        if key not in required:
            continue
        if key in snapshots:
            raise ValueError(f"Duplicate snapshot for language and revision {key}")
        if (
            path.stem != f"{key[0]}_{page['pageid']}"
            or not page["wikitext"].strip()
            or not page["title"].strip()
            or not page["retrieved_at"]
            or not page["revision_timestamp"]
        ):
            raise ValueError(f"Incomplete snapshot metadata in {path}")
        snapshots[key] = (path.name, page)
    missing = sorted(required - snapshots.keys())
    if missing:
        raise ValueError(f"Missing {len(missing)} exact Wikipedia revisions: {missing[:10]}")
    return snapshots


def document_row(filename, page, corpus_id):
    language, revision = snapshot_key(page)
    page_id = str(page["pageid"])
    doc_id = f"{language}-{page_id}-{revision}"
    source_url = f"https://{language}.wikipedia.org/w/index.php?oldid={revision}"
    return {
        "id": doc_id, "corpus_id": corpus_id, "title": page["title"], "language": language,
        "page_id": page_id, "revision_id": revision, "source_url": source_url,
        "publisher": "Wikipedia", "attribution_url": source_url,
        "history_url": f"https://{language}.wikipedia.org/w/index.php?curid={page_id}&action=history",
        "licensing": {
            "default_text_license": "CC BY-SA 4.0",
            "license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
            "terms_url": TERMS_URL,
            "scope": "Default Wikipedia text license, subject to source-specific notices.",
        },
        "revision_timestamp": page["revision_timestamp"], "retrieved_at": page["retrieved_at"],
        "source_snapshot": filename, "content_sha256": text_checksum(page["wikitext"]),
        "processor_version": PROCESSOR_VERSION,
        "raw_path": f"raw/{doc_id}.wikitext", "normalized_path": f"normalized/{doc_id}.txt",
    }


def find_pilot_evidence(documents, chunks, edge_documents, fixtures):
    rows = []
    for fixture in fixtures:
        edge = edge_documents[fixture["edge_id"]]
        document = documents[edge["document_id"]]
        if (
            document["page_id"] != fixture["page_id"] or document["revision_id"] != fixture["revision_id"]
            or document["language"] != fixture["language"] or edge["relation"] != "PLAYED_FOR"
            or not edge["start_time"] or not edge["end_time"]
            or f"{edge['start_time']}–{edge['end_time']}" != fixture["year_value"]
        ):
            raise ValueError(f"Baseline and pilot fixture disagree: {fixture['edge_id']}")
        matches = []
        for chunk in chunks[document["id"]]:
            if chunk["kind"] != "infobox" or chunk["locator"] != fixture["club_field"]:
                continue
            fields = chunk["fields"]
            if [field["name"] for field in fields] != [fixture["year_field"], fixture["club_field"]]:
                continue
            year, club = fields
            if (
                year["value_wikitext"] == fixture["year_value"]
                and [link["target"] for link in club["wikilinks"]] == [fixture["club_wikilink"]]
            ):
                matches.append(chunk)
        if len(matches) != 1:
            raise ValueError(f"Expected one exact Infobox chunk for pilot edge {fixture['edge_id']}")
        rows.append({
            "edge_id": edge["edge_id"], "document_id": document["id"], "chunk_id": matches[0]["id"],
            "source_url": document["source_url"], "revision_id": document["revision_id"],
            "status": "pilot_infobox_fields_matched",
        })
    return rows


def write_corpus(directory, baseline, edges_by_revision, snapshots, fixtures, tokenizer, pilot):
    corpus_id = f"{CORPUS_ID}_pilot" if pilot else CORPUS_ID
    (directory / "raw").mkdir()
    (directory / "normalized").mkdir()
    documents, chunks, edge_documents = {}, {}, {}
    for key, edges in sorted(edges_by_revision.items()):
        filename, page = snapshots[key]
        document = document_row(filename, page, corpus_id)
        raw = page["wikitext"]
        normalized, rows = normalize_and_chunk(raw, document, tokenizer)
        document["normalized_sha256"] = text_checksum(normalized)
        document["chunk_count"] = len(rows)
        (directory / document["raw_path"]).write_bytes(raw.encode("utf-8"))
        (directory / document["normalized_path"]).write_bytes(normalized.encode("utf-8"))
        documents[document["id"]] = document
        chunks[document["id"]] = rows
        for edge in edges:
            edge_documents[edge["Id"]] = {
                "edge_id": edge["Id"], "document_id": document["id"], "source_url": document["source_url"],
                "revision_id": document["revision_id"], "status": "revision_matched",
                "relation": edge["relation"], "subject_id": edge["Source"], "object_id": edge["Target"],
                "start_time": edge["start_time"], "end_time": edge["end_time"],
            }

    all_chunks = [row for rows in chunks.values() for row in rows]
    evidence = find_pilot_evidence(documents, chunks, edge_documents, fixtures)
    write_jsonl(directory / ARTIFACTS[0], documents.values())
    write_jsonl(directory / ARTIFACTS[1], all_chunks)
    write_jsonl(directory / ARTIFACTS[2], edge_documents.values())
    write_jsonl(directory / ARTIFACTS[3], evidence)
    counts = Counter(row["kind"] for row in all_chunks)
    manifest = {
        "corpus_id": corpus_id, "dataset": baseline["dataset"],
        "baseline_sha256": baseline["csv_sha256"],
        "selection": "two_pilot_edges" if pilot else "all_baseline_infobox_source_supported_edges",
        "source_policy": "exact_local_revision",
        "processor": {"version": PROCESSOR_VERSION, "mwparserfromhell": mwparserfromhell.__version__},
        "chunking": {
            "version": CHUNKING_VERSION, "model": "intfloat/multilingual-e5-base",
            "tokenizer_revision": "d128750597153bb5987e10b1c3493a34e5a4502a",
            "tokenizer_sha256": TOKENIZER_SHA256, "tokenizers": tokenizers.__version__,
            "target_total_tokens": TARGET_TOKENS, "overlap_content_tokens": OVERLAP_TOKENS,
            "embedding_hard_limit": TOKEN_LIMIT, "offset_unit": "unicode_code_point",
        },
        "counts": {
            "documents": len(documents),
            "documents_by_language": dict(sorted(Counter(doc["language"] for doc in documents.values()).items())),
            "documents_without_prose": sum(not any(row["kind"] == "passage" for row in rows) for rows in chunks.values()),
            "documents_without_infobox": sum(not any(row["kind"] == "infobox" for row in rows) for rows in chunks.values()),
            "documents_without_chunks": sum(not rows for rows in chunks.values()),
            "chunks": len(all_chunks), "chunks_by_kind": dict(sorted(counts.items())),
            "max_embedding_tokens": max(row["token_count"] for row in all_chunks),
            "edges_with_revision_match": len(edge_documents), "edges_with_pilot_chunk": len(evidence),
        },
        "files_sha256": {filename: checksum(directory / filename) for filename in ARTIFACTS},
    }
    write_json(directory / "manifest.json", manifest)


def verify_corpus(directory, tokenizer):
    manifest = read_json(directory / "manifest.json")
    for name, expected in manifest["files_sha256"].items():
        if checksum(directory / name) != expected:
            raise ValueError(f"Corpus artifact checksum mismatch: {name}")
    documents = {row["id"]: row for row in read_jsonl(directory / ARTIFACTS[0])}
    raw, normalized = {}, {}
    for doc_id, document in documents.items():
        raw[doc_id] = (directory / document["raw_path"]).read_bytes().decode("utf-8")
        normalized[doc_id] = (directory / document["normalized_path"]).read_bytes().decode("utf-8")
        if (
            text_checksum(raw[doc_id]) != document["content_sha256"]
            or text_checksum(normalized[doc_id]) != document["normalized_sha256"]
        ):
            raise ValueError(f"Document checksum mismatch: {doc_id}")

    chunks = {}
    positions = Counter()
    for row in read_jsonl(directory / ARTIFACTS[1]):
        doc_id = row["document_id"]
        document = documents[doc_id]
        span = row["normalized_span"]
        count = len(tokenizer.encode(row["embedding_prefix"] + row["text"]).ids)
        if (
            row["position"] != positions[doc_id]
            or row["id"] in chunks
            or row["source_url"] != document["source_url"] or row["revision_id"] != document["revision_id"]
            or not 0 <= span["start"] < span["end"] <= len(normalized[doc_id])
            or normalized[doc_id][span["start"]:span["end"]] != row["text"]
            or count != row["token_count"] or not 0 < count <= TARGET_TOKENS <= TOKEN_LIMIT
        ):
            raise ValueError(f"Chunk location or token count mismatch: {row['id']}")
        if row["kind"] == "passage":
            section = row["raw_section_span"]
            if not 0 <= section["start"] < section["end"] <= len(raw[doc_id]):
                raise ValueError(f"Invalid source section range: {row['id']}")
        for field in row.get("fields", []):
            field_span = field["raw_span"]
            if (
                not 0 <= field_span["start"] < field_span["end"] <= len(raw[doc_id])
                or raw[doc_id][field_span["start"]:field_span["end"]] != field["raw_quote"]
            ):
                raise ValueError(f"Infobox field location mismatch: {row['id']} {field['name']}")
        positions[doc_id] += 1
        chunks[row["id"]] = row

    edge_documents = {}
    for row in read_jsonl(directory / ARTIFACTS[2]):
        document = documents[row["document_id"]]
        if (
            row["edge_id"] in edge_documents
            or row["source_url"] != document["source_url"] or row["revision_id"] != document["revision_id"]
        ):
            raise ValueError(f"Invalid edge-to-revision link: {row['edge_id']}")
        edge_documents[row["edge_id"]] = row
    evidence = list(read_jsonl(directory / ARTIFACTS[3]))
    for row in evidence:
        edge = edge_documents[row["edge_id"]]
        chunk = chunks[row["chunk_id"]]
        if not row["document_id"] == edge["document_id"] == chunk["document_id"] or chunk["kind"] != "infobox":
            raise ValueError(f"Invalid pilot evidence link: {row['edge_id']}")
    expected = manifest["counts"]
    if (
        (len(documents), len(chunks), len(edge_documents), len(evidence))
        != (expected["documents"], expected["chunks"], expected["edges_with_revision_match"], expected["edges_with_pilot_chunk"])
        or any(document["chunk_count"] != positions[doc_id] for doc_id, document in documents.items())
    ):
        raise ValueError("Corpus manifest record counts do not match the files")
    return manifest


def build_corpus(pages, tokenizer_path, output, pilot=False):
    output = output.resolve()
    if output.exists():
        raise FileExistsError(f"Corpus output already exists: {output}")
    fixtures = read_json(PILOT_EVIDENCE)
    baseline, edges_by_revision = load_baseline(pilot, fixtures)
    snapshots = load_snapshots(pages.resolve(), set(edges_by_revision), pilot, fixtures)
    tokenizer = load_tokenizer(tokenizer_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    # Publish only a complete, verified corpus. The temporary directory is a sibling of the output.
    with tempfile.TemporaryDirectory(prefix=".corpus-", dir=output.parent) as temporary:
        staged = Path(temporary) / "corpus"
        staged.mkdir()
        write_corpus(staged, baseline, edges_by_revision, snapshots, fixtures, tokenizer, pilot)
        manifest = verify_corpus(staged, tokenizer)
        if output.exists():
            raise FileExistsError(f"Corpus output already exists: {output}")
        staged.rename(output)
    return manifest
