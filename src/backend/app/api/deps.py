from __future__ import annotations

from fastapi import Request

from ..config import Settings
from ..core.service import RetrievalService


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_retrieval_service(request: Request) -> RetrievalService:
    return request.app.state.retrieval_service
