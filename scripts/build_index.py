#!/usr/bin/env python3
"""Build persistent L2-normalized vector index from data/processed/manifest.jsonl (or data/raw)."""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from app.config import get_settings  # noqa: E402
from app.core.device import release_device_cache  # noqa: E402
from app.core.encoders import MockMultimodalEncoder, OpenCLIPEncoder, is_openclip_installed  # noqa: E402
from app.core.index import PersistentVectorStore  # noqa: E402
from app.schemas.media import ImageRecord  # noqa: E402
from image_features import extract_visual_metadata  # noqa: E402

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_or_discover_records(raw_dir: Path, manifest_path: Path) -> list[ImageRecord]:
    if manifest_path.exists():
        records: list[ImageRecord] = []
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rec = ImageRecord.model_validate_json(line)
                if (raw_dir / rec.filename).exists():
                    records.append(rec)
        if records:
            return records

    # Auto-discover loose images in data/raw/ if manifest.jsonl does not exist yet
    discovered: list[ImageRecord] = []
    for path in sorted(raw_dir.iterdir()):
        if not (path.is_file() and path.suffix.lower() in SUPPORTED_EXTS):
            continue
        with Image.open(path) as im:
            w, h = im.size
            bucket, dom_family, dom_hex, palette = extract_visual_metadata(im)
        discovered.append(
            ImageRecord(
                id=path.stem,
                filename=path.name,
                image_url=f"/media/{path.name}",
                title=path.stem.replace("_", " ").replace("-", " ").title(),
                category="general",
                tags=[bucket, dom_family],
                width=w,
                height=h,
                aspect_bucket=bucket,
                dominant_color=dom_family,
                dominant_hex=dom_hex,
                palette=palette,
            )
        )
    return discovered


def main() -> None:
    settings = get_settings()
    manifest_path = settings.processed_dir / "manifest.jsonl"
    records = load_or_discover_records(settings.raw_images_dir, manifest_path)
    if not records:
        raise SystemExit(
            f"No images found in {settings.raw_images_dir}. Run `make seed` or `scripts/download_dataset.py` first."
        )

    if settings.encoder_backend == "mock":
        encoder = MockMultimodalEncoder()
    elif settings.encoder_backend == "openclip" or is_openclip_installed():
        encoder = OpenCLIPEncoder(
            model_name=settings.model_name,
            pretrained=settings.model_pretrained,
            preferred_device=settings.device,
            cache_dir=settings.model_cache_dir,
        )
    else:
        print(
            "[index] OpenCLIP not installed in current venv; falling back to MockMultimodalEncoder."
        )
        encoder = MockMultimodalEncoder()

    print(f"[index] Encoder: {encoder.encoder_id} | Device: {encoder.device}")
    print(f"[index] Encoding {len(records)} images in batches of {settings.index_batch_size}...")

    t0 = time.perf_counter()
    encoder.warmup()

    batch_vectors: list[np.ndarray] = []
    bs = max(1, settings.index_batch_size)
    for start in range(0, len(records), bs):
        chunk = records[start : start + bs]
        pil_batch: list[Image.Image] = []
        for rec in chunk:
            with Image.open(settings.raw_images_dir / rec.filename) as im:
                pil_batch.append(im.convert("RGB"))

        vecs = encoder.encode_images(pil_batch)
        batch_vectors.append(vecs)
        release_device_cache(encoder.device)
        print(f"  -> encoded {min(start + bs, len(records))}/{len(records)}")

    embeddings = np.vstack(batch_vectors).astype(np.float32)
    PersistentVectorStore.save(
        index_dir=settings.index_dir,
        embeddings=embeddings,
        records=records,
        encoder_id=encoder.encoder_id,
    )
    elapsed = time.perf_counter() - t0
    print(
        f"[index] Saved {embeddings.shape[0]}x{embeddings.shape[1]} float32 index to "
        f"{settings.index_dir} in {elapsed:.2f}s."
    )


if __name__ == "__main__":
    main()
