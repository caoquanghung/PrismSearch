from __future__ import annotations

from collections.abc import Sequence
from contextlib import nullcontext
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image

from ..device import resolve_compute_device
from .base import MultimodalEncoder, l2_normalize


class OpenCLIPEncoder(MultimodalEncoder):
    """Production OpenCLIP / SigLIP multimodal encoder (Apple MPS & NVIDIA CUDA FP16)."""

    def __init__(
        self,
        model_name: str = "ViT-B-16-SigLIP",
        pretrained: str = "webli",
        preferred_device: str = "auto",
        use_fp16: bool = False,
        cache_dir: Path | None = None,
    ) -> None:
        self._model_name = model_name
        self._pretrained = pretrained
        self._device = resolve_compute_device(preferred_device)
        self._use_fp16 = use_fp16 and self._device.startswith("cuda")
        self._cache_dir = str(cache_dir) if cache_dir is not None else None

        self._model = None
        self._preprocess = None
        self._tokenizer = None
        self._embedding_dim: int = 768 if "SigLIP" in model_name else 512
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

            precision = "fp16" if self._use_fp16 else "fp32"
            model, _, preprocess = open_clip.create_model_and_transforms(
                self._model_name,
                pretrained=self._pretrained,
                precision=precision,
                device=self._device,
                cache_dir=self._cache_dir,
            )
            model.eval()
            for param in model.parameters():
                param.requires_grad_(False)

            tokenizer = open_clip.get_tokenizer(self._model_name)

            with torch.inference_mode():
                dummy_tokens = tokenizer(["warmup"]).to(self._device)
                try:
                    dummy_feat = model.encode_text(dummy_tokens)
                except RuntimeError as exc:
                    if self._device == "mps":
                        print(
                            f"[encoder] MPS kernel incompatible with host macOS ({exc}); "
                            "falling back to CPU."
                        )
                        self._device = "cpu"
                        model = model.to("cpu")
                        dummy_feat = model.encode_text(dummy_tokens.to("cpu"))
                    else:
                        raise
                self._embedding_dim = int(dummy_feat.shape[-1])

            self._model = model
            self._preprocess = preprocess
            self._tokenizer = tokenizer

    def _autocast_ctx(self):
        import torch

        if self._use_fp16 and self._device.startswith("cuda"):
            return torch.amp.autocast("cuda", dtype=torch.float16)
        return nullcontext()

    def encode_texts(self, texts: Sequence[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, self._embedding_dim), dtype=np.float32)
        self._ensure_loaded()
        import torch

        assert self._model is not None and self._tokenizer is not None
        with self._lock, torch.inference_mode(), self._autocast_ctx():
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
        with self._lock, torch.inference_mode(), self._autocast_ctx():
            feats = self._model.encode_image(batch)
            arr = feats.detach().to("cpu", dtype=torch.float32).numpy()
        return l2_normalize(arr)
