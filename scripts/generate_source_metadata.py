#!/usr/bin/env python3
"""Stamp source files with adjacent canonical .metadata.json sidecars for Explorer."""
from __future__ import annotations
import argparse
import hashlib
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from artifact_metadata import canonical_metadata, to_json_bytes

DEFAULT_EXTENSIONS = {".py", ".ps1", ".psm1", ".bat", ".cmd", ".sh", ".kt", ".kts", ".cpp", ".h", ".hpp", ".c", ".cs", ".js", ".ts", ".json", ".txt", ".patch", ".diff", ".lock", ".xml", ".gradle", ".yml", ".yaml", ".toml", ".ini", ".cfg", ".properties", ".iss", ".def", ".rc", ".md", ".html", ".css", ".java", ".go", ".rs", ".rb", ".php", ".sql", ".swift", ".lua", ".dart", ".vue", ".svelte", ".jsx", ".tsx"}
EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", ".gradle", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--author", default="TheKingTermux")
    parser.add_argument("--owner", default="TheKingTermux")
    parser.add_argument("--extensions", default=",".join(sorted(DEFAULT_EXTENSIONS)))
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    extensions = {part.strip().lower() if part.strip().startswith(".") else "." + part.strip().lower()
                  for part in args.extensions.split(",") if part.strip()}
    generated = 0
    for current, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
        for filename in sorted(files):
            source = Path(current) / filename
            if source.suffix.lower() not in extensions or source.name.endswith(".metadata.json"):
                continue
            try:
                stat = source.stat()
                relative = source.relative_to(root).as_posix()
                digest = hashlib.sha256(source.read_bytes()).hexdigest()
                metadata = canonical_metadata(
                    title=source.name,
                    subject=f"First-party source artifact: {relative}",
                    author=args.author,
                    owner=args.owner,
                    created=__import__("datetime").datetime.fromtimestamp(getattr(stat, "st_birthtime", None) or stat.st_mtime, __import__("datetime").timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                    modified=__import__("datetime").datetime.fromtimestamp(stat.st_mtime, __import__("datetime").timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                    keywords=["TheKingTermux", "source", source.suffix.lower().lstrip("."), "sha256:" + digest],
                    archive_id="SRC-" + digest[:24].upper(),
                    signature={"status": "unsigned"},
                    trust={"status": "not_applicable"},
                )
                sidecar = source.with_name(source.name + ".metadata.json")
                if not args.dry_run:
                    sidecar.write_bytes(to_json_bytes(metadata))
                generated += 1
            except OSError as exc:
                print(f"SKIP {source}: {type(exc).__name__}")
    print(f"{'Would generate' if args.dry_run else 'Generated'} {generated} source metadata sidecars.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
