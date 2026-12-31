from __future__ import annotations

import json
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from ...schemas.media import CatalogStats, ImageRecord
from ..encoders.base import l2_normalize


class PersistentVectorStore:
    """Disk-backed exact cosine vector index storing aligned embeddings.npy + records.jsonl."""

    EMBEDDINGS_FILE = "embeddings.npy"
    RECORDS_FILE = "records.jsonl"
    META_FILE = "index_meta.json"

    def __init__(self, index_dir: Path) -> None:
        self.index_dir = index_dir
        self._embeddings: np.ndarray = np.zeros((0, 0), dtype=np.float32)
        self._records: list[ImageRecord] = []
        self._id_to_idx: dict[str, int] = {}
        self._encoder_id: str = "uninitialized"
        self._embedding_dim: int = 0
        self._is_ready: bool = False

    @property
    def is_ready(self) -> bool:
        return self._is_ready and len(self._records) > 0

    @property
    def count(self) -> int:
        return len(self._records)

    @property
    def encoder_id(self) -> str:
        return self._encoder_id

    @property
    def embedding_dim(self) -> int:
        return self._embedding_dim

    @property
    def records(self) -> list[ImageRecord]:
        return self._records

    @classmethod
    def save(
        cls,
        index_dir: Path,
        embeddings: np.ndarray,
        records: Sequence[ImageRecord],
        encoder_id: str,
    ) -> None:
        if len(records) != embeddings.shape[0]:
            raise ValueError(
                f"Record count ({len(records)}) does not match embedding rows ({embeddings.shape[0]})."
            )
        index_dir.mkdir(parents=True, exist_ok=True)
        normed = l2_normalize(embeddings) if embeddings.size > 0 else embeddings.astype(np.float32)

        np.save(index_dir / cls.EMBEDDINGS_FILE, normed)

        with (index_dir / cls.RECORDS_FILE).open("w", encoding="utf-8") as fh:
            for rec in records:
                fh.write(rec.model_dump_json() + "\n")

        meta = {
            "encoder_id": encoder_id,
            "embedding_dim": int(normed.shape[1])
            if normed.ndim == 2 and normed.shape[0] > 0
            else 0,
            "count": len(records),
            "created_at": datetime.now(UTC).isoformat(),
        }
        (index_dir / cls.META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def load(self) -> bool:
        emb_path = self.index_dir / self.EMBEDDINGS_FILE
        rec_path = self.index_dir / self.RECORDS_FILE
        meta_path = self.index_dir / self.META_FILE

        if not (emb_path.exists() and rec_path.exists() and meta_path.exists()):
            self._is_ready = False
            return False

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        embeddings = np.load(emb_path).astype(np.float32, copy=False)
        records: list[ImageRecord] = []
        with rec_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                stripped = line.strip()
                if stripped:
                    records.append(ImageRecord.model_validate_json(stripped))

        if len(records) != embeddings.shape[0]:
            raise ValueError(
                "Corrupted index on disk: embeddings.npy and records.jsonl length mismatch."
            )

        self._embeddings = l2_normalize(embeddings) if embeddings.size > 0 else embeddings
        self._records = records
        self._id_to_idx = {rec.id: idx for idx, rec in enumerate(records)}
        self._encoder_id = str(meta.get("encoder_id", "unknown"))
        self._embedding_dim = (
            int(embeddings.shape[1]) if embeddings.ndim == 2 and len(records) > 0 else 0
        )
        self._is_ready = True
        return True

    def get_record(self, image_id: str) -> ImageRecord | None:
        idx = self._id_to_idx.get(image_id)
        return self._records[idx] if idx is not None else None

    def get_vector(self, image_id: str) -> np.ndarray | None:
        idx = self._id_to_idx.get(image_id)
        return self._embeddings[idx].copy() if idx is not None else None

    def search(
        self,
        query_vec: np.ndarray,
        *,
        candidate_mask: np.ndarray | None = None,
        exclude_ids: set[str] | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        if not self.is_ready:
            return [], 0

        q = l2_normalize(query_vec).ravel()
        if q.shape[0] != self._embedding_dim:
            raise ValueError(
                f"Query dim ({q.shape[0]}) != index dim ({self._embedding_dim}). Rebuild index."
            )

        scores = self._embeddings @ q  # Exact cosine similarity in float32

        valid_mask = (
            candidate_mask.copy()
            if candidate_mask is not None
            else np.ones(len(self._records), dtype=bool)
        )
        if exclude_ids:
            for ex_id in exclude_ids:
                ex_idx = self._id_to_idx.get(ex_id)
                if ex_idx is not None:
                    valid_mask[ex_idx] = False

        valid_indices = np.flatnonzero(valid_mask)
        total_matches = int(valid_indices.size)
        if total_matches == 0 or offset >= total_matches:
            return [], total_matches

        valid_scores = scores[valid_indices]
        order = np.argsort(-valid_scores, kind="stable")
        sliced = order[offset : offset + top_k]

        results = [
            (self._records[int(valid_indices[pos])], float(valid_scores[pos])) for pos in sliced
        ]
        return results, total_matches

    def browse(
        self,
        *,
        candidate_mask: np.ndarray | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[ImageRecord], int]:
        if not self.is_ready:
            return [], 0

        if candidate_mask is None:
            total = len(self._records)
            return self._records[offset : offset + top_k], total

        valid_indices = np.flatnonzero(candidate_mask)
        total = int(valid_indices.size)
        sliced = valid_indices[offset : offset + top_k]
        return [self._records[int(i)] for i in sliced], total

    def stats(
        self, fallback_encoder_id: str = "uninitialized", fallback_dim: int = 0
    ) -> CatalogStats:
        cats = Counter(r.category for r in self._records)
        cols = Counter(r.dominant_color for r in self._records)
        asps = Counter(r.aspect_bucket for r in self._records)
        return CatalogStats(
            total_images=len(self._records),
            categories=dict(sorted(cats.items())),
            colors=dict(sorted(cols.items())),
            aspect_buckets=dict(sorted(asps.items())),
            encoder_id=self._encoder_id if self._is_ready else fallback_encoder_id,
            embedding_dim=self._embedding_dim if self._is_ready else fallback_dim,
            index_ready=self.is_ready,
        )
