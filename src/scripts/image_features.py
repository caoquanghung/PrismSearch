from __future__ import annotations

import colorsys
import sys
from pathlib import Path

from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.schemas.media import AspectBucket, ColorFamily  # noqa: E402


def classify_aspect_bucket(width: int, height: int) -> AspectBucket:
    if height <= 0:
        return "landscape"
    ratio = width / height
    if ratio > 1.15:
        return "landscape"
    if ratio < 0.87:
        return "portrait"
    return "square"


def rgb_to_color_family(r: int, g: int, b: int) -> ColorFamily:
    h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
    if s < 0.18 or v < 0.15 or (v > 0.92 and s < 0.22):
        return "neutral"
    deg = h * 360.0
    if deg < 16 or deg >= 345:
        return "red"
    if deg < 42:
        return "orange"
    if deg < 68:
        return "yellow"
    if deg < 160:
        return "green"
    if deg < 198:
        return "cyan"
    if deg < 255:
        return "blue"
    if deg < 295:
        return "purple"
    return "pink"


def extract_visual_metadata(img: Image.Image) -> tuple[AspectBucket, ColorFamily, str, list[str]]:
    rgb = img.convert("RGB")
    w, h = rgb.size
    bucket = classify_aspect_bucket(w, h)

    # Quantize to 4 dominant colors
    thumb = rgb.resize((64, 64), Image.Resampling.BILINEAR)
    quantized = thumb.quantize(colors=4, method=Image.Quantize.MEDIANCUT).convert("RGB")
    color_counts = sorted(
        quantized.getcolors(64 * 64) or [], key=lambda item: item[0], reverse=True
    )

    palette_rgb: list[tuple[int, int, int]] = [
        (int(c[0]), int(c[1]), int(c[2])) for _, c in color_counts[:4]
    ]
    if not palette_rgb:
        palette_rgb = [(128, 128, 128)]

    dom_r, dom_g, dom_b = palette_rgb[0]
    dom_hex = f"#{dom_r:02x}{dom_g:02x}{dom_b:02x}"
    dom_family = rgb_to_color_family(dom_r, dom_g, dom_b)
    palette_hex = [f"#{r:02x}{g:02x}{b:02x}" for r, g, b in palette_rgb]

    return bucket, dom_family, dom_hex, palette_hex
