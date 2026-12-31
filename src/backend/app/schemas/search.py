from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from .media import AspectBucket, ColorFamily, ImageRecord

QueryMode = Literal["text", "sketch", "image", "composed", "similar", "feedback", "browse"]
FusionMethod = Literal["slerp", "lerp"]
HybridFusionMode = Literal["dbsf", "rrf", "dense"]


class MetadataFilter(BaseModel):
    """Structured facet filters applied via Qdrant pre-filtering."""

    categories: list[str] = Field(default_factory=list)
    colors: list[ColorFamily] = Field(default_factory=list)
    aspect_bucket: AspectBucket | None = None
    tags: list[str] = Field(default_factory=list)


class SearchRequest(BaseModel):
    """Unified multimodal query payload supporting Text, Sketch, CIR, Negation, MMR & Feedback."""

    text: str | None = Field(
        default=None,
        description="Natural language query or modification text (supports 'without X', 'no X', '-X').",
    )
    negative_text: str | None = Field(
        default=None,
        description="Explicit concepts to remove via Gram-Schmidt orthogonal vector rejection.",
    )
    sketch_data_url: str | None = Field(
        default=None,
        description="Base64 data URL (image/png or image/webp) from the SketchPad canvas.",
    )
    reference_image_data_url: str | None = Field(
        default=None,
        description="Base64 data URL for an uploaded reference photo.",
    )
    reference_image_id: str | None = Field(
        default=None,
        description="Catalog image ID used as visual anchor (reuses indexed embedding directly).",
    )

    # Multimodal fusion, negation, hybrid & diversity controls
    visual_weight: float = Field(
        default=0.55,
        ge=0.0,
        le=1.0,
        description="Alpha weight for visual anchor vs. text: 1.0=visual only, 0.0=text only.",
    )
    negative_weight: float = Field(
        default=0.20,
        ge=0.0,
        le=1.0,
        description="Additional repulsion weight applied after orthogonal rejection.",
    )
    fusion_method: FusionMethod = "slerp"
    hybrid_fusion: HybridFusionMode = "dbsf"
    use_edge_branch: bool = True
    use_smart_rewriter: bool = False
    diversity: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Qdrant MMR diversity lambda (0.0=pure relevance, 0.5=balanced diversity).",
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
    profile: str
    device: str
    cache_hit: bool = False
    rewritten_prompt: str | None = None
    extracted_negatives: list[str] = Field(default_factory=list)
    rewriter_ms: float = 0.0
    encode_ms: float
    search_ms: float
    total_ms: float
    total_candidates: int
    filtered_candidates: int


class SearchResponse(BaseModel):
    hits: list[SearchHit]
    total_matches: int
    diagnostics: QueryDiagnostics
