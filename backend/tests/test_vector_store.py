from __future__ import annotations

from pathlib import Path

import numpy as np
from app.core.index import PersistentVectorStore, build_filter_mask
from app.schemas.media import ImageRecord
from app.schemas.search import MetadataFilter


def test_vector_store_persist_and_filtered_cosine_search(tmp_path: Path) -> None:
    records = [
        ImageRecord(
            id="a",
            filename="a.jpg",
            image_url="/media/a.jpg",
            title="A",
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
            title="B",
            category="urban",
            tags=["street"],
            width=600,
            height=800,
            aspect_bucket="portrait",
            dominant_color="orange",
        ),
    ]
    embeddings = np.array(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.8, 0.6, 0.0, 0.0],
        ],
        dtype=np.float32,
    )

    PersistentVectorStore.save(tmp_path, embeddings, records, encoder_id="mock:test-4d")

    loaded = PersistentVectorStore(tmp_path)
    assert loaded.load() is True
    assert loaded.count == 2
    assert loaded.encoder_id == "mock:test-4d"

    # Unfiltered search aligned with record 'a'
    hits, total = loaded.search(np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32))
    assert total == 2
    assert hits[0][0].id == "a"
    assert np.isclose(hits[0][1], 1.0)

    # Filtered to urban category -> only 'b' matches
    mask = build_filter_mask(loaded.records, MetadataFilter(categories=["urban"]))
    filtered_hits, filtered_total = loaded.search(
        np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32),
        candidate_mask=mask,
    )
    assert filtered_total == 1
    assert filtered_hits[0][0].id == "b"
