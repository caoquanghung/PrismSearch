from __future__ import annotations

import base64
import io

import cv2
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
    """Normalize a freehand sketch using OpenCV to close the SBIR domain & patch-resolution gap.

    1. Composites onto clean white canvas.
    2. Detects non-white ink bounding box so small corner doodles fill the ViT frame cleanly.
    3. Applies adaptive morphological erosion (thickening dark ink on white background) when
       ink density is sparse so thin 2-3px strokes do not vanish in 16x16 / 14x14 ViT patches.
    4. Crops and pads symmetrically into a square white canvas.
    """
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    ink_mask = np.any(rgb < 240, axis=-1)
    if not np.any(ink_mask):
        return image.convert("RGB")

    ys, xs = np.where(ink_mask)
    y_min, y_max = int(ys.min()), int(ys.max())
    x_min, x_max = int(xs.min()), int(xs.max())

    cropped = rgb[y_min : y_max + 1, x_min : x_max + 1]
    h, w = cropped.shape[:2]

    # Measure ink coverage inside the tight crop; thicken very sparse strokes (black ink = low value)
    crop_ink_ratio = float(np.mean(np.any(cropped < 235, axis=-1)))
    if crop_ink_ratio < 0.08:
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        cropped = cv2.erode(cropped, kernel, iterations=1)

    side = max(w, h, 32)
    pad = max(int(side * pad_ratio), 12)
    canvas_side = side + 2 * pad

    square = np.full((canvas_side, canvas_side, 3), 255, dtype=np.uint8)
    offset_x = (canvas_side - w) // 2
    offset_y = (canvas_side - h) // 2
    square[offset_y : offset_y + h, offset_x : offset_x + w] = cropped
    return Image.fromarray(square, mode="RGB")


def extract_edge_contour_image(image: Image.Image, target_size: int = 384) -> Image.Image:
    """Extract a clean white-background, dark-stroke structural contour proxy for an RGB photo.

    Encoded offline with the same SigLIP/OpenCLIP backbone into Qdrant's `'edge'` named vector
    so freehand sketches match object geometry without loading a second SBIR neural network.
    """
    rgb = np.asarray(image.convert("RGB"), dtype=np.uint8)
    h, w = rgb.shape[:2]
    scale = target_size / float(max(h, w, 1))
    resized = cv2.resize(
        rgb,
        (max(32, int(w * scale)), max(32, int(h * scale))),
        interpolation=cv2.INTER_AREA,
    )

    gray = cv2.cvtColor(resized, cv2.COLOR_RGB2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0.8)

    # Median-anchored automatic Canny thresholds
    med = float(np.median(blurred))
    low = int(max(15, 0.66 * med))
    high = int(min(240, max(low + 30, 1.33 * med)))
    edges = cv2.Canny(blurred, low, high)

    # Slightly thicken structural edges so they align with human sketch strokes
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    thick_edges = cv2.dilate(edges, kernel, iterations=1)

    # Invert to pure white background (255) with dark charcoal strokes (18)
    canvas = np.full(thick_edges.shape, 255, dtype=np.uint8)
    canvas[thick_edges > 0] = 18
    return Image.fromarray(canvas, mode="L").convert("RGB")
