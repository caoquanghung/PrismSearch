from __future__ import annotations

import importlib.util
import json

from ...config import Settings
from .base import MultimodalEncoder, l2_normalize
from .mock_encoder import MockMultimodalEncoder
from .openclip_encoder import OpenCLIPEncoder


def is_openclip_installed() -> bool:
    return (
        importlib.util.find_spec("torch") is not None
        and importlib.util.find_spec("open_clip") is not None
    )


def _read_persisted_meta(settings: Settings) -> dict[str, object] | None:
    for meta_path in (
        settings.qdrant_dir / "index_meta.json",
        settings.index_dir / "index_meta.json",
    ):
        if meta_path.exists():
            try:
                return json.loads(meta_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
    return None


def create_encoder(settings: Settings) -> MultimodalEncoder:
    """Factory selecting the appropriate MultimodalEncoder aligned with active profile & index."""
    if settings.encoder_backend == "mock":
        return MockMultimodalEncoder()

    if settings.encoder_backend == "openclip":
        return OpenCLIPEncoder(
            model_name=settings.model_name or "ViT-B-16-SigLIP",
            pretrained=settings.model_pretrained or "webli",
            preferred_device=settings.device or "auto",
            use_fp16=bool(settings.use_fp16),
            cache_dir=settings.model_cache_dir,
        )

    # "auto" mode: align with persisted index metadata if available
    meta = _read_persisted_meta(settings)
    if meta is not None:
        persisted_id = str(meta.get("encoder_id", ""))
        if persisted_id.startswith("mock:"):
            return MockMultimodalEncoder(dim=int(meta.get("embedding_dim", 512)))
        if persisted_id.startswith("openclip:") and is_openclip_installed():
            _, spec = persisted_id.split(":", 1)
            if "/" in spec:
                m_name, m_pre = spec.split("/", 1)
                return OpenCLIPEncoder(
                    model_name=m_name,
                    pretrained=m_pre,
                    preferred_device=settings.device or "auto",
                    use_fp16=bool(settings.use_fp16),
                    cache_dir=settings.model_cache_dir,
                )

    if is_openclip_installed():
        return OpenCLIPEncoder(
            model_name=settings.model_name or "ViT-B-16-SigLIP",
            pretrained=settings.model_pretrained or "webli",
            preferred_device=settings.device or "auto",
            use_fp16=bool(settings.use_fp16),
            cache_dir=settings.model_cache_dir,
        )

    return MockMultimodalEncoder()


__all__ = [
    "MockMultimodalEncoder",
    "MultimodalEncoder",
    "OpenCLIPEncoder",
    "create_encoder",
    "is_openclip_installed",
    "l2_normalize",
]
