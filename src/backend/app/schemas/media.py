from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

AspectBucket = Literal["landscape", "portrait", "square"]
ColorFamily = Literal[
    "red",
    "orange",
    "yellow",
    "green",
    "cyan",
    "blue",
    "purple",
    "pink",
    "neutral",
]


class ImageRecord(BaseModel):
    """Canonical metadata record for an indexed image."""

    id: str
    filename: str
    image_url: str
    thumbnail_url: str | None = None
    title: str
    caption: str = ""
    category: str = "general"
    tags: list[str] = Field(default_factory=list)
    width: int
    height: int
    aspect_bucket: AspectBucket = "landscape"
    dominant_color: ColorFamily = "neutral"
    dominant_hex: str = "#808080"
    palette: list[str] = Field(default_factory=list)
    author: str = ""
    source_url: str = ""


class CatalogStats(BaseModel):
    """Summary statistics and facet counts for the active Qdrant image collection."""

    total_images: int
    categories: dict[str, int] = Field(default_factory=dict)
    colors: dict[str, int] = Field(default_factory=dict)
    aspect_buckets: dict[str, int] = Field(default_factory=dict)
    encoder_id: str
    embedding_dim: int
    index_ready: bool
    has_edge_vectors: bool = False
    profile: str = "local"
    vlm_rewriter_available: bool = False
