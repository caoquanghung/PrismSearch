from __future__ import annotations

from fastapi import APIRouter, Depends

from ...core.service import RetrievalService
from ...schemas.media import CatalogStats, ImageRecord
from ..deps import get_retrieval_service

router = APIRouter(prefix="/api/catalog", tags=["catalog"])


@router.get("/stats", response_model=CatalogStats)
def get_catalog_stats(
    service: RetrievalService = Depends(get_retrieval_service),
) -> CatalogStats:
    return service.get_catalog_stats()


@router.get("/images/{image_id}", response_model=ImageRecord)
def get_image_detail(
    image_id: str,
    service: RetrievalService = Depends(get_retrieval_service),
) -> ImageRecord:
    return service.get_image(image_id)
