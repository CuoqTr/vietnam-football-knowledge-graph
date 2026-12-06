"""Import or verify the phase 4 corpus using the isolated Neo4j instance."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from neo4j.exceptions import DriverError, Neo4jError

from slm_graphrag.corpus.build import checksum, read_json, write_json

from .embedding import DEFAULT_MODEL_DIR, E5Embedder
from .neo4j_store import PILOT_CORPUS, Neo4jEvidenceStore, connect, database_name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("import", "check", "search"))
    parser.add_argument("--corpus", type=Path, default=PILOT_CORPUS)
    parser.add_argument("--model-dir", type=Path, default=DEFAULT_MODEL_DIR)
    parser.add_argument("--query")
    parser.add_argument("--club", action="append", default=[])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.command == "search" and not args.query:
        parser.error("search requires --query")
    try:
        begun = perf_counter()
        manifest_path = args.corpus / "manifest.json"
        fingerprint = checksum(manifest_path)
        manifest = read_json(manifest_path)
        with connect() as driver:
            store = Neo4jEvidenceStore(driver, database_name(), manifest["corpus_id"])
            if args.command == "import":
                result = store.import_corpus(args.corpus.resolve(), E5Embedder(args.model_dir))
            else:
                result = store.check(fingerprint)
            if args.command == "search":
                vector = E5Embedder(args.model_dir).encode(f"query: {args.query}")
                ranks, vectors, words = store.hybrid(vector, args.club)
                result.update(query=args.query, vector_hits=vectors, fulltext_hits=words, fused=ranks)
        result.update(manifest_sha256=fingerprint, duration_ms=round((perf_counter() - begun) * 1000, 1))
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            write_json(args.output, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except (DriverError, Neo4jError, OSError, KeyError, ValueError, RuntimeError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
