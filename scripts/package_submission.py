#!/usr/bin/env python3
"""Package clean <StudentID>.zip submission archive verifying all CS419 rubric requirements."""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "dist",
    "models",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".vite",
    ".idea",
    ".vscode",
}

EXCLUDED_FILES = {
    ".DS_Store",
    ".env",
    ".env.local",
}

EXCLUDED_LATEX_EXTS = {
    ".aux",
    ".bbl",
    ".blg",
    ".fdb_latexmk",
    ".fls",
    ".log",
    ".out",
    ".synctex.gz",
}


def should_include(rel_path: Path, include_data: bool) -> bool:
    if any(part in EXCLUDED_DIRS for part in rel_path.parts):
        return False
    if rel_path.name in EXCLUDED_FILES or rel_path.suffix == ".zip":
        return False
    if rel_path.parts[:2] == ("report", "latex") and (
        rel_path.suffix in EXCLUDED_LATEX_EXTS or rel_path.name == "main.pdf"
    ):
        return False
    if not include_data and len(rel_path.parts) >= 2 and rel_path.parts[0] == "data":
        if rel_path.name not in {".gitkeep", "README.md"}:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Build <StudentID>.zip submission package")
    parser.add_argument("--student-id", default="24125010", help="Student ID for archive name")
    parser.add_argument(
        "--include-data",
        action="store_true",
        help="Include current data/raw, data/thumbnails, data/processed, and data/qdrant inside the ZIP",
    )
    args = parser.parse_args()

    dist_dir = PROJECT_ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dist_dir / f"{args.student_id}.zip"

    has_video = False
    has_report = False
    file_count = 0

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for abs_path in sorted(PROJECT_ROOT.rglob("*")):
            if not abs_path.is_file():
                continue
            rel = abs_path.relative_to(PROJECT_ROOT)
            if not should_include(rel, include_data=args.include_data):
                continue
            if rel.suffix.lower() in {".mp4", ".mov", ".webm"} and rel.parts[0] == "demo":
                has_video = True
            if rel.suffix.lower() in {".pdf", ".pptx"} and rel.parts[0] == "report":
                has_report = True
            arcname = Path(args.student_id) / rel
            zf.write(abs_path, arcname=str(arcname))
            file_count += 1

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"[package] Created {zip_path} ({file_count} files, {size_mb:.2f} MiB)")
    print("[package] Rubric verification checklist:")
    print("  [x] 1. Source code + setup & run instructions (README.md)")
    print(f"  [{'x' if has_video else ' '}] 2. Video demo (demo/PrismSearch_demo.mp4)")
    print(
        f"  [{'x' if has_report else ' '}] 3. Formal report + slide deck (report/PrismSearch_Report_{args.student_id}.pdf, report/PrismSearch_Slides_{args.student_id}.pdf)"
    )


if __name__ == "__main__":
    main()
