#!/usr/bin/env python3
"""Ingest real multi-topic open images (Openverse / Picsum / Local / Kaggle) into manifest.jsonl."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

import httpx
from PIL import Image, ImageOps

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from app.config import get_settings
from app.schemas.media import ImageRecord
from image_features import extract_visual_metadata

SUPPORTED_EXTS = {".jpg", ".jpeg", ".png", ".webp"}

DEFAULT_OPENVERSE_TOPICS: dict[str, str] = {
    "mountain": "mountain peak landscape",
    "ocean": "ocean wave beach coast",
    "forest": "green forest pine trees",
    "architecture": "bridge tower cathedral building",
    "cat": "cat portrait feline",
    "dog": "dog puppy portrait",
    "bicycle": "bicycle street cycling",
    "car": "vintage sports car street",
    "coffee": "coffee cup latte table",
    "city": "night city street neon lights",
}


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


def download_openverse_topics(per_topic: int = 16, max_side: int = 768) -> list[ImageRecord]:
    """Download real Creative-Commons multi-topic photos with clean metadata from Openverse API."""
    settings = get_settings()
    settings.raw_images_dir.mkdir(parents=True, exist_ok=True)
    records: list[ImageRecord] = []
    seen_ids: set[str] = set()

    headers = {"User-Agent": "PrismSearch-CS419/1.0 (https://github.com/caoquanghung/PrismSearch)"}
    with httpx.Client(follow_redirects=True, timeout=20.0, headers=headers) as client:
        for category, query in DEFAULT_OPENVERSE_TOPICS.items():
            try:
                resp = client.get(
                    "https://api.openverse.org/v1/images/",
                    params={"q": query, "page_size": min(per_topic * 2, 50)},
                )
                resp.raise_for_status()
                results = resp.json().get("results", [])
            except Exception as exc:
                print(f"[openverse] Skipping topic '{category}' due to fetch error: {exc}")
                continue

            saved_for_topic = 0
            for item in results:
                if saved_for_topic >= per_topic:
                    break
                raw_id = str(item.get("id", ""))
                if not raw_id or raw_id in seen_ids:
                    continue
                img_url = item.get("thumbnail") or item.get("url")
                if not img_url:
                    continue

                try:
                    img_resp = client.get(str(img_url))
                    if img_resp.status_code != 200 or len(img_resp.content) < 2048:
                        continue
                    with Image.open(io.BytesIO(img_resp.content)) as im:
                        if min(im.size) < 120:
                            continue
                        img_id = f"ov-{category}-{raw_id[:10]}"
                        fname = f"{img_id}.jpg"
                        dest = settings.raw_images_dir / fname
                        w, h = normalize_and_save(im, dest, max_side=max_side)
                except Exception:
                    continue

                with Image.open(dest) as saved_im:
                    bucket, dom_family, dom_hex, palette = extract_visual_metadata(saved_im)

                raw_tags = [
                    str(t.get("name", "")).strip().lower()
                    for t in (item.get("tags") or [])
                    if isinstance(t, dict) and t.get("name")
                ]
                tags = list(dict.fromkeys([category, dom_family, *raw_tags]))[:8]
                title = str(item.get("title") or f"{category.title()} Scene").strip()[:120]
                author = str(item.get("creator") or "Openverse Contributor").strip()[:60]

                records.append(
                    ImageRecord(
                        id=img_id,
                        filename=fname,
                        image_url=f"/media/{fname}",
                        title=title,
                        caption=f"{title} — {category} ({', '.join(tags[:4])})",
                        category=category,
                        tags=tags,
                        width=w,
                        height=h,
                        aspect_bucket=bucket,
                        dominant_color=dom_family,
                        dominant_hex=dom_hex,
                        palette=palette,
                        author=author,
                        source_url=str(item.get("foreign_landing_url") or ""),
                    )
                )
                seen_ids.add(raw_id)
                saved_for_topic += 1
            print(f"[openverse] Topic '{category}': saved {saved_for_topic} images")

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

                img_resp = client.get(f"https://picsum.photos/id/{pic_id}/{dl_w}/{dl_h}")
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
    return records


def import_flickr_csv(
    images_dir: Path,
    captions_csv: Path,
    limit: int = 25000,
) -> list[dict[str, object]]:
    """Index a Kaggle Flickr30k/8k mounted folder in-place via local_path (zero file duplication)."""
    caption_map: dict[str, str] = {}
    with captions_csv.open("r", encoding="utf-8", errors="ignore") as fh:
        reader = csv.DictReader(fh)
        for row in reader:
            img_name = (row.get("image") or row.get("image_name") or "").strip()
            cap = (row.get("caption") or row.get("comment") or "").strip()
            if img_name and cap and img_name not in caption_map:
                caption_map[img_name] = cap

    manifest_entries: list[dict[str, object]] = []
    files = sorted(
        p for p in images_dir.iterdir() if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    for idx, path in enumerate(files[:limit]):
        try:
            with Image.open(path) as im:
                w, h = im.size
                bucket, dom_family, dom_hex, palette = extract_visual_metadata(im)
        except Exception:
            continue

        cap = caption_map.get(path.name, path.stem.replace("_", " "))
        tokens = [t.strip(".,!?:;").lower() for t in cap.split() if len(t) > 3][:8]
        rec = ImageRecord(
            id=f"fk-{idx:05d}",
            filename=path.name,
            image_url=f"/media/{path.name}",
            title=cap[:90],
            caption=cap,
            category="photography",
            tags=list(dict.fromkeys([dom_family, bucket, *tokens]))[:8],
            width=w,
            height=h,
            aspect_bucket=bucket,
            dominant_color=dom_family,
            dominant_hex=dom_hex,
            palette=palette,
            author="Flickr30k",
        )
        obj = rec.model_dump()
        obj["local_path"] = str(path.resolve())
        manifest_entries.append(obj)
    return manifest_entries


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare image corpus and manifest.jsonl")
    parser.add_argument("--import-dir", type=Path, help="Import images from local folder")
    parser.add_argument(
        "--openverse-per-topic",
        type=int,
        default=0,
        help="Fetch N real CC images per topic (10 topics)",
    )
    parser.add_argument(
        "--picsum-count", type=int, default=0, help="Download N open photos from Picsum"
    )
    parser.add_argument("--kaggle-flickr-dir", type=Path, help="Kaggle Flickr images directory")
    parser.add_argument("--kaggle-flickr-csv", type=Path, help="Kaggle Flickr captions CSV")
    parser.add_argument("--limit", type=int, default=25000, help="Max images for Kaggle import")
    parser.add_argument("--append", action="store_true", help="Append to existing manifest.jsonl")
    args = parser.parse_args()

    settings = get_settings()
    settings.processed_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = settings.processed_dir / "manifest.jsonl"

    raw_entries: list[dict[str, object]] = []
    if args.append and manifest_path.exists():
        for line in manifest_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                raw_entries.append(json.loads(line))

    existing_ids = {str(e["id"]) for e in raw_entries}

    if args.kaggle_flickr_dir and args.kaggle_flickr_csv:
        new_entries = import_flickr_csv(
            args.kaggle_flickr_dir, args.kaggle_flickr_csv, limit=args.limit
        )
    else:
        records: list[ImageRecord] = []
        if args.import_dir:
            records.extend(import_local_directory(args.import_dir))
        if args.openverse_per_topic > 0:
            records.extend(download_openverse_topics(per_topic=args.openverse_per_topic))
        if args.picsum_count > 0:
            records.extend(download_picsum_sample(count=args.picsum_count))
        new_entries = [r.model_dump() for r in records]

    if not new_entries and not (
        args.import_dir or args.openverse_per_topic or args.picsum_count or args.kaggle_flickr_dir
    ):
        parser.print_help()
        return

    added = 0
    for entry in new_entries:
        eid = str(entry["id"])
        if eid not in existing_ids:
            raw_entries.append(entry)
            existing_ids.add(eid)
            added += 1

    with manifest_path.open("w", encoding="utf-8") as fh:
        for entry in raw_entries:
            fh.write(json.dumps(entry) + "\n")

    print(f"[dataset] Added {added} new images (total manifest records: {len(raw_entries)}).")


if __name__ == "__main__":
    main()
