#!/usr/bin/env python3
"""Compile Overleaf Springer LNCS 1-col LaTeX report (`report/latex/main.tex` -> `report/PrismSearch_Report_24125010.pdf`)."""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEMO_MP4 = PROJECT_ROOT / "demo" / "PrismSearch_demo.mp4"
LATEX_DIR = PROJECT_ROOT / "report" / "latex"
FIGURES_DIR = LATEX_DIR / "figures"
REPORT_PDF = PROJECT_ROOT / "report" / "PrismSearch_Report_24125010.pdf"


def ensure_figures() -> None:
    """Extract verified showcase keyframes into `report/latex/figures/` if demo video exists."""
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    targets = [
        ("fig_bike.jpg", "00:00:45"),
        ("fig_sailboat.jpg", "00:00:56"),
        ("fig_vlm_cir.jpg", "00:01:35"),
    ]
    if not DEMO_MP4.exists():
        missing = [name for name, _ in targets if not (FIGURES_DIR / name).exists()]
        if missing:
            raise SystemExit(
                f"Neither {DEMO_MP4} nor pre-extracted figures ({missing}) were found."
            )
        return

    ff = imageio_ffmpeg.get_ffmpeg_exe()
    for fname, ts in targets:
        subprocess.run(
            [
                ff,
                "-y",
                "-ss",
                ts,
                "-i",
                str(DEMO_MP4),
                "-frames:v",
                "1",
                "-vf",
                "scale=1080:-1",
                "-q:v",
                "3",
                str(FIGURES_DIR / fname),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=True,
        )


def resolve_tex_tool(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    mac_tex = Path("/Library/TeX/texbin") / name
    if mac_tex.exists():
        return str(mac_tex)
    raise SystemExit(f"Required TeX tool `{name}` not found on PATH or /Library/TeX/texbin.")


def main() -> None:
    ensure_figures()
    pdflatex = resolve_tex_tool("pdflatex")
    bibtex = resolve_tex_tool("bibtex")

    env = os.environ.copy()
    env["PATH"] = f"/Library/TeX/texbin:{env.get('PATH', '')}"

    def run_tex(cmd: list[str]) -> None:
        proc = subprocess.run(
            cmd,
            cwd=str(LATEX_DIR),
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        if proc.returncode != 0:
            print(proc.stdout[-3000:])
            raise SystemExit(f"Command failed ({proc.returncode}): {' '.join(cmd)}")

    run_tex([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"])
    run_tex([bibtex, "main"])
    run_tex([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"])
    run_tex([pdflatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"])

    built_pdf = LATEX_DIR / "main.pdf"
    if not built_pdf.exists():
        raise SystemExit("pdflatex succeeded but report/latex/main.pdf was not produced.")

    REPORT_PDF.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built_pdf, REPORT_PDF)
    size_kb = REPORT_PDF.stat().st_size / 1024
    print(f"[report] Compiled Overleaf LNCS 1-column LaTeX report -> {REPORT_PDF} ({size_kb:.1f} KiB)")


if __name__ == "__main__":
    main()
