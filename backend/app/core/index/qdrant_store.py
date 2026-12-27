from __future__ import annotations

import json
import uuid
from collections import Counter
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from qdrant_client import QdrantClient, models

from ...schemas.media import CatalogStats, ImageRecord
from ...schemas.search import HybridFusionMode, MetadataFilter
from ..encoders.base import l2_normalize

COLLECTION_NAME = "prism_images"
META_FILE = "index_meta.json"


def record_id_to_uuid(record_id: str) -> str:
    """Deterministic UUIDv5 mapping arbitrary string record IDs to Qdrant point IDs."""
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, record_id))


def build_qdrant_filter(
    flt: MetadataFilter,
    exclude_ids: set[str] | None = None,
) -> models.Filter | None:
    """Translate MetadataFilter and excluded IDs into a Qdrant Filter for native pre-filtering."""
    must: list[models.Condition] = []
    must_not: list[models.Condition] = []

    if flt.categories:
        cats = [c.lower() for c in flt.categories]
        if len(cats) == 1:
            must.append(
                models.FieldCondition(key="category", match=models.MatchValue(value=cats[0]))
            )
        else:
            must.append(models.FieldCondition(key="category", match=models.MatchAny(any=cats)))

    if flt.colors:
        cols = list(flt.colors)
        if len(cols) == 1:
            must.append(
                models.FieldCondition(key="dominant_color", match=models.MatchValue(value=cols[0]))
            )
        else:
            must.append(
                models.FieldCondition(key="dominant_color", match=models.MatchAny(any=cols))
            )

    if flt.aspect_bucket is not None:
        must.append(
            models.FieldCondition(
                key="aspect_bucket",
                match=models.MatchValue(value=flt.aspect_bucket),
            )
        )

    for tag in flt.tags:
        must.append(models.FieldCondition(key="tags", match=models.MatchValue(value=tag.lower())))

    if exclude_ids:
        must_not.append(
            models.HasIdCondition(has_id=[record_id_to_uuid(ex_id) for ex_id in exclude_ids])
        )

    if not must and not must_not:
        return None
    return models.Filter(must=must or None, must_not=must_not or None)


