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
    encoder_id: str
    encoder_loaded: bool
    openclip_available: bool
    device: str
    index_ready: bool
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
        encoder_id=service.encoder.encoder_id,
        encoder_loaded=service.encoder.is_loaded,
        openclip_available=is_openclip_installed(),
        device=service.encoder.device,
        index_ready=service.vector_store.is_ready,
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
