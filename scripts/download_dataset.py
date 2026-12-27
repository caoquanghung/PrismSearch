#!/usr/bin/env python3
"""Ingest local image folders or download curated open photos into data/raw & manifest.jsonl."""

from __future__ import annotations

import argparse
import hashlib
import io
import sys
from pathlib import Path

import httpx
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from app.config import get_settings  # noqa: E402
from app.schemas.media import ImageRecord  # noqa: E402
from image_features import extract_visual_metadata  # noqa: E402

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def normalize_and_save(img: Image.Image, dest_path: Path, max_side: int = 896) -> tuple[int, int]:
    rgb = ImageOps.exif_transpose(img).convert("RGB")
    w, h = rgb.size
    if max(w, h) > max_side:
        scale = max_side / float(max(w, h))
        rgb = rgb.resize((max(1, int(w * scale)), max(1, int(h * scale))), Image.Resampling.LANCZOS)
    rgb.save(dest_path, format="JPEG", quality=86, optimize=True)
    return rgb.size


def import_local_directory(source_dir: Path, max_side: int = 896) -> list[ImageRecord]:
    settings = get_settings()
    settings.raw_images_dir.mkdir(parents=True, exist_ok=True)
    records: list[ImageRecord] = []

    files = sorted(
        p for p in source_dir.rglob("*") if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    for path in files:
        rel_parent = path.parent.name if path.parent != source_dir else "general"
        digest = hashlib.sha1(str(path.resolve()).encode("utf-8")).hexdigest()[:10]
        img_id = f"local-{digest}"
        fname = f"{img_id}.jpg"
        dest = settings.raw_images_dir / fname

        with Image.open(path) as raw_im:
            w, h = normalize_and_save(raw_im, dest, max_side=max_side)
        with Image.open(dest) as saved_im:
            bucket, dom_family, dom_hex, palette = extract_visual_metadata(saved_im)

        title = path.stem.replace("_", " ").replace("-", " ").strip().title() or img_id
        records.append(
            ImageRecord(
                id=img_id,
                filename=fname,
                image_url=f"/media/{fname}",
                title=title,
                category=rel_parent.lower(),
                tags=[t.lower() for t in title.split() if len(t) > 2][:6],
                width=w,
                height=h,
                aspect_bucket=bucket,
                dominant_color=dom_family,
                dominant_hex=dom_hex,
                palette=palette,
                author="Local Corpus",
            )
        )
    return records


def download_picsum_sample(count: int = 60, max_side: int = 800) -> list[ImageRecord]:
    """Download a compact royalty-free photo sample via Picsum Photos public listing API."""
    settings = get_settings()
    settings.raw_images_dir.mkdir(parents=True, exist_ok=True)
    records: list[ImageRecord] = []

    per_page = min(count, 100)
    pages = (count + per_page - 1) // per_page
    collected = 0

    with httpx.Client(follow_redirects=True, timeout=20.0) as client:
        for page in range(1, pages + 1):
            resp = client.get(
                "https://picsum.photos/v2/list",
                params={"page": page, "limit": per_page},
            )
            resp.raise_for_status()
            items = resp.json()
            for item in items:
                if collected >= count:
                    break
                pic_id = str(item["id"])
                author = str(item.get("author", "Unsplash Photographer"))
                orig_w = int(item.get("width", 800))
                orig_h = int(item.get("height", 600))
                scale = min(1.0, max_side / float(max(orig_w, orig_h, 1)))
                dl_w = max(240, int(orig_w * scale))
                dl_h = max(240, int(orig_h * scale))

                img_url = f"https://picsum.photos/id/{pic_id}/{dl_w}/{dl_h}"
                img_resp = client.get(img_url)
                if img_resp.status_code != 200:
                    continue

                img_id = f"photo-{pic_id.zfill(4)}"
                fname = f"{img_id}.jpg"
                dest = settings.raw_images_dir / fname

                with Image.open(io.BytesIO(img_resp.content)) as im:
                    w, h = normalize_and_save(im, dest, max_side=max_side)
                with Image.open(dest) as saved_im:
                    bucket, dom_family, dom_hex, palette = extract_visual_metadata(saved_im)

                records.append(
                    ImageRecord(
                        id=img_id,
                        filename=fname,
                        image_url=f"/media/{fname}",
                        title=f"Photo #{pic_id} by {author}",
                        category="photography",
                        tags=[bucket, dom_family, "photo"],
                        width=w,
                        height=h,
                        aspect_bucket=bucket,
                        dominant_color=dom_family,
                        dominant_hex=dom_hex,
                        palette=palette,
                        author=author,
                        source_url=str(item.get("url", "")),
                    )
                )
                collected += 1
                print(f"[download] ({collected}/{count}) saved {fname}")

    return records


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare image corpus and manifest.jsonl")
    parser.add_argument(
        "--import-dir", type=Path, help="Import images from an existing local directory"
    )
    parser.add_argument(
        "--picsum-count", type=int, default=0, help="Download N open photos from Picsum/Unsplash"
    )
    parser.add_argument(
        "--append",
        action="store_true",
        help="Append to existing manifest.jsonl instead of replacing",
    )
    args = parser.parse_args()

    settings = get_settings()
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = settings.processed_dir / "manifest.jsonl"

    records: list[ImageRecord] = []
    if args.append and manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(ImageRecord.model_validate_json(line))

    existing_ids = {r.id for r in records}

    new_records: list[ImageRecord] = []
    if args.import_dir:
        new_records.extend(import_local_directory(args.import_dir))
    if args.picsum_count > 0:
        new_records.extend(download_picsum_sample(count=args.picsum_count))

    if not args.import_dir and args.picsum_count <= 0:
        parser.print_help()
        return

    added = 0
    for rec in new_records:
        if rec.id not in existing_ids:
            records.append(rec)
            existing_ids.add(rec.id)
            added += 1

    with manifest_path.open("w", encoding="utf-8") as fh:
        for rec in records:
            fh.write(rec.model_dump_json() + "\n")

    print(f"[dataset] Added {added} new images (total manifest records: {len(records)}).")


if __name__ == "__main__":
    main()
