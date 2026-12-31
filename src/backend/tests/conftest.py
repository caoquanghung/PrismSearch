from __future__ import annotations

import base64
import io
from pathlib import Path

import pytest
from app.config import Settings
from app.core.encoders import MockMultimodalEncoder
from app.core.encoders.preprocess import extract_edge_contour_image
from app.core.index import QdrantVectorStore
from app.core.query_parser import build_sparse_bm25_vector
from app.core.service import RetrievalService
from app.schemas.media import ImageRecord
from PIL import Image, ImageDraw


def make_png_data_url(
    color: tuple[int, int, int] = (255, 255, 255),
    draw_stroke: bool = False,
) -> str:
    img = Image.new("RGB", (96, 96), color)
    if draw_stroke:
        draw = ImageDraw.Draw(img)
        draw.line((20, 70, 48, 22, 76, 70), fill=(15, 15, 15), width=4)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


@pytest.fixture()
def seeded_service(tmp_path: Path) -> RetrievalService:
    raw_dir = tmp_path / "raw"
    thumb_dir = tmp_path / "thumbnails"
    proc_dir = tmp_path / "processed"
    qdrant_dir = tmp_path / "qdrant"
    raw_dir.mkdir()
    thumb_dir.mkdir()
    proc_dir.mkdir()
    qdrant_dir.mkdir()

    encoder = MockMultimodalEncoder(dim=512)

    samples = [
        (
            "img-sunset",
            "sunset.png",
            "Golden Sunset Beach",
            "nature",
            ["sunset", "beach"],
            "orange",
            (245, 120, 40),
            (640, 400),
            "landscape",
        ),
        (
            "img-forest",
            "forest.png",
            "Misty Pine Forest",
            "nature",
            ["forest", "trees"],
            "green",
            (30, 165, 65),
            (400, 600),
            "portrait",
        ),
        (
            "img-ocean",
            "ocean.png",
            "Deep Blue Ocean Wave",
            "travel",
            ["ocean", "sea"],
            "blue",
            (30, 105, 225),
            (600, 600),
            "square",
        ),
        (
            "img-neon",
            "neon.png",
            "Cyberpunk Neon Alley",
            "urban",
            ["neon", "night"],
            "purple",
            (155, 45, 230),
            (640, 400),
            "landscape",
        ),
    ]

    records: list[ImageRecord] = []
    pil_images: list[Image.Image] = []
    edge_images: list[Image.Image] = []
    sparse_vecs = []

    for img_id, fname, title, cat, tags, col_name, rgb, size, bucket in samples:
        im = Image.new("RGB", size, rgb)
        draw = ImageDraw.Draw(im)
        draw.rectangle((40, 40, size[0] - 40, size[1] - 40), outline=(255, 255, 255), width=4)
        im.save(raw_dir / fname)
        pil_images.append(im)
        edge_images.append(extract_edge_contour_image(im))

        rec = ImageRecord(
            id=img_id,
            filename=fname,
            image_url=f"/media/{fname}",
            title=title,
            caption=f"{title} ({cat})",
            category=cat,
            tags=tags,
            width=size[0],
            height=size[1],
            aspect_bucket=bucket,  # type: ignore[arg-type]
            dominant_color=col_name,  # type: ignore[arg-type]
            dominant_hex="#{:02x}{:02x}{:02x}".format(*rgb),
        )
        records.append(rec)
        sparse_vecs.append(
            build_sparse_bm25_vector(
                "",
                field_weights={
                    rec.title: 3.0,
                    rec.category: 2.0,
                    " ".join(rec.tags): 2.0,
                    rec.dominant_color: 1.5,
                },
            )
        )

    photo_embs = encoder.encode_images(pil_images)
    edge_embs = encoder.encode_images(edge_images)

    store = QdrantVectorStore(qdrant_dir)
    store.recreate_and_upsert(
        records=records,
        photo_embeddings=photo_embs,
        edge_embeddings=edge_embs,
        sparse_vectors=sparse_vecs,
        encoder_id=encoder.encoder_id,
    )

    settings = Settings(
        profile="local",
        encoder_backend="mock",
        warmup_on_startup=False,
        raw_images_dir=raw_dir,
        thumbnails_dir=thumb_dir,
        processed_dir=proc_dir,
        qdrant_dir=qdrant_dir,
    )
    return RetrievalService(settings=settings, encoder=encoder, vector_store=store)
