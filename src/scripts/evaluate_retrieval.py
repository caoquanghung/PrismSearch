#!/usr/bin/env python3
"""Quantitative IR evaluation & ablation benchmark (Recall@K, mAP@10, MRR, Latency)."""

from __future__ import annotations

import base64
import io
import shutil
import sys
import tempfile
import time
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

from app.config import get_settings
from app.core.encoders.preprocess import extract_edge_contour_image
from app.core.index import QdrantVectorStore
from app.core.service import RetrievalService
from app.schemas.search import SearchRequest


def _image_to_data_url(img: Image.Image) -> str:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def _ap_at_k(ranked_relevant: list[bool], k: int = 10) -> float:
    rel = ranked_relevant[:k]
    total_rel = sum(rel)
    if total_rel == 0:
        return 0.0
    hits = 0
    prec_sum = 0.0
    for idx, is_rel in enumerate(rel, start=1):
        if is_rel:
            hits += 1
            prec_sum += hits / idx
    return prec_sum / total_rel


def _eval_suite(
    name: str,
    service: RetrievalService,
    queries: list[tuple[SearchRequest, set[str]]],
) -> dict[str, float]:
    r1 = r5 = r10 = mrr = map10 = 0.0
    latencies: list[float] = []

    for req, relevant_ids in queries:
        t0 = time.perf_counter()
        res = service.search(req)
        latencies.append((time.perf_counter() - t0) * 1000.0)

        pred_ids = [h.image.id for h in res.hits]
        flags = [pid in relevant_ids for pid in pred_ids]

        r1 += 1.0 if any(flags[:1]) else 0.0
        r5 += 1.0 if any(flags[:5]) else 0.0
        r10 += 1.0 if any(flags[:10]) else 0.0
        map10 += _ap_at_k(flags, k=10)
        for rank, is_rel in enumerate(flags, start=1):
            if is_rel:
                mrr += 1.0 / rank
                break

    n = max(1, len(queries))
    return {
        "name": name,  # type: ignore[dict-item]
        "n": float(len(queries)),
        "R@1": r1 / n,
        "R@5": r5 / n,
        "R@10": r10 / n,
        "mAP@10": map10 / n,
        "MRR": mrr / n,
        "ms": float(np.mean(latencies)) if latencies else 0.0,
    }


def main() -> None:
    settings = get_settings()
    temp_dir_ctx = None
    try:
        service = RetrievalService(settings)
    except RuntimeError as exc:
        if "already accessed by another instance" not in str(exc):
            raise
        # Clone data/qdrant into an isolated temp directory when `make backend` is running live
        temp_dir_ctx = tempfile.TemporaryDirectory(prefix="prism_eval_")
        eval_qdrant = Path(temp_dir_ctx.name) / "qdrant"
        shutil.copytree(settings.qdrant_dir, eval_qdrant, ignore=shutil.ignore_patterns(".lock"))
        store = QdrantVectorStore(eval_qdrant)
        service = RetrievalService(settings, vector_store=store)

    try:
        _run_benchmark(settings, service)
    finally:
        service.vector_store.close()
        if temp_dir_ctx is not None:
            temp_dir_ctx.cleanup()


def _run_benchmark(settings, service: RetrievalService) -> None:
    if not service.vector_store.is_ready:
        raise SystemExit("Index is not ready. Run `make index` (or `make index-mock`) first.")

    service.warmup()
    records, _ = service.vector_store.browse(top_k=5000)

    by_category: dict[str, list] = defaultdict(list)
    for rec in records:
        by_category[rec.category].append(rec)

    valid_cats = [cat for cat, items in by_category.items() if len(items) >= 2]
    if not valid_cats:
        raise SystemExit("Need at least 1 category with >= 2 images to build evaluation probes.")

    # 1. Text-to-Image Probes (Dense-only vs Qdrant Hybrid DBSF vs Hybrid RRF)
    text_dense_q = []
    text_dbsf_q = []
    text_rrf_q = []
    for rec in records[:60]:
        rel_set = {rec.id}
        q_str = rec.title
        text_dense_q.append((SearchRequest(text=q_str, hybrid_fusion="dense", top_k=10), rel_set))
        text_dbsf_q.append((SearchRequest(text=q_str, hybrid_fusion="dbsf", top_k=10), rel_set))
        text_rrf_q.append((SearchRequest(text=q_str, hybrid_fusion="rrf", top_k=10), rel_set))

    # 2. CIR Probes (Anchor from Cat A + Text describing Cat B -> expect Cat B hits)
    cir_lerp_q = []
    cir_slerp_q = []
    if len(valid_cats) >= 2:
        for idx, cat_a in enumerate(valid_cats):
            cat_b = valid_cats[(idx + 1) % len(valid_cats)]
            anchor = by_category[cat_a][0]
            rel_b = {r.id for r in by_category[cat_b]}
            cir_lerp_q.append(
                (
                    SearchRequest(
                        reference_image_id=anchor.id,
                        text=f"a photo of {cat_b}",
                        visual_weight=0.30,
                        fusion_method="lerp",
                        hybrid_fusion="dense",
                        top_k=10,
                    ),
                    rel_b,
                )
            )
            cir_slerp_q.append(
                (
                    SearchRequest(
                        reference_image_id=anchor.id,
                        text=f"a photo of {cat_b}",
                        visual_weight=0.30,
                        fusion_method="slerp",
                        hybrid_fusion="dense",
                        top_k=10,
                    ),
                    rel_b,
                )
            )

    # 3. SBIR Edge-Contour Probes (Canny sketch proxy of image -> expect exact source image in Top-K)
    sbir_photo_only_q = []
    sbir_dual_edge_q = []
    for rec in records[:20]:
        img_path = settings.raw_images_dir / rec.filename
        if not img_path.exists():
            continue
        with Image.open(img_path) as im:
            contour = extract_edge_contour_image(im, target_size=256)
        sketch_url = _image_to_data_url(contour)
        rel_set = {rec.id}
        sbir_photo_only_q.append(
            (SearchRequest(sketch_data_url=sketch_url, use_edge_branch=False, top_k=10), rel_set)
        )
        sbir_dual_edge_q.append(
            (SearchRequest(sketch_data_url=sketch_url, use_edge_branch=True, top_k=10), rel_set)
        )

    suites = [
        ("Text | Dense-only", text_dense_q),
        ("Text | Qdrant Hybrid RRF", text_rrf_q),
        ("Text | Qdrant Hybrid DBSF", text_dbsf_q),
    ]
    if cir_lerp_q:
        suites.extend([("CIR | LERP", cir_lerp_q), ("CIR | Centered SLERP", cir_slerp_q)])
    if sbir_photo_only_q:
        suites.extend(
            [
                ("SBIR | Photo-only", sbir_photo_only_q),
                ("SBIR | Dual Photo+Edge", sbir_dual_edge_q),
            ]
        )

    print(
        f"\n### PrismSearch Retrieval Benchmark (`{service.vector_store.encoder_id}`, N={service.vector_store.count})\n"
    )
    print("| Ablation Configuration | Queries | R@1 | R@5 | R@10 | mAP@10 | MRR | Avg ms |")
    print("| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |")
    for label, qlist in suites:
        # Clear LRU cache before each ablation row so latency reflects true compute cost
        service._cache.clear()
        res = _eval_suite(label, service, qlist)
        print(
            f"| {label} | {int(res['n'])} | {res['R@1']:.3f} | {res['R@5']:.3f} | "
            f"{res['R@10']:.3f} | {res['mAP@10']:.3f} | {res['MRR']:.3f} | {res['ms']:.1f} |"
        )


if __name__ == "__main__":
    main()
