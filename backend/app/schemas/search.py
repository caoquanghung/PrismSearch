from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .media import AspectBucket, ColorFamily, ImageRecord

QueryMode = Literal["text", "sketch", "image", "composed", "similar", "browse"]


class MetadataFilter(BaseModel):
    """Structured facet filters applied alongside dense vector ranking."""

    categories: list[str] = Field(default_factory=list)
    colors: list[ColorFamily] = Field(default_factory=list)
    aspect_bucket: AspectBucket | None = None
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    """Unified multimodal query payload supporting text, sketch, image, CIR, and Rocchio feedback."""

    text: str | None = Field(
        default=None,
        description="Natural language query or modification text for Composed Image Retrieval.",
    )
    negative_text: str | None = Field(
        default=None,
        description="Concepts to subtract from the query embedding (addresses CLIP negation gap).",
    )
    sketch_data_url: str | None = Field(
        default=None,
        description="Base64 data URL (image/png or image/webp) from the HTML5 sketch canvas.",
    )
    reference_image_data_url: str | None = Field(
        default=None,
        description="Base64 data URL for an uploaded reference photo.",
    )
    reference_image_id: str | None = Field(
        default=None,
        description="Catalog image ID used as visual anchor (reuses indexed embedding directly).",
    )

    # Multimodal fusion & Rocchio relevance feedback weights
    visual_weight: float = Field(
        default=0.55,
        ge=0.0,
        le=1.0,
        description="Alpha weight for visual anchor vs. text when both are provided: α·v_vis + (1-α)·v_txt.",
    )
    negative_weight: float = Field(
        default=0.35,
        ge=0.0,
        le=1.0,
        description="Beta weight subtracted for negative_text concept.",
    )
    positive_feedback_ids: list[str] = Field(default_factory=list)
    negative_feedback_ids: list[str] = Field(default_factory=list)

    # Facet filtering & pagination
    filters: MetadataFilter = Field(default_factory=MetadataFilter)
    top_k: int = Field(default=24, ge=1, le=100)
    offset: int = Field(default=0, ge=0)


class SearchHit(BaseModel):
    rank: int
    score: float
    image: ImageRecord


class QueryDiagnostics(BaseModel):
    resolved_mode: QueryMode
    active_modalities: list[str]
    encoder_id: str
    device: str
    encode_ms: float
    search_ms: float
    total_ms: float
    total_candidates: int
    filtered_candidates: int


class SearchResponse(BaseModel):
    hits: list[SearchHit]
    total_matches: int
    diagnostics: QueryDiagnostics