class QdrantVectorStore:
    """Embedded Qdrant multi-vector & hybrid retrieval store (`photo` + `edge` + sparse `bm25`)."""

    def __init__(self, qdrant_dir: Path | str, *, in_memory: bool = False) -> None:
        self.qdrant_dir = Path(qdrant_dir) if not in_memory else Path(":memory:")
        self._in_memory = in_memory
        self._client: QdrantClient | None = None

        self._encoder_id: str = "uninitialized"
        self._embedding_dim: int = 0
        self._has_edge_vectors: bool = False
        self._image_centroid: np.ndarray | None = None
        self._total_count: int = 0
        self._is_ready: bool = False

    @property
    def is_ready(self) -> bool:
        return self._is_ready and self._total_count > 0

    @property
    def count(self) -> int:
        return self._total_count

    @property
    def encoder_id(self) -> str:
        return self._encoder_id

    @property
    def embedding_dim(self) -> int:
        return self._embedding_dim

    @property
    def has_edge_vectors(self) -> bool:
        return self._has_edge_vectors

    @property
    def image_centroid(self) -> np.ndarray | None:
        return self._image_centroid

    def _ensure_client(self) -> QdrantClient:
        if self._client is None:
            if self._in_memory:
                self._client = QdrantClient(":memory:")
            else:
                self.qdrant_dir.mkdir(parents=True, exist_ok=True)
                self._client = QdrantClient(path=str(self.qdrant_dir))
        return self._client

    def close(self) -> None:
        if self._client is not None:
            self._client.close()
            self._client = None

    def recreate_and_upsert(
        self,
        *,
        records: Sequence[ImageRecord],
        photo_embeddings: np.ndarray,
        sparse_vectors: Sequence[models.SparseVector],
        encoder_id: str,
        edge_embeddings: np.ndarray | None = None,
        batch_size: int = 256,
    ) -> None:
        """Create or replace `prism_images` collection and persist vectors + metadata on disk."""
        if len(records) != photo_embeddings.shape[0] or len(records) != len(sparse_vectors):
            raise ValueError(
                "Mismatched lengths across records, photo_embeddings, and sparse_vectors."
            )

        has_edge = edge_embeddings is not None and edge_embeddings.shape == photo_embeddings.shape
        dim = (
            int(photo_embeddings.shape[1]) if photo_embeddings.ndim == 2 and len(records) > 0 else 0
        )
        norm_photo = (
            l2_normalize(photo_embeddings) if photo_embeddings.size > 0 else photo_embeddings
        )
        norm_edge = (
            l2_normalize(edge_embeddings)
            if has_edge and edge_embeddings is not None and edge_embeddings.size > 0
            else None
        )

        client = self._ensure_client()
        if client.collection_exists(COLLECTION_NAME):
            client.delete_collection(COLLECTION_NAME)

        vectors_cfg: dict[str, models.VectorParams] = {
            "photo": models.VectorParams(size=max(dim, 1), distance=models.Distance.COSINE),
        }
        if has_edge:
            vectors_cfg["edge"] = models.VectorParams(
                size=max(dim, 1), distance=models.Distance.COSINE
            )

        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=vectors_cfg,
            sparse_vectors_config={
                "bm25": models.SparseVectorParams(modifier=models.Modifier.IDF),
            },
        )

        for start in range(0, len(records), batch_size):
            points: list[models.PointStruct] = []
            end = min(start + batch_size, len(records))
            for idx in range(start, end):
                rec = records[idx]
                vec_map: dict[str, object] = {
                    "photo": norm_photo[idx].tolist(),
                    "bm25": sparse_vectors[idx],
                }
                if norm_edge is not None:
                    vec_map["edge"] = norm_edge[idx].tolist()

                payload = rec.model_dump()
                payload["category"] = rec.category.lower()
                payload["tags"] = [t.lower() for t in rec.tags]

                points.append(
                    models.PointStruct(
                        id=record_id_to_uuid(rec.id),
                        vector=vec_map,  # type: ignore[arg-type]
                        payload=payload,
                    )
                )
            if points:
                client.upsert(collection_name=COLLECTION_NAME, points=points)

        centroid_list: list[float] = []
        if len(records) > 0 and norm_photo.size > 0:
            centroid = l2_normalize(np.mean(norm_photo, axis=0))
            self._image_centroid = centroid
            centroid_list = centroid.tolist()
        else:
            self._image_centroid = None

        self._encoder_id = encoder_id
        self._embedding_dim = dim
        self._has_edge_vectors = has_edge
        self._total_count = len(records)
        self._is_ready = len(records) > 0

        if not self._in_memory:
            self.qdrant_dir.mkdir(parents=True, exist_ok=True)
            meta = {
                "encoder_id": encoder_id,
                "embedding_dim": dim,
                "count": len(records),
                "has_edge_vectors": has_edge,
                "image_centroid": centroid_list,
                "created_at": datetime.now(UTC).isoformat(),
            }
            (self.qdrant_dir / META_FILE).write_text(json.dumps(meta, indent=2), encoding="utf-8")

    def load(self) -> bool:
        if self._in_memory:
            return self.is_ready

        meta_path = self.qdrant_dir / META_FILE
        if not meta_path.exists():
            self._is_ready = False
            self._total_count = 0
            return False

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        client = self._ensure_client()
        if not client.collection_exists(COLLECTION_NAME):
            self._is_ready = False
            self._total_count = 0
            return False

        cnt = client.count(collection_name=COLLECTION_NAME, exact=True).count
        self._encoder_id = str(meta.get("encoder_id", "unknown"))
        self._embedding_dim = int(meta.get("embedding_dim", 0))
        self._has_edge_vectors = bool(meta.get("has_edge_vectors", False))
        centroid_raw = meta.get("image_centroid")
        self._image_centroid = (
            l2_normalize(np.asarray(centroid_raw, dtype=np.float32)) if centroid_raw else None
        )
        self._total_count = int(cnt)
        self._is_ready = cnt > 0
        return self._is_ready

    def get_record(self, image_id: str) -> ImageRecord | None:
        if not self.is_ready:
            return None
        client = self._ensure_client()
        pts = client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=[record_id_to_uuid(image_id)],
            with_payload=True,
            with_vectors=False,
        )
        if not pts or not pts[0].payload:
            return None
        return ImageRecord.model_validate(pts[0].payload)

    def get_vector(self, image_id: str, using: str = "photo") -> np.ndarray | None:
        if not self.is_ready:
            return None
        client = self._ensure_client()
        pts = client.retrieve(
            collection_name=COLLECTION_NAME,
            ids=[record_id_to_uuid(image_id)],
            with_payload=False,
            with_vectors=[using],
        )
        if not pts or not isinstance(pts[0].vector, dict):
            return None
        vec = pts[0].vector.get(using)
        if vec is None:
            return None
        return l2_normalize(np.asarray(vec, dtype=np.float32))

    def count_filtered(self, q_filter: models.Filter | None) -> int:
        if not self.is_ready:
            return 0
        client = self._ensure_client()
        return int(
            client.count(
                collection_name=COLLECTION_NAME,
                count_filter=q_filter,
                exact=True,
            ).count
        )

    def search_hybrid(
        self,
        *,
        photo_query_vec: np.ndarray,
        edge_query_vec: np.ndarray | None = None,
        sparse_query_vec: models.SparseVector | None = None,
        q_filter: models.Filter | None = None,
        hybrid_fusion: HybridFusionMode = "dbsf",
        diversity: float = 0.0,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        """Run single-stage or multi-stage Prefetch + DBSF/RRF + optional MMR in Embedded Qdrant."""
        if not self.is_ready:
            return [], 0

        client = self._ensure_client()
        q_photo = l2_normalize(photo_query_vec).ravel().tolist()
        if len(q_photo) != self._embedding_dim:
            raise ValueError(
                f"Query dim ({len(q_photo)}) != index dim ({self._embedding_dim}). Rebuild index."
            )

        total_matches = self.count_filtered(q_filter)
        if total_matches == 0 or offset >= total_matches:
            return [], total_matches

        candidate_limit = max(100, offset + top_k + 20)
        mmr_cfg = (
            models.Mmr(diversity=float(diversity), candidates_limit=candidate_limit)
            if diversity > 0.0
            else None
        )

        # Build prefetch branches when multi-branch fusion is requested
        use_edge = edge_query_vec is not None and self._has_edge_vectors
        use_bm25 = (
            sparse_query_vec is not None
            and len(sparse_query_vec.indices) > 0
            and hybrid_fusion != "dense"
        )

        if not use_edge and not use_bm25:
            res = client.query_points(
                collection_name=COLLECTION_NAME,
                using="photo",
                query=models.NearestQuery(nearest=q_photo, mmr=mmr_cfg),
                query_filter=q_filter,
                limit=top_k,
                offset=offset,
                with_payload=True,
            )
        else:
            prefetches: list[models.Prefetch] = [
                models.Prefetch(
                    query=models.NearestQuery(nearest=q_photo, mmr=mmr_cfg),
                    using="photo",
                    filter=q_filter,
                    limit=candidate_limit,
                )
            ]
            if use_edge and edge_query_vec is not None:
                q_edge = l2_normalize(edge_query_vec).ravel().tolist()
                prefetches.append(
                    models.Prefetch(
                        query=models.NearestQuery(nearest=q_edge, mmr=mmr_cfg),
                        using="edge",
                        filter=q_filter,
                        limit=candidate_limit,
                    )
                )
            if use_bm25 and sparse_query_vec is not None:
                prefetches.append(
                    models.Prefetch(
                        query=sparse_query_vec,
                        using="bm25",
                        filter=q_filter,
                        limit=candidate_limit,
                    )
                )

            fusion_enum = models.Fusion.RRF if hybrid_fusion == "rrf" else models.Fusion.DBSF
            res = client.query_points(
                collection_name=COLLECTION_NAME,
                prefetch=prefetches,
                query=models.FusionQuery(fusion=fusion_enum),
                limit=top_k,
                offset=offset,
                with_payload=True,
            )

        hits = [
            (ImageRecord.model_validate(pt.payload), float(pt.score))
            for pt in res.points
            if pt.payload is not None
        ]
        return hits, total_matches

    def recommend(
        self,
        *,
        positive_ids: list[str],
        negative_ids: list[str],
        q_filter: models.Filter | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        """Native Qdrant RecommendQuery for feedback-only exploration."""
        if not self.is_ready:
            return [], 0
        client = self._ensure_client()

        pos_uuids = [record_id_to_uuid(i) for i in positive_ids]
        neg_uuids = [record_id_to_uuid(i) for i in negative_ids]
        total_matches = max(0, self.count_filtered(q_filter) - len(set(pos_uuids + neg_uuids)))

        res = client.query_points(
            collection_name=COLLECTION_NAME,
            using="photo",
            query=models.RecommendQuery(
                recommend=models.RecommendInput(
                    positive=pos_uuids,  # type: ignore[arg-type]
                    negative=neg_uuids or None,  # type: ignore[arg-type]
                    strategy=models.RecommendStrategy.AVERAGE_VECTOR,
                )
            ),
            query_filter=q_filter,
            limit=top_k,
            offset=offset,
            with_payload=True,
        )
        hits = [
            (ImageRecord.model_validate(pt.payload), float(pt.score))
            for pt in res.points
            if pt.payload is not None
        ]
        return hits, max(total_matches, len(hits))

    def browse(
        self,
        *,
        q_filter: models.Filter | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[ImageRecord], int]:
        """Browse catalog records with optional Qdrant payload pre-filtering and offset pagination."""
        if not self.is_ready:
            return [], 0
        client = self._ensure_client()
        total_matches = self.count_filtered(q_filter)
        if total_matches == 0 or offset >= total_matches:
            return [], total_matches

        points, _ = client.scroll(
            collection_name=COLLECTION_NAME,
            scroll_filter=q_filter,
            limit=offset + top_k,
            with_payload=True,
            with_vectors=False,
        )
        sliced = points[offset : offset + top_k]
        return [
            ImageRecord.model_validate(pt.payload) for pt in sliced if pt.payload
        ], total_matches

    def stats(
        self,
        *,
        fallback_encoder_id: str = "uninitialized",
        fallback_dim: int = 0,
        profile: str = "local",
        vlm_rewriter_available: bool = False,
    ) -> CatalogStats:
        if not self.is_ready:
            return CatalogStats(
                total_images=0,
                encoder_id=fallback_encoder_id,
                embedding_dim=fallback_dim,
                index_ready=False,
                has_edge_vectors=False,
                profile=profile,
                vlm_rewriter_available=vlm_rewriter_available,
            )

        client = self._ensure_client()
        cats: Counter[str] = Counter()
        cols: Counter[str] = Counter()
        asps: Counter[str] = Counter()

        next_offset = None
        while True:
            pts, next_offset = client.scroll(
                collection_name=COLLECTION_NAME,
                limit=500,
                offset=next_offset,
                with_payload=["category", "dominant_color", "aspect_bucket"],
                with_vectors=False,
            )
            for pt in pts:
                if not pt.payload:
                    continue
                cats[str(pt.payload.get("category", "general"))] += 1
                cols[str(pt.payload.get("dominant_color", "neutral"))] += 1
                asps[str(pt.payload.get("aspect_bucket", "landscape"))] += 1
            if next_offset is None:
                break

        return CatalogStats(
            total_images=self._total_count,
            categories=dict(sorted(cats.items())),
            colors=dict(sorted(cols.items())),
            aspect_buckets=dict(sorted(asps.items())),
            encoder_id=self._encoder_id,
            embedding_dim=self._embedding_dim,
            index_ready=self.is_ready,
            has_edge_vectors=self._has_edge_vectors,
            profile=profile,
            vlm_rewriter_available=vlm_rewriter_available,
        )
