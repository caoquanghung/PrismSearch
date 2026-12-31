from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from ...config import Settings
from ...core.encoders import is_openclip_installed
from ...core.service import RetrievalService
from ..deps import get_app_settings, get_retrieval_service

router = APIRouter(prefix="/api", tags=["system"])


class HealthResponse(BaseModel):
    status: str
    app_name: str
    version: str
    profile: str
    encoder_id: str
    encoder_loaded: bool
    openclip_available: bool
    vlm_rewriter_available: bool
    device: str
    index_ready: bool
    has_edge_vectors: bool
    indexed_images: int


@router.get("/health", response_model=HealthResponse)
def get_health(
    settings: Settings = Depends(get_app_settings),
    service: RetrievalService = Depends(get_retrieval_service),
) -> HealthResponse:
    return HealthResponse(
        status="ok",
        app_name=settings.app_name,
        version=settings.app_version,
        profile=settings.profile,
        encoder_id=service.encoder.encoder_id,
        encoder_loaded=service.encoder.is_loaded,
        openclip_available=is_openclip_installed(),
        vlm_rewriter_available=service.rewriter.is_available,
        device=service.encoder.device,
        index_ready=service.vector_store.is_ready,
        has_edge_vectors=service.vector_store.has_edge_vectors,
        indexed_images=service.vector_store.count,
    )


@router.post("/admin/reload-index")
def reload_index(
    service: RetrievalService = Depends(get_retrieval_service),
) -> dict[str, object]:
    loaded = service.reload_index()
    return {
        "reloaded": loaded,
        "indexed_images": service.vector_store.count,
        "index_encoder_id": service.vector_store.encoder_id,
    }
