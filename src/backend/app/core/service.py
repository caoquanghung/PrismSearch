from __future__ import annotations

import hashlib
import time
from collections import OrderedDict
from threading import Lock

import numpy as np
from PIL import Image

from ..config import Settings
from ..schemas.media import CatalogStats, ImageRecord
from ..schemas.search import QueryDiagnostics, SearchHit, SearchRequest, SearchResponse
from .encoders import MultimodalEncoder, create_encoder
from .encoders.preprocess import decode_data_url_image, preprocess_sketch_canvas
from .fusion import MultimodalQueryComposer
from .index import QdrantVectorStore, build_qdrant_filter
from .query_parser import build_sparse_bm25_vector, parse_multimodal_text_query
from .rewriter import RewriteResult, SmartCIRRewriter


class IndexNotReadyError(RuntimeError):
    """Raised when search is requested before the Qdrant index is built."""


class IndexEncoderMismatchError(RuntimeError):
    """Raised when active encoder_id differs from the persisted index encoder_id."""


class ResourceNotFoundError(KeyError):
    """Raised when a referenced catalog image_id does not exist."""


class _LRUValueCache[T]:
    """Thread-safe SHA-256 keyed LRU cache for query embeddings & VLM rewrites."""

    def __init__(self, maxsize: int = 512) -> None:
        self._maxsize = max(16, maxsize)
        self._store: OrderedDict[str, T] = OrderedDict()
        self._lock = Lock()

    def get(self, key: str) -> T | None:
        with self._lock:
            val = self._store.get(key)
            if val is None:
                return None
            self._store.move_to_end(key)
            return val.copy() if isinstance(val, np.ndarray) else val  # type: ignore[return-value]

    def put(self, key: str, val: T) -> None:
        with self._lock:
            stored = val.copy() if isinstance(val, np.ndarray) else val
            self._store[key] = stored  # type: ignore[assignment]
            self._store.move_to_end(key)
            while len(self._store) > self._maxsize:
                self._store.popitem(last=False)

    def clear(self) -> None:
        with self._lock:
            self._store.clear()


