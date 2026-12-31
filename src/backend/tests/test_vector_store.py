from __future__ import annotations

from pathlib import Path

import numpy as np
from app.core.index import QdrantVectorStore, build_qdrant_filter
from app.core.query_parser import build_sparse_bm25_vector
from app.schemas.media import ImageRecord
from app.schemas.search import MetadataFilter


def test_qdrant_store_persist_hybrid_filter_mmr_and_recommend(tmp_path: Path) -> None:
    records = [
        ImageRecord(
            id="a",
            filename="a.jpg",
            image_url="/media/a.jpg",
            title="Snowy Alpine Peak",
            category="nature",
            tags=["mountain", "snow"],
            width=800,
            height=600,
            aspect_bucket="landscape",
            dominant_color="blue",
        ),
        ImageRecord(
            id="b",
            filename="b.jpg",
            image_url="/media/b.jpg",
            title="Alpine Ridge Sunrise",
            category="nature",
            tags=["mountain"],
            width=800,
            height=600,
            aspect_bucket="landscape",
            dominant_color="orange",
        ),
        ImageRecord(
            id="c",
            filename="c.jpg",
            image_url="/media/c.jpg",
            title="Neon City Alley",
            category="urban",
            tags=["street", "night"],
            width=600,
            height=800,
            aspect_bucket="portrait",
            dominant_color="purple",
        ),
    ]
    photo_embs = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.98, 0.2, 0.0, 0.0],
            [0.1, 0.99, 0.0, 0.0],
        ],
        dtype=np.float32,
    )
    edge_embs = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.8, 0.6, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
        ],
        dtype=np.float32,
    )
    sparse = [
        build_sparse_bm25_vector(f"{r.title} {r.category} {' '.join(r.tags)}") for r in records
    ]

    store = QdrantVectorStore(tmp_path)
    store.recreate_and_upsert(
        records=records,
        photo_embeddings=photo_embs,
        edge_embeddings=edge_embs,
        sparse_vectors=sparse,
        encoder_id="mock:test-4d",
    )
    store.close()

    reloaded = QdrantVectorStore(tmp_path)
    assert reloaded.load() is True
    assert reloaded.count == 3
    assert reloaded.has_edge_vectors is True
    assert reloaded.image_centroid is not None

    # 1. Hybrid DBSF search + MMR diversity
    hits, total = reloaded.search_hybrid(
        photo_query_vec=np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        sparse_query_vec=build_sparse_bm25_vector("alpine snow"),
        hybrid_fusion="dbsf",
        diversity=0.5,
    )
    assert total == 3
    assert hits[0][0].id == "a"

    # 2. Pre-filtering to urban category
    flt = build_qdrant_filter(MetadataFilter(categories=["urban"]))
    f_hits, f_total = reloaded.search_hybrid(
        photo_query_vec=np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        q_filter=flt,
    )
    assert f_total == 1
    assert f_hits[0][0].id == "c"

    # 3. Native RecommendQuery (positive='a', negative='c' -> returns 'b')
    rec_hits, _ = reloaded.recommend(positive_ids=["a"], negative_ids=["c"], top_k=5)
    assert [r.id for r, _ in rec_hits] == ["b"]
    reloaded.close()
