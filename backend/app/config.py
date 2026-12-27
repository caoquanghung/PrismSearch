from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized typed configuration for PrismSearch backend & retrieval core."""

    model_config = SettingsConfigDict(
        env_prefix="PRISM_",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PrismSearch Multimodal Image Retrieval API"
    app_version: str = "0.1.0"

    # Encoder & Device settings (tuned for Apple M1 8GB RAM)
    encoder_backend: Literal["auto", "openclip", "mock"] = "auto"
    model_name: str = "ViT-B-32"
    model_pretrained: str = "laion2b_s34b_b79k"
    device: Literal["auto", "mps", "cuda", "cpu"] = "auto"
    index_batch_size: int = 32

    # Relative or absolute storage paths
    raw_images_dir: Path = PROJECT_ROOT / "data" / "raw"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"
    index_dir: Path = PROJECT_ROOT / "data" / "index"
    model_cache_dir: Path = PROJECT_ROOT / "models"

    # API & Retrieval bounds
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    default_top_k: int = 24
    max_top_k: int = 100
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]

    def resolve_paths(self) -> Settings:
        for attr in ("raw_images_dir", "processed_dir", "index_dir", "model_cache_dir"):
            value: Path = getattr(self, attr)
            if not value.is_absolute():
                setattr(self, attr, (PROJECT_ROOT / value).resolve())
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings().resolve_paths()
