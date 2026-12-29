from __future__ import annotations

import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import catalog, health, search
from .config import Settings, get_settings
from .core.service import (
    IndexEncoderMismatchError,
    IndexNotReadyError,
    ResourceNotFoundError,
    RetrievalService,
)


class CachedStaticFiles(StaticFiles):
    """StaticFiles wrapper adding Cache-Control headers for smoother tunnel/browser caching."""

    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers.setdefault("Cache-Control", "public, max-age=86400")
        return response


def create_app(
    settings: Settings | None = None,
    retrieval_service: RetrievalService | None = None,
) -> FastAPI:
    cfg = settings or get_settings()
    cfg.raw_images_dir.mkdir(parents=True, exist_ok=True)
    cfg.thumbnails_dir.mkdir(parents=True, exist_ok=True)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        if getattr(application.state, "retrieval_service", None) is None:
            application.state.retrieval_service = RetrievalService(cfg)

        service: RetrievalService = application.state.retrieval_service
        if cfg.warmup_on_startup and not service.encoder.is_loaded:
            threading.Thread(
                target=service.warmup,
                name="prism-encoder-warmup",
                daemon=True,
            ).start()
        yield
        if retrieval_service is None:
            service.vector_store.close()

    application = FastAPI(
        title=cfg.app_name,
        version=cfg.app_version,
        lifespan=lifespan,
    )
    application.state.settings = cfg
    if retrieval_service is not None:
        application.state.retrieval_service = retrieval_service

    application.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(IndexNotReadyError)
    async def handle_index_not_ready(_: Request, exc: IndexNotReadyError) -> JSONResponse:
        return JSONResponse(status_code=503, content={"detail": str(exc)})

    @application.exception_handler(IndexEncoderMismatchError)
    async def handle_encoder_mismatch(_: Request, exc: IndexEncoderMismatchError) -> JSONResponse:
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @application.exception_handler(ResourceNotFoundError)
    async def handle_not_found(_: Request, exc: ResourceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @application.exception_handler(ValueError)
    async def handle_value_error(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    application.include_router(health.router)
    application.include_router(catalog.router)
    application.include_router(search.router)

    # Serve local raw images and compressed thumbnails with browser caching & symlink support
    raw_dir = cfg.raw_images_dir.resolve()
    thumb_dir = cfg.thumbnails_dir.resolve()
    application.mount(
        "/media",
        CachedStaticFiles(directory=str(raw_dir), follow_symlink=True),
        name="media",
    )
    application.mount(
        "/thumbnails",
        CachedStaticFiles(directory=str(thumb_dir), follow_symlink=True),
        name="thumbnails",
    )

    return application


app = create_app()