class RetrievalService:
    """SOTA Multimodal Retrieval Service backed by Embedded Qdrant + Hot-Cache + SigLIP + SLERP."""

    def __init__(
        self,
        settings: Settings,
        encoder: MultimodalEncoder | None = None,
        vector_store: QdrantVectorStore | None = None,
        rewriter: SmartCIRRewriter | None = None,
    ) -> None:
        self.settings = settings
        self.vector_store = vector_store or QdrantVectorStore(settings.qdrant_dir)
        self.vector_store.load()
        self.encoder = encoder or create_encoder(settings)
        self.composer = MultimodalQueryComposer()
        self.rewriter = rewriter or SmartCIRRewriter(
            model_name=settings.vlm_model_name,
            device=settings.vlm_device,
            enabled=bool(settings.enable_vlm_rewriter),
        )
        self._cache = _LRUValueCache[np.ndarray](maxsize=settings.embedding_cache_size)
        self._rewrite_cache = _LRUValueCache[RewriteResult](maxsize=256)

    def warmup(self) -> None:
        self.encoder.warmup()
        if self.rewriter.is_available:
            self.rewriter.warmup()

    def reload_index(self) -> bool:
        self._cache.clear()
        self._rewrite_cache.clear()
        return self.vector_store.load()

    def get_catalog_stats(self) -> CatalogStats:
        return self.vector_store.stats(
            fallback_encoder_id=self.encoder.encoder_id,
            fallback_dim=self.encoder.embedding_dim,
            profile=self.settings.profile,
            vlm_rewriter_available=self.rewriter.is_available,
        )

    def get_image(self, image_id: str) -> ImageRecord:
        record = self.vector_store.get_record(image_id)
        if record is None:
            raise ResourceNotFoundError(f"Image '{image_id}' not found in active index.")
        return record

    def _validate_index_alignment(self) -> None:
        if not self.vector_store.is_ready:
            raise IndexNotReadyError(
                "Qdrant vector index is empty or not built yet. Run `make seed && make index-mock` (or `make index`)."
            )
        if self.vector_store.encoder_id != self.encoder.encoder_id:
            raise IndexEncoderMismatchError(
                f"Active encoder ({self.encoder.encoder_id}) does not match persisted index "
                f"({self.vector_store.encoder_id}). Re-run `make index`."
            )

    def _encode_texts_cached(self, texts: list[str]) -> tuple[list[np.ndarray], bool]:
        """Encode texts individually with LRU cache so slider/filter tweaks hit 0ms GPU."""
        results: list[np.ndarray | None] = [None] * len(texts)
        missing_indices: list[int] = []
        missing_texts: list[str] = []
        all_hit = True

        for idx, t in enumerate(texts):
            key = f"txt:{self.encoder.encoder_id}:{hashlib.sha256(t.encode('utf-8')).hexdigest()}"
            cached = self._cache.get(key)
            if cached is not None:
                results[idx] = cached
            else:
                all_hit = False
                missing_indices.append(idx)
                missing_texts.append(t)

        if missing_texts:
            encoded = self.encoder.encode_texts(missing_texts)
            for pos, orig_idx in enumerate(missing_indices):
                vec = encoded[pos]
                t = missing_texts[pos]
                key = (
                    f"txt:{self.encoder.encoder_id}:{hashlib.sha256(t.encode('utf-8')).hexdigest()}"
                )
                self._cache.put(key, vec)
                results[orig_idx] = vec

        return [r for r in results if r is not None], all_hit

    def _encode_visual_cached(
        self, raw_data_url: str, *, is_sketch: bool
    ) -> tuple[np.ndarray, bool]:
        digest = hashlib.sha256(raw_data_url.encode("utf-8")).hexdigest()
        prefix = "sketch" if is_sketch else "img"
        key = f"{prefix}:{self.encoder.encoder_id}:{digest}"
        cached = self._cache.get(key)
        if cached is not None:
            return cached, True

        pil_img = decode_data_url_image(raw_data_url)
        if is_sketch:
            cleaned = preprocess_sketch_canvas(pil_img)
            vec = self.encoder.encode_image(cleaned)
        else:
            vec = self.encoder.encode_image(pil_img)

        self._cache.put(key, vec)
        return vec, False

    def search(self, req: SearchRequest) -> SearchResponse:
        t0 = time.perf_counter()
        top_k = min(req.top_k, self.settings.max_top_k)

        has_text = bool(req.text and req.text.strip())
        has_neg_text = bool(req.negative_text and req.negative_text.strip())
        has_sketch = bool(req.sketch_data_url and req.sketch_data_url.strip())
        has_ref_upload = bool(req.reference_image_data_url and req.reference_image_data_url.strip())
        has_ref_id = bool(req.reference_image_id and req.reference_image_id.strip())
        has_pos_fb = bool(req.positive_feedback_ids)

        is_browse_only = not (
            has_text or has_neg_text or has_sketch or has_ref_upload or has_ref_id or has_pos_fb
        )

        # --- Fast Path 1: Catalog Browse Mode ---
        if is_browse_only:
            if not self.vector_store.is_ready:
                return SearchResponse(
                    hits=[],
                    total_matches=0,
                    diagnostics=QueryDiagnostics(
                        resolved_mode="browse",
                        active_modalities=["browse"],
                        encoder_id=self.encoder.encoder_id,
                        profile=self.settings.profile,
                        device=self.encoder.device,
                        encode_ms=0.0,
                        search_ms=0.0,
                        total_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        total_candidates=0,
                        filtered_candidates=0,
                    ),
                )
            t_search0 = time.perf_counter()
            q_filter = build_qdrant_filter(req.filters)
            items, total_matches = self.vector_store.browse(
                q_filter=q_filter,
                metadata_filter=req.filters,
                top_k=top_k,
                offset=req.offset,
            )
            search_ms = (time.perf_counter() - t_search0) * 1000.0
            return SearchResponse(
                hits=[
                    SearchHit(rank=req.offset + i + 1, score=1.0, image=rec)
                    for i, rec in enumerate(items)
                ],
                total_matches=total_matches,
                diagnostics=QueryDiagnostics(
                    resolved_mode="browse",
                    active_modalities=["browse"],
                    encoder_id=self.vector_store.encoder_id,
                    profile=self.settings.profile,
                    device=self.encoder.device,
                    encode_ms=0.0,
                    search_ms=round(search_ms, 2),
                    total_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    total_candidates=self.vector_store.count,
                    filtered_candidates=total_matches,
                ),
            )

        self._validate_index_alignment()

        # --- Fast Path 2: Pure Relevance Feedback ---
        is_feedback_only = has_pos_fb and not (
            has_text or has_neg_text or has_sketch or has_ref_upload or has_ref_id
        )
        if is_feedback_only:
            t_search0 = time.perf_counter()
            q_filter = build_qdrant_filter(req.filters)
            ranked, total_matches = self.vector_store.recommend(
                positive_ids=req.positive_feedback_ids,
                negative_ids=req.negative_feedback_ids,
                q_filter=q_filter,
                metadata_filter=req.filters,
                top_k=top_k,
                offset=req.offset,
            )
            search_ms = (time.perf_counter() - t_search0) * 1000.0
            return SearchResponse(
                hits=[
                    SearchHit(rank=req.offset + idx + 1, score=round(score, 4), image=rec)
                    for idx, (rec, score) in enumerate(ranked)
                ],
                total_matches=total_matches,
                diagnostics=QueryDiagnostics(
                    resolved_mode="feedback",
                    active_modalities=[
                        f"qdrant_recommend(+{len(req.positive_feedback_ids)}/-{len(req.negative_feedback_ids)})"
                    ],
                    encoder_id=self.vector_store.encoder_id,
                    profile=self.settings.profile,
                    device=self.encoder.device,
                    encode_ms=0.0,
                    search_ms=round(search_ms, 2),
                    total_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    total_candidates=self.vector_store.count,
                    filtered_candidates=total_matches,
                ),
            )

        # --- Stage 0: Parse inline negations & optional cached VLM Smart Rewrite ---
        parsed = parse_multimodal_text_query(req.text, req.negative_text)
        rewritten_prompt: str | None = None
        rewriter_ms = 0.0
        effective_alpha = req.visual_weight

        if req.use_smart_rewriter and self.rewriter.is_available and parsed.positive_text:
            t_rw0 = time.perf_counter()
            ref_key = "none"
            if has_ref_id and req.reference_image_id:
                ref_key = f"id:{req.reference_image_id.strip()}"
            elif has_ref_upload and req.reference_image_data_url:
                ref_key = hashlib.sha256(req.reference_image_data_url.encode("utf-8")).hexdigest()[
                    :16
                ]

            rw_cache_key = f"rw:{parsed.positive_text}|{ref_key}"
            rw = self._rewrite_cache.get(rw_cache_key)
            if rw is None:
                ref_pil: Image.Image | None = None
                if has_ref_upload and req.reference_image_data_url:
                    ref_pil = decode_data_url_image(req.reference_image_data_url)
                elif has_ref_id and req.reference_image_id:
                    rec = self.vector_store.get_record(req.reference_image_id.strip())
                    if rec is not None:
                        local_img_path = self.settings.raw_images_dir / rec.filename
                        if local_img_path.exists():
                            with Image.open(local_img_path) as im:
                                ref_pil = im.convert("RGB")

                rw = self.rewriter.rewrite(
                    user_text=parsed.positive_text,
                    reference_image=ref_pil,
                    default_alpha=req.visual_weight,
                )
                self._rewrite_cache.put(rw_cache_key, rw)

            rewriter_ms = (time.perf_counter() - t_rw0) * 1000.0
            rewritten_prompt = rw.positive_prompt
            effective_alpha = rw.suggested_alpha
            merged_negs = list(dict.fromkeys([*parsed.negative_concepts, *rw.negative_concepts]))
        else:
            merged_negs = parsed.negative_concepts

        positive_text = rewritten_prompt if rewritten_prompt is not None else parsed.positive_text

        # --- Stage 1: Encode active signals (with LRU Cache) ---
        t_enc0 = time.perf_counter()
        cache_hits: list[bool] = []

        texts_to_encode: list[str] = []
        if positive_text:
            texts_to_encode.append(positive_text)
        texts_to_encode.extend(merged_negs)

        text_vec: np.ndarray | None = None
        neg_text_vecs: list[np.ndarray] = []
        if texts_to_encode:
            encoded_texts, txt_hit = self._encode_texts_cached(texts_to_encode)
            cache_hits.append(txt_hit)
            if positive_text:
                text_vec = encoded_texts[0]
                neg_text_vecs = encoded_texts[1:]
            else:
                neg_text_vecs = encoded_texts

        sketch_vec: np.ndarray | None = None
        if has_sketch and req.sketch_data_url:
            sketch_vec, sk_hit = self._encode_visual_cached(req.sketch_data_url, is_sketch=True)
            cache_hits.append(sk_hit)

        image_vec: np.ndarray | None = None
        is_catalog_anchor = False
        if has_ref_id and req.reference_image_id:
            ref_vec = self.vector_store.get_vector(req.reference_image_id.strip(), using="photo")
            if ref_vec is None:
                raise ResourceNotFoundError(
                    f"Reference image '{req.reference_image_id}' not found in active index."
                )
            image_vec = ref_vec
            is_catalog_anchor = True
            cache_hits.append(True)
        elif has_ref_upload and req.reference_image_data_url:
            image_vec, img_hit = self._encode_visual_cached(
                req.reference_image_data_url, is_sketch=False
            )
            cache_hits.append(img_hit)

        pos_fb_vecs = [
            v
            for img_id in req.positive_feedback_ids
            if (v := self.vector_store.get_vector(img_id, using="photo")) is not None
        ]
        neg_fb_vecs = [
            v
            for img_id in req.negative_feedback_ids
            if (v := self.vector_store.get_vector(img_id, using="photo")) is not None
        ]

        composed = self.composer.compose(
            text_vec=text_vec,
            sketch_vec=sketch_vec,
            image_vec=image_vec,
            is_catalog_anchor=is_catalog_anchor,
            negative_text_vecs=neg_text_vecs,
            positive_feedback_vecs=pos_fb_vecs,
            negative_feedback_vecs=neg_fb_vecs,
            image_centroid=self.vector_store.image_centroid,
            visual_weight=effective_alpha,
            negative_weight=req.negative_weight,
            fusion_method=req.fusion_method,
        )
        encode_ms = (time.perf_counter() - t_enc0) * 1000.0

        # --- Stage 2: Accelerated Hybrid / Dual-Edge / MMR Ranking ---
        t_search0 = time.perf_counter()

        exclude_ids: set[str] = set(req.negative_feedback_ids)
        if (
            composed.resolved_mode in ("similar", "composed")
            and has_ref_id
            and req.reference_image_id
        ):
            exclude_ids.add(req.reference_image_id.strip())

        q_filter = build_qdrant_filter(req.filters, exclude_ids=exclude_ids or None)

        edge_query_vec: np.ndarray | None = None
        if req.use_edge_branch and sketch_vec is not None and self.vector_store.has_edge_vectors:
            edge_query_vec = composed.vector if composed.resolved_mode == "composed" else sketch_vec

        sparse_query_vec = (
            build_sparse_bm25_vector(positive_text)
            if positive_text and req.hybrid_fusion != "dense"
            else None
        )

        ranked, total_matches = self.vector_store.search_hybrid(
            photo_query_vec=composed.vector,
            edge_query_vec=edge_query_vec,
            sparse_query_vec=sparse_query_vec,
            q_filter=q_filter,
            metadata_filter=req.filters,
            exclude_ids=exclude_ids or None,
            hybrid_fusion=req.hybrid_fusion,
            diversity=req.diversity,
            top_k=top_k,
            offset=req.offset,
        )
        search_ms = (time.perf_counter() - t_search0) * 1000.0
        total_ms = (time.perf_counter() - t0) * 1000.0

        active_modalities = list(composed.active_modalities)
        if edge_query_vec is not None:
            active_modalities.append("edge_sbir")
        if sparse_query_vec is not None and len(sparse_query_vec.indices) > 0:
            active_modalities.append(f"bm25_{req.hybrid_fusion}")
        if req.diversity > 0.0:
            active_modalities.append(f"mmr({req.diversity:.2f})")
        if rewritten_prompt is not None:
            active_modalities.append("vlm_rewrite")

        return SearchResponse(
            hits=[
                SearchHit(rank=req.offset + idx + 1, score=round(score, 4), image=rec)
                for idx, (rec, score) in enumerate(ranked)
            ],
            total_matches=total_matches,
            diagnostics=QueryDiagnostics(
                resolved_mode=composed.resolved_mode,
                active_modalities=active_modalities,
                encoder_id=self.vector_store.encoder_id,
                profile=self.settings.profile,
                device=self.encoder.device,
                cache_hit=bool(cache_hits) and all(cache_hits),
                rewritten_prompt=rewritten_prompt,
                extracted_negatives=merged_negs,
                rewriter_ms=round(rewriter_ms, 2),
                encode_ms=round(encode_ms, 2),
                search_ms=round(search_ms, 2),
                total_ms=round(total_ms, 2),
                total_candidates=self.vector_store.count,
                filtered_candidates=total_matches,
            ),
        )

    def find_similar(self, image_id: str, top_k: int = 24) -> SearchResponse:
        return self.search(SearchRequest(reference_image_id=image_id, top_k=top_k))
