#!/usr/bin/env python3
"""Build persistent Embedded Qdrant multi-vector index (`photo` + `edge` + sparse `bm25`)."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from app.config import get_settings
from app.core.device import release_device_cache
from app.core.encoders import MockMultimodalEncoder, OpenCLIPEncoder, is_openclip_installed
from app.core.encoders.preprocess import extract_edge_contour_image
from app.core.index import QdrantVectorStore
from app.core.query_parser import build_sparse_bm25_vector
from app.schemas.media import ImageRecord
from image_features import extract_visual_metadata

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def load_or_discover_records(raw_dir: Path, manifest_path: Path) -> list[tuple[ImageRecord, Path]]:
    """Return list of (ImageRecord, source_image_path) pairs from manifest.jsonl or raw_dir."""
    if manifest_path.exists():
        pairs: list[tuple[ImageRecord, Path]] = []
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            import json

            raw_obj = json.loads(line)
            local_override = raw_obj.pop("local_path", None)
            rec = ImageRecord.model_validate(raw_obj)
            img_path = Path(local_override) if local_override else (raw_dir / rec.filename)
            if img_path.exists():
                pairs.append((rec, img_path))
        if pairs:
            return pairs

    discovered: list[tuple[ImageRecord, Path]] = []
    if not raw_dir.exists():
        return discovered

    for path in sorted(raw_dir.iterdir()):
        if not (path.is_file() and path.suffix.lower() in SUPPORTED_EXTS):
            continue
        with Image.open(path) as im:
            w, h = im.size
            bucket, dom_family, dom_hex, palette = extract_visual_metadata(im)
        rec = ImageRecord(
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
        discovered.append((rec, path))
    return discovered


def ensure_thumbnail(
    src_path: Path, thumb_dir: Path, rec: ImageRecord, max_side: int = 480
) -> ImageRecord:
    """Ensure a lightweight WebP thumbnail exists for fast grid/tunnel rendering."""
    if rec.image_url.startswith("http://") or rec.image_url.startswith("https://"):
        return rec
    thumb_dir.mkdir(parents=True, exist_ok=True)
    thumb_name = f"{Path(rec.filename).stem}.webp"
    thumb_path = thumb_dir / thumb_name
    if not thumb_path.exists():
        with Image.open(src_path) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if max(w, h) > max_side:
                scale = max_side / float(max(w, h))
                rgb = rgb.resize(
                    (max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS
                )
            rgb.save(thumb_path, format="WEBP", quality=80)
    return rec.model_copy(update={"thumbnail_url": f"/thumbnails/{thumb_name}"})


def main() -> None:
    parser = argparse.ArgumentParser(description="Build Qdrant multi-vector hybrid index")
    parser.add_argument(
        "--no-edge", action="store_true", help="Skip offline Canny edge vector indexing"
    )
    parser.add_argument(
        "--no-thumbnails", action="store_true", help="Skip generating WebP thumbnails"
    )
    parser.add_argument(
        "--limit", type=int, default=0, help="Optional cap on indexed images (0=all)"
    )
    args = parser.parse_args()

    settings = get_settings()
    manifest_path = settings.processed_dir / "manifest.jsonl"
    pairs = load_or_discover_records(settings.raw_images_dir, manifest_path)
    if args.limit > 0:
        pairs = pairs[: args.limit]
    if not pairs:
        raise SystemExit(
            f"No images found in {settings.raw_images_dir} or {manifest_path}. "
            "Run `make seed` or `scripts/download_dataset.py` first."
        )

    if settings.encoder_backend == "mock":
        encoder = MockMultimodalEncoder()
    elif settings.encoder_backend == "openclip" or is_openclip_installed():
        encoder = OpenCLIPEncoder(
            model_name=settings.model_name or "ViT-B-16-SigLIP",
            pretrained=settings.model_pretrained or "webli",
            preferred_device=settings.device or "auto",
            use_fp16=bool(settings.use_fp16),
            cache_dir=settings.model_cache_dir,
        )
    else:
        print(
            "[index] OpenCLIP not installed in current venv; falling back to MockMultimodalEncoder."
        )
        encoder = MockMultimodalEncoder()

    print(
        f"[index] Profile={settings.profile} | Encoder={encoder.encoder_id} | "
        f"Device={encoder.device} | EdgeBranch={not args.no_edge}"
    )

    t0 = time.perf_counter()
    encoder.warmup()

    bs = max(1, settings.index_batch_size or 32)
    records: list[ImageRecord] = []
    photo_batches: list[np.ndarray] = []
    edge_batches: list[np.ndarray] = []
    sparse_vecs = []

    for start in range(0, len(pairs), bs):
        chunk = pairs[start : start + bs]
        pil_photos: list[Image.Image] = []
        pil_edges: list[Image.Image] = []

        for rec, src_path in chunk:
            updated_rec = (
                rec
                if args.no_thumbnails
                else ensure_thumbnail(src_path, settings.thumbnails_dir, rec)
            )
            records.append(updated_rec)

            with Image.open(src_path) as im:
                rgb = im.convert("RGB")
                pil_photos.append(rgb)
                if not args.no_edge:
                    pil_edges.append(extract_edge_contour_image(rgb, target_size=384))

            sparse_vecs.append(
                build_sparse_bm25_vector(
                    "",
                    field_weights={
                        updated_rec.title: 3.0,
                        updated_rec.category: 2.0,
                        " ".join(updated_rec.tags): 2.0,
                        updated_rec.caption: 1.0,
                        updated_rec.dominant_color: 1.5,
                    },
                )
            )

        photo_batches.append(encoder.encode_images(pil_photos))
        if not args.no_edge:
            edge_batches.append(encoder.encode_images(pil_edges))
        release_device_cache(encoder.device)
        print(f"  -> encoded {min(start + bs, len(pairs))}/{len(pairs)}")

    photo_embeddings = np.vstack(photo_batches).astype(np.float32)
    edge_embeddings = np.vstack(edge_batches).astype(np.float32) if not args.no_edge else None

    store = QdrantVectorStore(settings.qdrant_dir)
    store.recreate_and_upsert(
        records=records,
        photo_embeddings=photo_embeddings,
        edge_embeddings=edge_embeddings,
        sparse_vectors=sparse_vecs,
        encoder_id=encoder.encoder_id,
    )
    store.close()

    elapsed = time.perf_counter() - t0
    print(
        f"[index] Upserted {len(records)} multi-vector points ({photo_embeddings.shape[1]}-D) "
        f"into Qdrant at {settings.qdrant_dir} in {elapsed:.2f}s."
    )


if __name__ == "__main__":
    main()
