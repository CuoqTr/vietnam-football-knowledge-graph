"""Build a serving corpus with reviewed links from the frozen Wikipedia corpus."""

import argparse
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit

from football_graph.chatbot.evidence import BASELINE, DEFAULT_CORPUS, FULL_CORPUS, INFOBOX_ROLES, PHASE5_CORPUS, csv_rows
from football_graph.chatbot.graph import normalize_entity_name

from .build import ARTIFACTS, ROOT, checksum, load_tokenizer, read_json, read_jsonl, verify_corpus, write_json, write_jsonl


# Source-checked records for the original demo, club timelines and one three-edge path.
EDGE_IDS = ("E003545", "E003546", "E002268", "E002269", "E000238", "E000239",
            "E003253", "E003255", "E002132")
# Additional Phase 2 Infobox fields checked against the source and baseline.
FULL_CORPUS_EDGE_IDS = (*EDGE_IDS, "E003550", "E000022", "E003584", "E003520")
HISTORICAL_TITLES = {"E002268": ("Câu lạc bộ bóng đá Viettel",)}
YEAR_VALUE = re.compile(r"(?P<start>[1-9][0-9]{3})(?:(?P<dash>\s*[–—-]\s*)(?P<end>[1-9][0-9]{3})?)?")


def linked_years(value):
    if match := YEAR_VALUE.fullmatch(value.strip()):
        return match["start"], (match["end"] or "") if match["dash"] else match["start"]
    return None


def exact_chunk(edge, target, rows):
    years_field, team_field, target_type = INFOBOX_ROLES[edge["relation"]]
    if (target["entity_type"] != target_type or edge["Type"] != "Directed"
            or edge["evidence_status"] != "infobox_source_supported"):
        raise ValueError(f"Unexpected baseline relationship {edge['Id']}")
    article = unquote(urlsplit(target["Wikipedia_URL"]).path).removeprefix("/wiki/").replace("_", " ")
    titles = {normalize_entity_name(name) for name in (article, *HISTORICAL_TITLES.get(edge["Id"], ()))}
    matches = []
    for chunk in rows:
        fields = chunk.get("fields", [])
        if chunk["kind"] != "infobox" or len(fields) != 2:
            continue
        years, team = fields
        suffix = team["name"].removeprefix(team_field)
        if (team["name"] != team_field + suffix or not suffix.isdecimal()
                or years["name"] != years_field + suffix):
            continue
        links = [normalize_entity_name(link["target"].replace("_", " ")) for link in team["wikilinks"]]
        if (len(links) == 1 and links[0] in titles
                and linked_years(years["value_wikitext"]) == (edge["start_time"], edge["end_time"])):
            matches.append(chunk)
    if len(matches) != 1:
        raise ValueError(f"Expected one matching Infobox row for {edge['Id']}, found {len(matches)}")
    return matches[0]


def build(source, output, tokenizer_path, *, full=False):
    source, output = source.resolve(), output.resolve()
    corpus_id = (FULL_CORPUS if full else PHASE5_CORPUS).name
    edge_ids = FULL_CORPUS_EDGE_IDS if full else EDGE_IDS
    parent_fingerprint = checksum(source / "manifest.json")
    if output.exists():
        manifest = verify_corpus(output, load_tokenizer(tokenizer_path))
        saved_edge_ids = {row["edge_id"] for row in read_jsonl(output / "pilot_evidence.jsonl")}
        if (manifest["corpus_id"] != corpus_id or saved_edge_ids != set(edge_ids)
                or manifest.get("parent_manifest_sha256") != parent_fingerprint):
            raise ValueError(f"Existing corpus does not match the selected source: {output}")
        return manifest
    original = read_json(source / "manifest.json")
    for name, fingerprint in original["files_sha256"].items():
        if checksum(source / name) != fingerprint:
            raise ValueError(f"Source artifact checksum mismatch: {name}")
    edges = csv_rows(BASELINE / "vn_football_edges_clean.csv")
    nodes = csv_rows(BASELINE / "vn_football_nodes_clean.csv")
    links = {row["edge_id"]: row for row in read_jsonl(source / ARTIFACTS[2]) if full or row["edge_id"] in edge_ids}
    selected = {links[edge_id]["document_id"] for edge_id in edge_ids}
    documents = [row for row in read_jsonl(source / ARTIFACTS[0]) if full or row["id"] in selected]
    chunks = [row for row in read_jsonl(source / ARTIFACTS[1]) if full or row["document_id"] in selected]
    if full:
        for row in (*documents, *chunks):
            row["corpus_id"] = corpus_id
    by_document = defaultdict(list)
    for row in chunks:
        by_document[row["document_id"]].append(row)
    evidence = []
    for identifier in edge_ids:
        edge, link = edges[identifier], links[identifier]
        chunk = exact_chunk(edge, nodes[edge["Target"]], by_document[link["document_id"]])
        if edge["evidence_url"] != chunk["source_url"]:
            raise ValueError(f"Revision mismatch for {identifier}")
        evidence.append({"edge_id": identifier, "document_id": chunk["document_id"], "chunk_id": chunk["id"],
                         "source_url": chunk["source_url"], "revision_id": chunk["revision_id"],
                         "status": "pilot_infobox_fields_matched"})

    tokenizer = load_tokenizer(tokenizer_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".phase5-", dir=output.parent) as temporary:
        staged = Path(temporary) / "corpus"
        staged.mkdir()
        for document in documents:
            for key in ("raw_path", "normalized_path"):
                path = document[key]
                (staged / path).parent.mkdir(exist_ok=True)
                shutil.copyfile(source / path, staged / path)
        for name, records in zip(ARTIFACTS, (documents, chunks, links.values(), evidence), strict=True):
            write_jsonl(staged / name, records)
        counts = original["counts"] if full else {
            "documents": len(documents), "chunks": len(chunks),
            "documents_by_language": dict(Counter(row["language"] for row in documents)),
            "chunks_by_kind": dict(Counter(row["kind"] for row in chunks)),
            "max_embedding_tokens": max(row["token_count"] for row in chunks),
            "documents_without_prose": sum(not any(row["kind"] == "passage" for row in rows)
                                           for rows in by_document.values()),
            "documents_without_infobox": 0, "documents_without_chunks": 0,
        }
        original.update(
            corpus_id=corpus_id,
            selection="phase2_full_with_reviewed_paths" if full else "phase5_reviewed_club_timeline_and_national_team_paths",
            parent_manifest_sha256=parent_fingerprint,
            counts={**counts,
                "edges_with_revision_match": len(links), "edges_with_pilot_chunk": len(evidence),
            },
            files_sha256={name: checksum(staged / name) for name in ARTIFACTS},
        )
        write_json(staged / "manifest.json", original)
        manifest = verify_corpus(staged, tokenizer)
        staged.rename(output)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=DEFAULT_CORPUS)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--full", action="store_true", help="Include every Phase 2 document and chunk")
    parser.add_argument("--tokenizer", type=Path, default=ROOT / "runtime/phase1/e5/tokenizer.json")
    args = parser.parse_args()
    output = args.output or (FULL_CORPUS if args.full else PHASE5_CORPUS)
    manifest = build(args.source, output, args.tokenizer, full=args.full)
    print(manifest["corpus_id"], manifest["counts"])
