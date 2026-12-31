#!/usr/bin/env python3
"""Package clean <StudentID>.zip with strictly 3 top-level folders: src/, demo/, report/."""

from __future__ import annotations

import argparse
import zipfile
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = SRC_ROOT.parent

INCLUDED_TOP_DIRS = ("src", "demo", "report")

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
    "sample_queries",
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
    if not rel_path.parts or rel_path.parts[0] not in INCLUDED_TOP_DIRS:
        return False
    if any(part in EXCLUDED_DIRS for part in rel_path.parts):
        return False
    if rel_path.name in EXCLUDED_FILES or rel_path.suffix == ".zip":
        return False
    if rel_path.parts[:2] == ("report", "latex") and (
        rel_path.suffix in EXCLUDED_LATEX_EXTS or rel_path.name == "main.pdf"
    ):
        return False
    if not include_data and len(rel_path.parts) >= 3 and rel_path.parts[:2] == ("src", "data"):
        if rel_path.name not in {".gitkeep", "README.md"}:
            return False
    return True


def main() -> None:
    parser = argparse.ArgumentParser(description="Build <StudentID>.zip submission package")
    parser.add_argument("--student-id", default="24125010", help="Student ID for archive name")
    parser.add_argument(
        "--include-data",
        action="store_true",
        help="Include current src/data runtime caches inside the ZIP",
    )
    args = parser.parse_args()

    dist_dir = REPO_ROOT / "dist"
    dist_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dist_dir / f"{args.student_id}.zip"

    has_src_readme = False
    has_video = False
    has_report = False
    has_slides = False
    file_count = 0

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for top_dir in INCLUDED_TOP_DIRS:
            base = REPO_ROOT / top_dir
            if not base.exists():
                continue
            for abs_path in sorted(base.rglob("*")):
                if not abs_path.is_file():
                    continue
                rel = abs_path.relative_to(REPO_ROOT)
                if not should_include(rel, include_data=args.include_data):
                    continue
                if rel == Path("src/README.md"):
                    has_src_readme = True
                if rel.suffix.lower() in {".mp4", ".mov", ".webm"} and rel.parts[0] == "demo":
                    has_video = True
                if rel == Path(f"report/PrismSearch_Report_{args.student_id}.pdf"):
                    has_report = True
                if rel == Path(f"report/PrismSearch_Slides_{args.student_id}.pdf"):
                    has_slides = True
                arcname = Path(args.student_id) / rel
                zf.write(abs_path, arcname=str(arcname))
                file_count += 1

    size_mb = zip_path.stat().st_size / (1024 * 1024)
    print(f"[package] Created {zip_path} ({file_count} files, {size_mb:.2f} MiB)")
    print("[package] Top-level folders inside archive: src/, demo/, report/")
    print("[package] Rubric verification checklist:")
    print(f"  [{'x' if has_src_readme else ' '}] 1. Source code + instructions (src/README.md)")
    print(f"  [{'x' if has_video else ' '}] 2. Video demo (demo/PrismSearch_demo.mp4)")
    print(
        f"  [{'x' if (has_report and has_slides) else ' '}] 3. Formal report + slide deck "
        f"(report/PrismSearch_Report_{args.student_id}.pdf, report/PrismSearch_Slides_{args.student_id}.pdf)"
    )


if __name__ == "__main__":
    main()
