from __future__ import annotations

import json
import math
import uuid
from collections import Counter, defaultdict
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


def _greedy_mmr_rerank(
    cand_indices: np.ndarray,
    cand_scores: np.ndarray,
    embeddings_cpu: np.ndarray,
    *,
    diversity: float,
    limit: int,
) -> list[tuple[int, float]]:
    """Vectorized Maximal Marginal Relevance (MMR) reranking over candidate pool."""
    if cand_indices.size == 0:
        return []
    k = min(limit, int(cand_indices.size))
    if diversity <= 0.0 or k <= 1:
        return [(int(cand_indices[i]), float(cand_scores[i])) for i in range(k)]

    lam = 1.0 - float(np.clip(diversity, 0.0, 0.95))
    cand_vecs = embeddings_cpu[cand_indices]  # (M, D) L2-normalized

    # Normalize candidate relevance scores to [0, 1] so lambda balances relevance vs cosine redundancy
    s_min = float(cand_scores.min())
    s_max = float(cand_scores.max())
    if s_max - s_min > 1e-8:
        rel = (cand_scores - s_min) / (s_max - s_min)
    else:
        rel = np.ones_like(cand_scores)

    sim_matrix = cand_vecs @ cand_vecs.T  # (M, M)
    selected_pos: list[int] = [0]
    selected_mask = np.zeros(cand_indices.size, dtype=bool)
    selected_mask[0] = True
    max_sim_to_selected = sim_matrix[:, 0].copy()

    while len(selected_pos) < k:
        mmr_scores = lam * rel - (1.0 - lam) * max_sim_to_selected
        mmr_scores[selected_mask] = -1e9
        best_pos = int(np.argmax(mmr_scores))
        selected_pos.append(best_pos)
        selected_mask[best_pos] = True
        np.maximum(max_sim_to_selected, sim_matrix[:, best_pos], out=max_sim_to_selected)

    return [(int(cand_indices[pos]), float(cand_scores[pos])) for pos in selected_pos]


