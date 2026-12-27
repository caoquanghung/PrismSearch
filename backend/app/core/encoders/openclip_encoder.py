from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path
from threading import Lock
from typing import Literal

import numpy as np
from PIL import Image

from ..device import resolve_compute_device
from .base import MultimodalEncoder, l2_normalize


class OpenCLIPEncoder(MultimodalEncoder):
    """Production OpenCLIP / SigLIP multimodal encoder tuned for Apple Silicon MPS (8GB RAM)."""

    def __init__(
        self,
        model_name: str = "ViT-B-32",
        pretrained: str = "laion2b_s34b_b79k",
        preferred_device: Literal["auto", "mps", "cuda", "cpu"] = "auto",
        cache_dir: Path | None = None,
    ) -> None:
        self._model_name = model_name
        self._pretrained = pretrained
        self._device = resolve_compute_device(preferred_device)
        self._cache_dir = str(cache_dir) if cache_dir is not None else None

        self._model = None
        self._preprocess = None
        self._tokenizer = None
        self._embedding_dim: int = 512
        self._lock = Lock()

    @property
    def encoder_id(self) -> str:
        return f"openclip:{self._model_name}/{self._pretrained}"

    @property
    def embedding_dim(self) -> int:
        return self._embedding_dim

    @property
    def device(self) -> str:
        return self._device

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def warmup(self) -> None:
        self._ensure_loaded()

    def _ensure_loaded(self) -> None:
        if self._model is not None:
            return
        with self._lock:
            if self._model is not None:
                return
            import open_clip
            import torch

            model, _, preprocess = open_clip.create_model_and_transforms(
                self._model_name,
                pretrained=self._pretrained,
                device=self._device,
                cache_dir=self._cache_dir,
            )
            model.eval()
            for param in model.parameters():
                param.requires_grad_(False)

            tokenizer = open_clip.get_tokenizer(self._model_name)

            # Probe output embedding dimension once
            with torch.inference_mode():
                dummy_tokens = tokenizer(["warmup"]).to(self._device)
                dummy_feat = model.encode_text(dummy_tokens)
                self._embedding_dim = int(dummy_feat.shape[-1])

            self._model = model
            self._preprocess = preprocess
            self._tokenizer = tokenizer

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._embedding_dim), dtype=np.float32)
        self._ensure_loaded()
        import torch

        assert self._model is not None and self._tokenizer is not None
        with torch.inference_mode():
            tokens = self._tokenizer(list(texts)).to(self._device)
            feats = self._model.encode_text(tokens)
            arr = feats.detach().to("cpu", dtype=torch.float32).numpy()
        return l2_normalize(arr)

    def encode_images(self, images: Sequence[Image.Image]) -> np.ndarray:
        if not images:
            return np.zeros((0, self._embedding_dim), dtype=np.float32)
        self._ensure_loaded()
        import torch

        assert self._model is not None and self._preprocess is not None
        tensors = [self._preprocess(img.convert("RGB")) for img in images]
        batch = torch.stack(tensors, dim=0).to(self._device)
        with torch.inference_mode():
            feats = self._model.encode_image(batch)
            arr = feats.detach().to("cpu", dtype=torch.float32).numpy()
        return l2_normalize(arr)
