"""Copy a curated, checksum-verified handoff without changing source data."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "github-ready"
ROOT_FILES = (
    "README.md", ".gitignore", ".gitattributes",
    "requirements.txt", "requirements-analysis.txt", "requirements-graphrag.txt",
)
SOURCE_DIRS = ("docs", "scripts", "archive", "football_graph", "slm_graphrag", "contracts", "prompts", "evaluation", "tests")
EXCLUDED_PATHS = {
    "football_graph/pipeline_data/pages",
    "football_graph/assignment_network",
    "football_graph/assignment_network_v2",
}
EXCLUDED_DIRS = {
    ".git", ".aws", ".codex", ".agents", ".venv", "venv",
    ".idea", ".vscode", "__pycache__", ".pytest_cache", ".mypy_cache",
    ".ruff_cache", "vendor", "analysis_vendor", "runtime", "neo4j_home",
    ".restore_check", ".restore_content_check", ".transfer",
    ".library_clean_26nov09", "cache",
}
EXCLUDED_SUFFIXES = {
    ".zip", ".dump", ".log", ".pyc", ".pyo", ".tmp", ".class",
    ".pem", ".key", ".p12", ".exe", ".dll", ".pyd", ".jar",
}


def excluded_file(path):
    name = path.name.lower()
    return (
        path.suffix.lower() in EXCLUDED_SUFFIXES
        or name == ".env"
        or (name.startswith(".env.") and name != ".env.example")
        or name.startswith(("id_rsa", "id_ed25519"))
        or name in {"credentials.json", ".ds_store", "thumbs.db"}
    )


def source_files():
    for name in ROOT_FILES:
        yield ROOT / name
    for name in SOURCE_DIRS:
        for directory, folders, filenames in os.walk(ROOT / name, followlinks=False):
            current = Path(directory)
            folders[:] = sorted(
                child for child in folders
                if child not in EXCLUDED_DIRS
                and not (current / child).is_symlink()
                and (current / child).relative_to(ROOT).as_posix() not in EXCLUDED_PATHS
            )
            for filename in sorted(filenames):
                path = current / filename
                if path.is_symlink():
                    continue
                if not excluded_file(path):
                    yield path


def sha256(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=OUTPUT)
    output = parser.parse_args().output.resolve()
    if output.exists():
        raise SystemExit(f"Export destination already exists: {output}")
    if any(output.is_relative_to(ROOT / directory) for directory in SOURCE_DIRS):
        raise SystemExit("Export destination must be outside the source directories.")
    files = sorted(source_files(), key=lambda path: path.relative_to(ROOT).as_posix())
    for path in files:
        if not path.is_file():
            raise SystemExit(f"Missing required file: {path.relative_to(ROOT)}")
        if path.stat().st_size >= 50 * 1024 * 1024:
            raise SystemExit(f"Review large file before sharing: {path.relative_to(ROOT)}")
    output.mkdir(parents=True)
    entries = []
    for source in files:
        relative = source.relative_to(ROOT)
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_hash = sha256(source)
        shutil.copy2(source, destination)
        if sha256(destination) != source_hash:
            raise SystemExit(f"Checksum mismatch: {relative}")
        entries.append({
            "path": relative.as_posix(),
            "bytes": destination.stat().st_size,
            "sha256": source_hash,
        })
    manifest = {
        "files": len(entries),
        "bytes": sum(entry["bytes"] for entry in entries),
        "note": "Manifest excludes itself. Raw Wikipedia pages and local runtimes are not included.",
        "entries": entries,
    }
    (output / "GITHUB_MANIFEST.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"folder": str(output), "files": manifest["files"],
                      "megabytes": round(manifest["bytes"] / 1024**2, 2),
                      "checksums": "verified"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
