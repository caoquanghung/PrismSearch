from __future__ import annotations

import base64
import io
from pathlib import Path

import pytest
from app.config import Settings
from app.core.encoders import MockMultimodalEncoder
from app.core.index import PersistentVectorStore
from app.core.service import RetrievalService
from app.schemas.media import ImageRecord
from PIL import Image, ImageDraw


def make_png_data_url(
    color: tuple[int, int, int] = (255, 255, 255), draw_stroke: bool = False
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
    proc_dir = tmp_path / "processed"
    idx_dir = tmp_path / "index"
    raw_dir.mkdir()
    proc_dir.mkdir()
    idx_dir.mkdir()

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
    for img_id, fname, title, cat, tags, col_name, rgb, size, bucket in samples:
        im = Image.new("RGB", size, rgb)
        im.save(raw_dir / fname)
        pil_images.append(im)
        records.append(
            ImageRecord(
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
        )

    embeddings = encoder.encode_images(pil_images)
    PersistentVectorStore.save(
        index_dir=idx_dir,
        embeddings=embeddings,
        records=records,
        encoder_id=encoder.encoder_id,
    )

    settings = Settings(
        encoder_backend="mock",
        raw_images_dir=raw_dir,
        processed_dir=proc_dir,
        index_dir=idx_dir,
    )
    return RetrievalService(settings=settings, encoder=encoder)
