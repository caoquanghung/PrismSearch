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


def create_encoder(settings: Settings) -> MultimodalEncoder:
    """Factory selecting the appropriate MultimodalEncoder aligned with config & persisted index."""
    if settings.encoder_backend == "mock":
        return MockMultimodalEncoder()

    if settings.encoder_backend == "openclip":
        return OpenCLIPEncoder(
            model_name=settings.model_name,
            pretrained=settings.model_pretrained,
            preferred_device=settings.device,
            cache_dir=settings.model_cache_dir,
        )

    # "auto" mode: align with existing persisted index if present, otherwise use OpenCLIP if installed
    meta_path = settings.index_dir / "index_meta.json"
    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            persisted_id = str(meta.get("encoder_id", ""))
            if persisted_id.startswith("mock:"):
                return MockMultimodalEncoder(dim=int(meta.get("embedding_dim", 512)))
        except (OSError, ValueError):
            pass

    if is_openclip_installed():
        return OpenCLIPEncoder(
            model_name=settings.model_name,
            pretrained=settings.model_pretrained,
            preferred_device=settings.device,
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
