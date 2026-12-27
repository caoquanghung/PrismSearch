from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Query

from ...core.service import RetrievalService
from ...schemas.search import SearchRequest, SearchResponse
from ..deps import get_retrieval_service

router = APIRouter(prefix="/api/search", tags=["search"])


@router.post("", response_model=SearchResponse)
async def execute_multimodal_search(
    payload: SearchRequest,
    service: RetrievalService = Depends(get_retrieval_service),
) -> SearchResponse:
    return await asyncio.to_thread(service.search, payload)


@router.get("/similar/{image_id}", response_model=SearchResponse)
async def find_similar_images(
    image_id: str,
    top_k: int = Query(default=24, ge=1, le=100),
    service: RetrievalService = Depends(get_retrieval_service),
) -> SearchResponse:
    return await asyncio.to_thread(service.find_similar, image_id, top_k)
