from __future__ import annotations

import hashlib
from collections.abc import Sequence

import numpy as np
from PIL import Image

from .base import MultimodalEncoder, l2_normalize

# Shared low-dimensional color/concept anchor slots (indices 0..15) so mock text & mock visual
# queries exhibit meaningful alignment in offline smoke tests before OpenCLIP weights are installed.
_COLOR_ANCHORS: dict[str, tuple[float, float, float]] = {
    "red": (1.0, 0.1, 0.1),
    "crimson": (0.9, 0.1, 0.2),
    "sunset": (1.0, 0.45, 0.15),
    "orange": (1.0, 0.55, 0.1),
    "autumn": (0.9, 0.5, 0.15),
    "yellow": (0.95, 0.9, 0.15),
    "gold": (0.95, 0.8, 0.2),
    "green": (0.15, 0.85, 0.25),
    "forest": (0.1, 0.65, 0.2),
    "nature": (0.2, 0.75, 0.3),
    "cyan": (0.1, 0.85, 0.9),
    "ocean": (0.1, 0.45, 0.9),
    "sea": (0.1, 0.5, 0.85),
    "blue": (0.15, 0.35, 0.95),
    "sky": (0.35, 0.65, 1.0),
    "night": (0.1, 0.12, 0.25),
    "purple": (0.6, 0.2, 0.9),
    "neon": (0.8, 0.2, 0.95),
    "pink": (0.95, 0.35, 0.7),
}


class MockMultimodalEncoder(MultimodalEncoder):
    """Zero-download deterministic 512-D encoder for instant tests and offline dev boot."""

    def __init__(self, dim: int = 512) -> None:
        self._dim = dim

    @property
    def encoder_id(self) -> str:
        return f"mock:deterministic-{self._dim}d"

    @property
    def embedding_dim(self) -> int:
        return self._dim

    @property
    def device(self) -> str:
        return "cpu"

    @property
    def is_loaded(self) -> bool:
        return True

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        out = np.zeros((len(texts), self._dim), dtype=np.float32)
        for idx, raw in enumerate(texts):
            vec = np.zeros(self._dim, dtype=np.float32)
            cleaned = raw.lower().strip()
            tokens = [t.strip(".,!?;:()[]\"'") for t in cleaned.split() if t.strip()]

            # 1. Color/atmosphere semantic channels (dims 0..2)
            rgb_acc = np.zeros(3, dtype=np.float32)
            matched = 0
            for tok in tokens:
                if tok in _COLOR_ANCHORS:
                    rgb_acc += np.asarray(_COLOR_ANCHORS[tok], dtype=np.float32)
                    matched += 1
            if matched > 0:
                vec[0:3] = (rgb_acc / matched) * 2.5

            # 2. Deterministic character 3-gram + token projection into dims 16..D
            padded = f"^{cleaned}$"
            features = tokens + [padded[i : i + 3] for i in range(max(0, len(padded) - 2))]
            for feat in features:
                digest = hashlib.blake2b(feat.encode("utf-8"), digest_size=8).digest()
                h = int.from_bytes(digest, "little")
                slot = 16 + (h % (self._dim - 16))
                sign = 1.0 if ((h >> 32) & 1) == 0 else -1.0
                vec[slot] += sign

            if np.allclose(vec, 0.0):
                vec[16] = 1.0
            out[idx] = vec
        return l2_normalize(out)

    def encode_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        out = np.zeros((len(images), self._dim), dtype=np.float32)
        for idx, img in enumerate(images):
            vec = np.zeros(self._dim, dtype=np.float32)
            small = img.convert("RGB").resize((16, 16), Image.Resampling.BILINEAR)
            arr = np.asarray(small, dtype=np.float32) / 255.0  # (16, 16, 3)

            # Global mean RGB in dims 0..2 (aligns with color keywords!)
            vec[0:3] = arr.mean(axis=(0, 1)) * 2.5
            # RGB standard deviation & aspect/contrast cues in dims 3..8
            vec[3:6] = arr.std(axis=(0, 1))
            gray = arr.mean(axis=-1)
            gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
            gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
            edge_map = np.hypot(gx, gy)  # (16, 16) — captures sketch & photo contours!

            # 8x8 spatial edge descriptor in dims 16..80
            edge_8x8 = edge_map.reshape(8, 2, 8, 2).mean(axis=(1, 3)).ravel()
            vec[16:80] = edge_8x8 * 3.0

            # 8x8 spatial RGB thumbnails in dims 80..272
            rgb_8x8 = arr.reshape(8, 2, 8, 2, 3).mean(axis=(1, 3)).ravel()
            vec[80:272] = rgb_8x8

            out[idx] = vec
        return l2_normalize(out)
