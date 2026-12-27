from __future__ import annotations

import time

import numpy as np

from ..config import Settings
from ..schemas.media import CatalogStats, ImageRecord
from ..schemas.search import QueryDiagnostics, SearchHit, SearchRequest, SearchResponse
from .encoders import MultimodalEncoder, create_encoder
from .encoders.preprocess import decode_data_url_image
from .fusion import MultimodalQueryComposer
from .index import PersistentVectorStore, build_filter_mask


class IndexNotReadyError(RuntimeError):
    """Raised when search is requested before any vector index is built."""


class IndexEncoderMismatchError(RuntimeError):
    """Raised when active encoder_id differs from the persisted index encoder_id."""


class ResourceNotFoundError(KeyError):
    """Raised when a referenced catalog image_id does not exist."""


class RetrievalService:
    """Application service coordinating multimodal encoding, fusion, filtering, and ranking."""

    def __init__(
        self,
        settings: Settings,
        encoder: MultimodalEncoder | None = None,
        vector_store: PersistentVectorStore | None = None,
    ) -> None:
        self.settings = settings
        self.vector_store = vector_store or PersistentVectorStore(settings.index_dir)
        self.vector_store.load()
        self.encoder = encoder or create_encoder(settings)
        self.composer = MultimodalQueryComposer()

    def reload_index(self) -> bool:
        loaded = self.vector_store.load()
        return loaded

    def get_catalog_stats(self) -> CatalogStats:
        return self.vector_store.stats(
            fallback_encoder_id=self.encoder.encoder_id,
            fallback_dim=self.encoder.embedding_dim,
        )

    def get_image(self, image_id: str) -> ImageRecord:
        record = self.vector_store.get_record(image_id)
        if record is None:
            raise ResourceNotFoundError(f"Image '{image_id}' not found in active index.")
        return record

    def _validate_index_alignment(self) -> None:
        if not self.vector_store.is_ready:
            raise IndexNotReadyError(
                "Vector index is empty or not built yet. Run `make seed && make index` first."
            )
        if self.vector_store.encoder_id != self.encoder.encoder_id:
            raise IndexEncoderMismatchError(
                f"Active encoder ({self.encoder.encoder_id}) does not match persisted index "
                f"({self.vector_store.encoder_id}). Re-run `make index`."
            )

    def search(self, req: SearchRequest) -> SearchResponse:
        t0 = time.perf_counter()
        top_k = min(req.top_k, self.settings.max_top_k)

        has_text = bool(req.text and req.text.strip())
        has_neg_text = bool(req.negative_text and req.negative_text.strip())
        has_sketch = bool(req.sketch_data_url and req.sketch_data_url.strip())
        has_ref_upload = bool(req.reference_image_data_url and req.reference_image_data_url.strip())
        has_ref_id = bool(req.reference_image_id and req.reference_image_id.strip())
        has_pos_fb = bool(req.positive_feedback_ids)

        is_browse_only = not (has_text or has_sketch or has_ref_upload or has_ref_id or has_pos_fb)

        if is_browse_only:
            if not self.vector_store.is_ready:
                return SearchResponse(
                    hits=[],
                    total_matches=0,
                    diagnostics=QueryDiagnostics(
                        resolved_mode="browse",
                        active_modalities=["browse"],
                        encoder_id=self.encoder.encoder_id,
                        device=self.encoder.device,
                        encode_ms=0.0,
                        search_ms=0.0,
                        total_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                        total_candidates=0,
                        filtered_candidates=0,
                    ),
                )
            t_search0 = time.perf_counter()
            mask = build_filter_mask(self.vector_store.records, req.filters)
            items, total_matches = self.vector_store.browse(
                candidate_mask=mask,
                top_k=top_k,
                offset=req.offset,
            )
            search_ms = (time.perf_counter() - t_search0) * 1000.0
            hits = [
                SearchHit(rank=req.offset + i + 1, score=1.0, image=rec)
                for i, rec in enumerate(items)
            ]
            return SearchResponse(
                hits=hits,
                total_matches=total_matches,
                diagnostics=QueryDiagnostics(
                    resolved_mode="browse",
                    active_modalities=["browse"],
                    encoder_id=self.vector_store.encoder_id,
                    device=self.encoder.device,
                    encode_ms=0.0,
                    search_ms=round(search_ms, 2),
                    total_ms=round((time.perf_counter() - t0) * 1000.0, 2),
                    total_candidates=self.vector_store.count,
                    filtered_candidates=total_matches,
                ),
            )

        self._validate_index_alignment()

        # --- Stage 1: Encode active query signals ---
        t_enc0 = time.perf_counter()

        text_vec: np.ndarray | None = None
        neg_text_vec: np.ndarray | None = None
        if has_text and has_neg_text:
            assert req.text is not None and req.negative_text is not None
            encoded_pair = self.encoder.encode_texts([req.text.strip(), req.negative_text.strip()])
            text_vec, neg_text_vec = encoded_pair[0], encoded_pair[1]
        elif has_text:
            assert req.text is not None
            text_vec = self.encoder.encode_text(req.text.strip())
        elif has_neg_text:
            assert req.negative_text is not None
            neg_text_vec = self.encoder.encode_text(req.negative_text.strip())

        sketch_vec: np.ndarray | None = None
        if has_sketch:
            assert req.sketch_data_url is not None
            sketch_img = decode_data_url_image(req.sketch_data_url)
            sketch_vec = self.encoder.encode_sketch(sketch_img)

        image_vec: np.ndarray | None = None
        is_catalog_anchor = False
        if has_ref_id:
            assert req.reference_image_id is not None
            ref_vec = self.vector_store.get_vector(req.reference_image_id.strip())
            if ref_vec is None:
                raise ResourceNotFoundError(
                    f"Reference image '{req.reference_image_id}' not found in active index."
                )
            image_vec = ref_vec
            is_catalog_anchor = True
        elif has_ref_upload:
            assert req.reference_image_data_url is not None
            ref_img = decode_data_url_image(req.reference_image_data_url)
            image_vec = self.encoder.encode_image(ref_img)

        pos_vecs = [
            v
            for img_id in req.positive_feedback_ids
            if (v := self.vector_store.get_vector(img_id)) is not None
        ]
        neg_vecs = [
            v
            for img_id in req.negative_feedback_ids
            if (v := self.vector_store.get_vector(img_id)) is not None
        ]

        composed = self.composer.compose(
            text_vec=text_vec,
            sketch_vec=sketch_vec,
            image_vec=image_vec,
            is_catalog_anchor=is_catalog_anchor,
            negative_text_vec=neg_text_vec,
            positive_feedback_vecs=pos_vecs,
            negative_feedback_vecs=neg_vecs,
            visual_weight=req.visual_weight,
            negative_weight=req.negative_weight,
        )
        encode_ms = (time.perf_counter() - t_enc0) * 1000.0

        # --- Stage 2: Filter & Rank ---
        t_search0 = time.perf_counter()
        mask = build_filter_mask(self.vector_store.records, req.filters)

        # In pure "similar" mode, exclude the anchor image itself; in CIR ("composed"), keep all candidates
        exclude_ids: set[str] = set(req.negative_feedback_ids)
        if composed.resolved_mode == "similar" and has_ref_id and req.reference_image_id:
            exclude_ids.add(req.reference_image_id.strip())

        ranked, total_matches = self.vector_store.search(
            composed.vector,
            candidate_mask=mask,
            exclude_ids=exclude_ids,
            top_k=top_k,
            offset=req.offset,
        )
        search_ms = (time.perf_counter() - t_search0) * 1000.0
        total_ms = (time.perf_counter() - t0) * 1000.0

        hits = [
            SearchHit(rank=req.offset + idx + 1, score=round(score, 4), image=rec)
            for idx, (rec, score) in enumerate(ranked)
        ]

        return SearchResponse(
            hits=hits,
            total_matches=total_matches,
            diagnostics=QueryDiagnostics(
                resolved_mode=composed.resolved_mode,
                active_modalities=composed.active_modalities,
                encoder_id=self.encoder.encoder_id,
                device=self.encoder.device,
                encode_ms=round(encode_ms, 2),
                search_ms=round(search_ms, 2),
                total_ms=round(total_ms, 2),
                total_candidates=self.vector_store.count,
                filtered_candidates=total_matches,
            ),
        )

    def find_similar(self, image_id: str, top_k: int = 24) -> SearchResponse:
        return self.search(SearchRequest(reference_image_id=image_id, top_k=top_k))
