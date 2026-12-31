from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Sequence

import numpy as np
from PIL import Image


def l2_normalize(matrix: np.ndarray, eps: float = 1e-12) -> np.ndarray:
    """L2-normalize a 1D vector or 2D matrix along the last axis in float32."""
    arr = np.asarray(matrix, dtype=np.float32)
    norms = np.linalg.norm(arr, axis=-1, keepdims=True)
    norms = np.maximum(norms, eps)
    return (arr / norms).astype(np.float32)


class MultimodalEncoder(ABC):
    """Unified contract for projecting text, photos, and freehand sketches into a shared unit hypersphere."""

    @property
    @abstractmethod
    def encoder_id(self) -> str:
        """Stable identifier persisted in index_meta.json to prevent space mismatches."""

    @property
    @abstractmethod
    def embedding_dim(self) -> int:
        """Dimensionality D of emitted unit vectors."""

    @property
    @abstractmethod
    def device(self) -> str:
        """Active compute device ('mps', 'cuda', 'cpu')."""

    @property
    @abstractmethod
    def is_loaded(self) -> bool:
        """Whether heavy weights are currently resident in memory."""

    def warmup(self) -> None:
        """Optional hook to eagerly initialize weights during startup."""

    @abstractmethod
    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        """Encode N text strings into L2-normalized float32 array of shape (N, D)."""

    @abstractmethod
    def encode_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        """Encode N RGB PIL images into L2-normalized float32 array of shape (N, D)."""

    def encode_text(self, text: str) -> np.ndarray:
        return self.encode_texts([text])[0]

    def encode_image(self, image: Image.Image) -> np.ndarray:
        return self.encode_images([image])[0]

    def encode_sketch(self, sketch: Image.Image) -> np.ndarray:
        """Encode a freehand sketch after spatial stroke normalization."""
        from .preprocess import preprocess_sketch_canvas

        cleaned = preprocess_sketch_canvas(sketch)
        return self.encode_image(cleaned)