class _HotInMemoryIndex:
    """In-memory GPU/BLAS matrix + inverted BM25 index synced with Embedded Qdrant storage.

    Replaces slow per-query Python/SQLite loops in local-mode Qdrant on 25k+ items,
    cutting query latency from ~700ms down to < 5ms while keeping Qdrant as disk source-of-truth.
    """

    def __init__(
        self,
        *,
        records: list[ImageRecord],
        photo_cpu: np.ndarray,
        edge_cpu: np.ndarray | None,
        sparse_vectors: list[models.SparseVector],
    ) -> None:
        self.records = records
        self.id_to_idx: dict[str, int] = {r.id: i for i, r in enumerate(records)}
        self.photo_cpu = photo_cpu.astype(np.float32, copy=False)
        self.edge_cpu = edge_cpu.astype(np.float32, copy=False) if edge_cpu is not None else None

        # Optional CUDA acceleration for instant 25k+ matrix multiplication (~0.2ms on T4)
        self._photo_gpu = None
        self._edge_gpu = None
        try:
            import torch

            if torch.cuda.is_available() and len(records) >= 500:
                self._photo_gpu = torch.from_numpy(self.photo_cpu).to("cuda:0", dtype=torch.float16)
                if self.edge_cpu is not None:
                    self._edge_gpu = torch.from_numpy(self.edge_cpu).to(
                        "cuda:0", dtype=torch.float16
                    )
        except Exception:
            self._photo_gpu = None
            self._edge_gpu = None

        # Precompute metadata arrays for sub-millisecond facet pre-filtering & stats
        self.cats = [r.category.lower() for r in records]
        self.cols = [r.dominant_color for r in records]
        self.aspects = [r.aspect_bucket for r in records]
        self.tag_sets = [frozenset(t.lower() for t in r.tags) for r in records]

        self.cat_counts = dict(sorted(Counter(r.category for r in records).items()))
        self.col_counts = dict(sorted(Counter(r.dominant_color for r in records).items()))
        self.asp_counts = dict(sorted(Counter(r.aspect_bucket for r in records).items()))

        # Build sparse IDF inverted index matching Qdrant Modifier.IDF
        n_docs = max(1, len(records))
        postings_docs: dict[int, list[int]] = defaultdict(list)
        postings_vals: dict[int, list[float]] = defaultdict(list)
        for doc_idx, sv in enumerate(sparse_vectors):
            for term_id, val in zip(sv.indices, sv.values):
                postings_docs[term_id].append(doc_idx)
                postings_vals[term_id].append(float(val))

        self.idf: dict[int, float] = {}
        self.postings: dict[int, tuple[np.ndarray, np.ndarray]] = {}
        for term_id, d_list in postings_docs.items():
            df = len(d_list)
            self.idf[term_id] = math.log((n_docs - df + 0.5) / (df + 0.5) + 1.0)
            self.postings[term_id] = (
                np.asarray(d_list, dtype=np.int32),
                np.asarray(postings_vals[term_id], dtype=np.float32),
            )

    def build_mask(
        self,
        flt: MetadataFilter | None,
        exclude_ids: set[str] | None = None,
    ) -> np.ndarray | None:
        has_flt = flt is not None and (
            bool(flt.categories)
            or bool(flt.colors)
            or flt.aspect_bucket is not None
            or bool(flt.tags)
        )
        if not has_flt and not exclude_ids:
            return None

        mask = np.ones(len(self.records), dtype=bool)
        if flt is not None:
            if flt.categories:
                cat_set = {c.lower() for c in flt.categories}
                for i, c in enumerate(self.cats):
                    if c not in cat_set:
                        mask[i] = False
            if flt.colors:
                col_set = set(flt.colors)
                for i, c in enumerate(self.cols):
                    if mask[i] and c not in col_set:
                        mask[i] = False
            if flt.aspect_bucket is not None:
                target_asp = flt.aspect_bucket
                for i, a in enumerate(self.aspects):
                    if mask[i] and a != target_asp:
                        mask[i] = False
            if flt.tags:
                req_tags = {t.lower() for t in flt.tags}
                for i, ts in enumerate(self.tag_sets):
                    if mask[i] and not req_tags.issubset(ts):
                        mask[i] = False

        if exclude_ids:
            for ex_id in exclude_ids:
                idx = self.id_to_idx.get(ex_id)
                if idx is not None:
                    mask[idx] = False
        return mask

    def _dense_scores(self, query_vec: np.ndarray, *, use_edge: bool = False) -> np.ndarray:
        q = l2_normalize(query_vec).ravel()
        gpu_mat = self._edge_gpu if use_edge else self._photo_gpu
        if gpu_mat is not None:
            import torch

            with torch.inference_mode():
                q_t = torch.from_numpy(q).to(gpu_mat.device, dtype=torch.float16)
                return (gpu_mat @ q_t).to("cpu", dtype=torch.float32).numpy()

        cpu_mat = self.edge_cpu if (use_edge and self.edge_cpu is not None) else self.photo_cpu
        return cpu_mat @ q

    def _bm25_scores(self, sparse_vec: models.SparseVector) -> np.ndarray:
        scores = np.zeros(len(self.records), dtype=np.float32)
        for term_id, q_val in zip(sparse_vec.indices, sparse_vec.values):
            posting = self.postings.get(term_id)
            if posting is None:
                continue
            doc_ids, doc_vals = posting
            idf = self.idf[term_id]
            scores[doc_ids] += doc_vals * float(q_val) * idf
        return scores

    @staticmethod
    def _top_k_indices(scores: np.ndarray, mask: np.ndarray | None, limit: int) -> np.ndarray:
        if mask is not None:
            valid = np.flatnonzero(mask)
            if valid.size == 0:
                return valid
            sub_scores = scores[valid]
            k = min(limit, int(valid.size))
            if k >= valid.size:
                order = np.argsort(-sub_scores, kind="stable")
            else:
                part = np.argpartition(-sub_scores, k - 1)[:k]
                order = part[np.argsort(-sub_scores[part], kind="stable")]
            return valid[order]

        n = scores.size
        k = min(limit, n)
        if k == 0:
            return np.zeros(0, dtype=np.int64)
        if k >= n:
            return np.argsort(-scores, kind="stable")
        part = np.argpartition(-scores, k - 1)[:k]
        return part[np.argsort(-scores[part], kind="stable")]

    @staticmethod
    def _fuse_candidates(
        branches: list[tuple[np.ndarray, np.ndarray]],
        *,
        mode: HybridFusionMode,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Fuse branch (indices, scores) using Distribution-Based Score Fusion (DBSF) or RRF."""
        fused: dict[int, float] = {}
        for idxs, vals in branches:
            if idxs.size == 0:
                continue
            if mode == "rrf":
                for rank, doc_idx in enumerate(idxs):
                    d = int(doc_idx)
                    fused[d] = fused.get(d, 0.0) + 1.0 / (60.0 + rank + 1)
            else:
                # DBSF: normalize scores by [mu - 3*sigma, mu + 3*sigma]
                mu = float(vals.mean())
                sigma = float(vals.std())
                if sigma < 1e-6:
                    norm_vals = np.full_like(
                        vals, 0.75 if float(vals[0]) > 0 else 0.5, dtype=np.float32
                    )
                else:
                    lo = mu - 3.0 * sigma
                    norm_vals = np.clip((vals - lo) / (6.0 * sigma), 0.0, 1.0)
                for doc_idx, nv in zip(idxs, norm_vals):
                    d = int(doc_idx)
                    fused[d] = fused.get(d, 0.0) + float(nv)

        ordered = sorted(fused.items(), key=lambda x: x[1], reverse=True)
        return (
            np.asarray([k for k, _ in ordered], dtype=np.int64),
            np.asarray([v for _, v in ordered], dtype=np.float32),
        )

    def search(
        self,
        *,
        photo_query_vec: np.ndarray,
        edge_query_vec: np.ndarray | None = None,
        sparse_query_vec: models.SparseVector | None = None,
        flt: MetadataFilter | None = None,
        exclude_ids: set[str] | None = None,
        hybrid_fusion: HybridFusionMode = "dbsf",
        diversity: float = 0.0,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        mask = self.build_mask(flt, exclude_ids=exclude_ids)
        total_matches = int(mask.sum()) if mask is not None else len(self.records)
        if total_matches == 0 or offset >= total_matches:
            return [], total_matches

        cand_limit = max(100, offset + top_k + 20)
        photo_scores = self._dense_scores(photo_query_vec, use_edge=False)

        use_edge = edge_query_vec is not None and self.edge_cpu is not None
        use_bm25 = (
            sparse_query_vec is not None
            and len(sparse_query_vec.indices) > 0
            and hybrid_fusion != "dense"
        )

        if not use_edge and not use_bm25:
            cand_idxs = self._top_k_indices(photo_scores, mask, cand_limit)
            cand_vals = photo_scores[cand_idxs]
        else:
            branches: list[tuple[np.ndarray, np.ndarray]] = []
            p_idxs = self._top_k_indices(photo_scores, mask, cand_limit)
            branches.append((p_idxs, photo_scores[p_idxs]))

            if use_edge and edge_query_vec is not None:
                edge_scores = self._dense_scores(edge_query_vec, use_edge=True)
                e_idxs = self._top_k_indices(edge_scores, mask, cand_limit)
                branches.append((e_idxs, edge_scores[e_idxs]))

            if use_bm25 and sparse_query_vec is not None:
                bm25_scores = self._bm25_scores(sparse_query_vec)
                # Keep only docs with positive lexical match for BM25 branch
                pos_mask = bm25_scores > 0.0
                if mask is not None:
                    pos_mask &= mask
                b_idxs = self._top_k_indices(bm25_scores, pos_mask, cand_limit)
                if b_idxs.size > 0:
                    branches.append((b_idxs, bm25_scores[b_idxs]))

            if len(branches) == 1:
                cand_idxs, cand_vals = branches[0]
            else:
                cand_idxs, cand_vals = self._fuse_candidates(branches, mode=hybrid_fusion)

        if diversity > 0.0:
            reranked = _greedy_mmr_rerank(
                cand_idxs,
                cand_vals,
                self.photo_cpu,
                diversity=diversity,
                limit=offset + top_k,
            )
            sliced = reranked[offset : offset + top_k]
            return [(self.records[idx], score) for idx, score in sliced], total_matches

        sliced_idxs = cand_idxs[offset : offset + top_k]
        sliced_vals = cand_vals[offset : offset + top_k]
        return [
            (self.records[int(idx)], float(val)) for idx, val in zip(sliced_idxs, sliced_vals)
        ], total_matches


class QdrantVectorStore:
    """Embedded Qdrant multi-vector & hybrid retrieval store with GPU/BLAS Hot-Cache."""

    def __init__(self, qdrant_dir: Path | str, *, in_memory: bool = False) -> None:
        self.qdrant_dir = Path(qdrant_dir) if not in_memory else Path(":memory:")
        self._in_memory = in_memory
        self._client: QdrantClient | None = None
        self._hot: _HotInMemoryIndex | None = None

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
        self._hot = None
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

        if self._is_ready:
            self._hot = _HotInMemoryIndex(
                records=list(records),
                photo_cpu=norm_photo,
                edge_cpu=norm_edge,
                sparse_vectors=list(sparse_vectors),
            )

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

    def _hydrate_hot_cache_from_qdrant(self) -> None:
        """Scroll persisted Qdrant collection once at startup to populate GPU/BLAS Hot-Cache."""
        client = self._ensure_client()
        recs: list[ImageRecord] = []
        photo_rows: list[list[float]] = []
        edge_rows: list[list[float]] = []
        sparse_rows: list[models.SparseVector] = []

        next_offset = None
        while True:
            pts, next_offset = client.scroll(
                collection_name=COLLECTION_NAME,
                limit=1000,
                offset=next_offset,
                with_payload=True,
                with_vectors=True,
            )
            for pt in pts:
                if not pt.payload or not isinstance(pt.vector, dict):
                    continue
                recs.append(ImageRecord.model_validate(pt.payload))
                photo_rows.append(pt.vector["photo"])  # type: ignore[arg-type]
                if "edge" in pt.vector:
                    edge_rows.append(pt.vector["edge"])  # type: ignore[arg-type]
                bm = pt.vector.get("bm25")
                if isinstance(bm, models.SparseVector):
                    sparse_rows.append(bm)
                elif isinstance(bm, dict):
                    sparse_rows.append(
                        models.SparseVector(
                            indices=list(bm.get("indices", [])),
                            values=list(bm.get("values", [])),
                        )
                    )
                else:
                    sparse_rows.append(models.SparseVector(indices=[], values=[]))

            if next_offset is None:
                break

        if not recs:
            self._hot = None
            return

        photo_arr = l2_normalize(np.asarray(photo_rows, dtype=np.float32))
        edge_arr = (
            l2_normalize(np.asarray(edge_rows, dtype=np.float32))
            if len(edge_rows) == len(recs)
            else None
        )
        self._hot = _HotInMemoryIndex(
            records=recs,
            photo_cpu=photo_arr,
            edge_cpu=edge_arr,
            sparse_vectors=sparse_rows,
        )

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
        if self._is_ready:
            self._hydrate_hot_cache_from_qdrant()
        return self._is_ready

    def get_record(self, image_id: str) -> ImageRecord | None:
        if not self.is_ready:
            return None
        if self._hot is not None:
            idx = self._hot.id_to_idx.get(image_id)
            return self._hot.records[idx] if idx is not None else None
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
        if self._hot is not None:
            idx = self._hot.id_to_idx.get(image_id)
            if idx is None:
                return None
            if using == "edge" and self._hot.edge_cpu is not None:
                return self._hot.edge_cpu[idx].copy()
            return self._hot.photo_cpu[idx].copy()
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
        metadata_filter: MetadataFilter | None = None,
        exclude_ids: set[str] | None = None,
        hybrid_fusion: HybridFusionMode = "dbsf",
        diversity: float = 0.0,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        """Run single-stage or multi-stage hybrid search (Hot-Cache accelerated)."""
        if not self.is_ready:
            return [], 0

        if len(photo_query_vec.ravel()) != self._embedding_dim:
            raise ValueError(
                f"Query dim ({len(photo_query_vec.ravel())}) != index dim ({self._embedding_dim}). Rebuild index."
            )

        if self._hot is not None and not (q_filter is not None and metadata_filter is None):
            return self._hot.search(
                photo_query_vec=photo_query_vec,
                edge_query_vec=edge_query_vec,
                sparse_query_vec=sparse_query_vec,
                flt=metadata_filter,
                exclude_ids=exclude_ids,
                hybrid_fusion=hybrid_fusion,
                diversity=diversity,
                top_k=top_k,
                offset=offset,
            )

        # Fallback direct Qdrant path
        client = self._ensure_client()
        q_photo = l2_normalize(photo_query_vec).ravel().tolist()
        total_matches = self.count_filtered(q_filter)
        if total_matches == 0 or offset >= total_matches:
            return [], total_matches

        candidate_limit = max(100, offset + top_k + 20)
        mmr_cfg = (
            models.Mmr(diversity=float(diversity), candidates_limit=candidate_limit)
            if diversity > 0.0
            else None
        )
        res = client.query_points(
            collection_name=COLLECTION_NAME,
            using="photo",
            query=models.NearestQuery(nearest=q_photo, mmr=mmr_cfg),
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
        return hits, total_matches

    def recommend(
        self,
        *,
        positive_ids: list[str],
        negative_ids: list[str],
        q_filter: models.Filter | None = None,
        metadata_filter: MetadataFilter | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[tuple[ImageRecord, float]], int]:
        """Relevance feedback recommendations (Hot-Cache or Qdrant RecommendQuery)."""
        if not self.is_ready:
            return [], 0

        if self._hot is not None and not (q_filter is not None and metadata_filter is None):
            pos_vecs = [
                self._hot.photo_cpu[idx]
                for pid in positive_ids
                if (idx := self._hot.id_to_idx.get(pid)) is not None
            ]
            if not pos_vecs:
                return [], 0
            q_vec = l2_normalize(np.mean(np.stack(pos_vecs, axis=0), axis=0))
            neg_vecs = [
                self._hot.photo_cpu[idx]
                for nid in negative_ids
                if (idx := self._hot.id_to_idx.get(nid)) is not None
            ]
            if neg_vecs:
                neg_mean = l2_normalize(np.mean(np.stack(neg_vecs, axis=0), axis=0))
                q_vec = l2_normalize(q_vec - 0.5 * neg_mean)
            ex = set(positive_ids) | set(negative_ids)
            return self._hot.search(
                photo_query_vec=q_vec,
                flt=metadata_filter,
                exclude_ids=ex,
                hybrid_fusion="dense",
                top_k=top_k,
                offset=offset,
            )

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
        metadata_filter: MetadataFilter | None = None,
        top_k: int = 24,
        offset: int = 0,
    ) -> tuple[list[ImageRecord], int]:
        """Browse catalog records with pre-filtering and offset pagination."""
        if not self.is_ready:
            return [], 0

        if self._hot is not None and not (q_filter is not None and metadata_filter is None):
            mask = self._hot.build_mask(metadata_filter)
            if mask is None:
                total = len(self._hot.records)
                return self._hot.records[offset : offset + top_k], total
            valid = np.flatnonzero(mask)
            total = int(valid.size)
            sliced = valid[offset : offset + top_k]
            return [self._hot.records[int(i)] for i in sliced], total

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

        if self._hot is not None:
            return CatalogStats(
                total_images=self._total_count,
                categories=self._hot.cat_counts,
                colors=self._hot.col_counts,
                aspect_buckets=self._hot.asp_counts,
                encoder_id=self._encoder_id,
                embedding_dim=self._embedding_dim,
                index_ready=self.is_ready,
                has_edge_vectors=self._has_edge_vectors,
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
