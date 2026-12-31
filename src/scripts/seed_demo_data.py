#!/usr/bin/env python3
"""Generate an immediate offline synthetic demo gallery in data/raw & data/processed."""

from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from app.config import get_settings  # noqa: E402
from app.schemas.media import ImageRecord  # noqa: E402
from image_features import extract_visual_metadata  # noqa: E402

SCENES = [
    (
        "demo-01",
        "Golden Mountain Sunset",
        "nature",
        ["sunset", "mountain", "orange"],
        (640, 420),
        (242, 118, 46),
        "mountain_sun",
    ),
    (
        "demo-02",
        "Emerald Pine Forest",
        "nature",
        ["forest", "pine", "green"],
        (440, 620),
        (36, 152, 74),
        "trees",
    ),
    (
        "demo-03",
        "Azure Ocean Horizon",
        "travel",
        ["ocean", "sea", "blue", "wave"],
        (640, 420),
        (28, 112, 218),
        "waves",
    ),
    (
        "demo-04",
        "Neon Cyberpunk Street",
        "urban",
        ["neon", "night", "city", "purple"],
        (640, 420),
        (138, 44, 214),
        "skyline",
    ),
    (
        "demo-05",
        "Crimson Torii Gate",
        "travel",
        ["landmark", "red", "arch"],
        (520, 520),
        (214, 48, 56),
        "arch",
    ),
    (
        "demo-06",
        "Minimalist Desert Dune",
        "minimal",
        ["desert", "sand", "yellow"],
        (640, 420),
        (234, 188, 62),
        "dune",
    ),
    (
        "demo-07",
        "Misty Cyan Fjord",
        "nature",
        ["lake", "fjord", "cyan", "mountain"],
        (640, 420),
        (24, 178, 196),
        "mountain_sun",
    ),
    (
        "demo-08",
        "Sakura Blossom Park",
        "nature",
        ["sakura", "pink", "spring"],
        (520, 520),
        (232, 98, 164),
        "trees",
    ),
    (
        "demo-09",
        "Monochrome Brutalist Tower",
        "architecture",
        ["tower", "concrete", "minimal"],
        (440, 620),
        (118, 126, 138),
        "skyline",
    ),
    (
        "demo-10",
        "Midnight Harbor Bridge",
        "urban",
        ["bridge", "night", "blue"],
        (640, 420),
        (32, 56, 128),
        "arch",
    ),
    (
        "demo-11",
        "Autumn Maple Valley",
        "nature",
        ["autumn", "orange", "valley"],
        (640, 420),
        (218, 96, 34),
        "trees",
    ),
    (
        "demo-12",
        "Tropical Lagoon Island",
        "travel",
        ["island", "cyan", "beach"],
        (520, 520),
        (22, 166, 154),
        "waves",
    ),
]


def render_scene(size: tuple[int, int], base_rgb: tuple[int, int, int], motif: str) -> Image.Image:
    w, h = size
    img = Image.new("RGB", size, base_rgb)
    draw = ImageDraw.Draw(img)

    # Soft vertical sky-to-ground gradient
    for y in range(h):
        t = y / max(h - 1, 1)
        r = int(base_rgb[0] * (1.0 - 0.35 * t) + 25 * t)
        g = int(base_rgb[1] * (1.0 - 0.35 * t) + 25 * t)
        b = int(base_rgb[2] * (1.0 - 0.25 * t) + 35 * t)
        draw.line(
            [(0, y), (w, y)], fill=(max(0, min(255, r)), max(0, min(255, g)), max(0, min(255, b)))
        )

    fg = (245, 245, 245)
    dark = (22, 26, 36)
    if motif == "mountain_sun":
        draw.ellipse((w * 0.65, h * 0.14, w * 0.82, h * 0.38), fill=(255, 236, 170))
        draw.polygon([(0, h), (w * 0.35, h * 0.38), (w * 0.72, h)], fill=dark)
        draw.polygon([(w * 0.28, h), (w * 0.68, h * 0.44), (w, h)], fill=(38, 44, 58))
    elif motif == "trees":
        for cx in (0.22, 0.5, 0.78):
            x = int(w * cx)
            draw.polygon(
                [(x, int(h * 0.25)), (x - 55, int(h * 0.82)), (x + 55, int(h * 0.82))], fill=dark
            )
            draw.rectangle((x - 8, int(h * 0.82), x + 8, h), fill=(60, 40, 25))
    elif motif == "waves":
        draw.ellipse((w * 0.12, h * 0.14, w * 0.28, h * 0.36), fill=fg)
        for row in range(3):
            y0 = int(h * (0.58 + row * 0.12))
            draw.arc((-40, y0 - 25, w + 40, y0 + 45), start=0, end=180, fill=fg, width=5)
    elif motif == "skyline":
        blocks = [(0.08, 0.45, 0.24), (0.28, 0.25, 0.48), (0.52, 0.35, 0.70), (0.74, 0.20, 0.92)]
        for x0, top, x1 in blocks:
            draw.rectangle(
                (int(w * x0), int(h * top), int(w * x1), h), fill=dark, outline=fg, width=2
            )
    elif motif == "arch":
        draw.rectangle((int(w * 0.22), int(h * 0.32), int(w * 0.28), h), fill=dark)
        draw.rectangle((int(w * 0.72), int(h * 0.32), int(w * 0.78), h), fill=dark)
        draw.rectangle((int(w * 0.14), int(h * 0.26), int(w * 0.86), int(h * 0.34)), fill=dark)
    elif motif == "dune":
        draw.polygon(
            [
                (0, h),
                (0, int(h * 0.65)),
                (int(w * 0.55), int(h * 0.48)),
                (w, int(h * 0.72)),
                (w, h),
            ],
            fill=dark,
        )

    return img


def main() -> None:
    settings = get_settings()
    settings.raw_images_dir.mkdir(parents=True, exist_ok=True)
    settings.processed_dir.mkdir(parents=True, exist_ok=True)

    manifest_path = settings.processed_dir / "manifest.jsonl"
    records: list[ImageRecord] = []

    for img_id, title, category, tags, size, rgb, motif in SCENES:
        fname = f"{img_id}.png"
        out_path = settings.raw_images_dir / fname
        im = render_scene(size, rgb, motif)
        im.save(out_path, format="PNG")

        bucket, dom_family, dom_hex, palette = extract_visual_metadata(im)
        records.append(
            ImageRecord(
                id=img_id,
                filename=fname,
                image_url=f"/media/{fname}",
                title=title,
                caption=f"Synthetic demo card: {title}",
                category=category,
                tags=tags,
                width=size[0],
                height=size[1],
                aspect_bucket=bucket,
                dominant_color=dom_family,
                dominant_hex=dom_hex,
                palette=palette,
                author="PrismSearch Seed",
            )
        )

    with manifest_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(rec.model_dump_json() + "\n")

    print(f"[seed] Wrote {len(records)} demo images to {settings.raw_images_dir}")
    print(f"[seed] Wrote manifest to {manifest_path}")


if __name__ == "__main__":
    main()
