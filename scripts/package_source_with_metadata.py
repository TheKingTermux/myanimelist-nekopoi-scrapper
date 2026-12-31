#!/usr/bin/env python3
"""Create a source archive with adjacent canonical metadata sidecars for source files."""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import subprocess
import sys
import zipfile

EXCLUDED = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", ".gradle", ".pytest_cache", ".mypy_cache", ".ruff_cache", ".idea", ".vscode"}
BINARY_SUFFIXES = {".dll", ".exe", ".res", ".obj", ".pdb", ".lib", ".pyc", ".pyo", ".apk", ".aab", ".class", ".jar", ".zip", ".7z", ".gz"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    root = Path(args.root).resolve()
    output = Path(args.output).resolve()
    generator = root / "scripts" / "generate_source_metadata.py"
    subprocess.run([sys.executable, str(generator), "--root", str(root)], check=True)
    output.parent.mkdir(parents=True, exist_ok=True)
    count = 0
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for current, dirs, files in os.walk(root):
            dirs[:] = sorted(d for d in dirs if d not in EXCLUDED)
            for name in sorted(files):
                path = Path(current) / name
                if path.resolve() == output or path.suffix.lower() in BINARY_SUFFIXES:
                    continue
                relative = path.relative_to(root).as_posix()
                archive.write(path, relative)
                count += 1
    artifact_generator = root / "scripts" / "generate_artifact_metadata.py"
    subprocess.run([sys.executable, str(artifact_generator), "--file", str(output),
                    "--title", output.name,
                    "--subject", "Source distribution archive with canonical sidecars",
                    "--keywords", "TheKingTermux,source,metadata,ZIP",
                    "--signature-status", "unsigned", "--trust-status", "not_applicable"], check=True)
    print(f"Source archive created: {output.name}; files including metadata sidecars: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
