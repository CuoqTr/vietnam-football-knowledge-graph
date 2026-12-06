"""Build or verify a local SLM–GraphRAG corpus."""

import argparse
import json
from pathlib import Path

from .build import build_corpus, load_tokenizer, verify_corpus


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build")
    build.add_argument("--pages", type=Path, required=True)
    build.add_argument("--tokenizer", type=Path, required=True)
    build.add_argument("--output", type=Path, required=True)
    build.add_argument("--pilot", action="store_true", help="Only build the source for the two verified pilot edges")
    verify = commands.add_parser("verify")
    verify.add_argument("--tokenizer", type=Path, required=True)
    verify.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    try:
        if args.command == "build":
            manifest = build_corpus(args.pages, args.tokenizer, args.output, args.pilot)
        else:
            manifest = verify_corpus(args.output, load_tokenizer(args.tokenizer))
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(json.dumps(manifest, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
