from __future__ import annotations

import base64
import io

import numpy as np
from PIL import Image, ImageOps


def decode_data_url_image(data_url: str) -> Image.Image:
    """Decode a base64 data URL (or raw base64 string) into an RGB PIL Image.

    Transparent PNG backgrounds (common from HTML5 `<canvas>`) are composited onto pure white
    so dark sketch strokes preserve high contrast instead of turning black-on-black.
    """
    payload = data_url.strip()
    if "," in payload and payload.startswith("data:"):
        _, payload = payload.split(",", 1)

    raw_bytes = base64.b64decode(payload)
    img = Image.open(io.BytesIO(raw_bytes))
    img = ImageOps.exif_transpose(img)

    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        rgba = img.convert("RGBA")
        white_bg = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
        composited = Image.alpha_composite(white_bg, rgba)
        return composited.convert("RGB")

    return img.convert("RGB")


def preprocess_sketch_canvas(image: Image.Image, pad_ratio: float = 0.14) -> Image.Image:
    """Normalize a freehand sketch to reduce SBIR spatial & scale domain gap.

    1. Composites onto clean white background.
    2. Detects non-white ink bounding box so small corner doodles don't vanish when resized to 224x224.
    3. Crops and pads symmetrically into a square white canvas.
    """
    rgb = image.convert("RGB")
    arr = np.asarray(rgb, dtype=np.uint8)

    # Identify pixels significantly darker/colored compared to pure white canvas (> 15 delta)
    non_white_mask = np.any(arr < 240, axis=-1)
    if not np.any(non_white_mask):
        return rgb

    ys, xs = np.where(non_white_mask)
    y_min, y_max = int(ys.min()), int(ys.max())
    x_min, x_max = int(xs.min()), int(xs.max())

    cropped = rgb.crop((x_min, y_min, x_max + 1, y_max + 1))
    w, h = cropped.size
    side = max(w, h, 32)
    pad = max(int(side * pad_ratio), 12)
    canvas_side = side + 2 * pad

    square_canvas = Image.new("RGB", (canvas_side, canvas_side), (255, 255, 255))
    offset_x = (canvas_side - w) // 2
    offset_y = (canvas_side - h) // 2
    square_canvas.paste(cropped, (offset_x, offset_y))
    return square_canvas
