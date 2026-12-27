from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Centralized Dual-Profile configuration for PrismSearch (`local` | `kaggle`)."""

    model_config = SettingsConfigDict(
        env_prefix="PRISM_",
        env_file=str(PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "PrismSearch Multimodal Image Retrieval API"
    app_version: str = "0.2.0"

    # Execution profile:
    # - "local":  Grader-safe / Mac M1 MPS / CPU (ViT-B-16-SigLIP, batch=32, VLM rewriter off)
    # - "kaggle": 2x NVIDIA T4 32GB VRAM (ViT-SO400M-14-SigLIP-384 FP16 on cuda:0 + Qwen2.5-VL-3B on cuda:1)
    profile: Literal["local", "kaggle"] = "local"

    # Encoder & Device settings (None = resolved automatically from active profile)
    encoder_backend: Literal["auto", "openclip", "mock"] = "auto"
    model_name: str | None = None
    model_pretrained: str | None = None
    device: str | None = None
    use_fp16: bool | None = None
    index_batch_size: int | None = None

    # Optional Smart VLM CIR Rewriter (auto-enabled in kaggle profile)
    enable_vlm_rewriter: bool | None = None
    vlm_model_name: str = "Qwen/Qwen2.5-VL-3B-Instruct"
    vlm_device: str = "cuda:1"

    # Relative or absolute storage paths
    raw_images_dir: Path = PROJECT_ROOT / "data" / "raw"
    thumbnails_dir: Path = PROJECT_ROOT / "data" / "thumbnails"
    processed_dir: Path = PROJECT_ROOT / "data" / "processed"
    index_dir: Path = PROJECT_ROOT / "data" / "index"
    qdrant_dir: Path = PROJECT_ROOT / "data" / "qdrant"
    model_cache_dir: Path = PROJECT_ROOT / "models"

    # API, Warmup, Cache & Retrieval bounds
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    warmup_on_startup: bool = True
    embedding_cache_size: int = 512
    default_top_k: int = 24
    max_top_k: int = 100
    cors_origins: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ]
    cors_origin_regex: str = r"https://.*\.trycloudflare\.com"

    @model_validator(mode="after")
    def apply_profile_defaults(self) -> Settings:
        if self.profile == "kaggle":
            if self.model_name is None:
                self.model_name = "ViT-SO400M-14-SigLIP-384"
            if self.model_pretrained is None:
                self.model_pretrained = "webli"
            if self.device is None:
                self.device = "cuda:0"
            if self.use_fp16 is None:
                self.use_fp16 = True
            if self.index_batch_size is None:
                self.index_batch_size = 96
            if self.enable_vlm_rewriter is None:
                self.enable_vlm_rewriter = True
        else:
            if self.model_name is None:
                self.model_name = "ViT-B-16-SigLIP"
            if self.model_pretrained is None:
                self.model_pretrained = "webli"
            if self.device is None:
                self.device = "auto"
            if self.use_fp16 is None:
                self.use_fp16 = False
            if self.index_batch_size is None:
                self.index_batch_size = 32
            if self.enable_vlm_rewriter is None:
                self.enable_vlm_rewriter = False
        return self

    def resolve_paths(self) -> Settings:
        for attr in (
            "raw_images_dir",
            "thumbnails_dir",
            "processed_dir",
            "index_dir",
            "qdrant_dir",
            "model_cache_dir",
        ):
            value: Path = getattr(self, attr)
            if not value.is_absolute():
                setattr(self, attr, (PROJECT_ROOT / value).resolve())
        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings().resolve_paths()
