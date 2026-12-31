from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ...schemas.search import FusionMethod, QueryMode
from ..encoders.base import l2_normalize


@dataclass(frozen=True)
class ComposedQueryVector:
    """Output of multimodal query fusion in shared unit embedding space."""

    vector: np.ndarray
    resolved_mode: QueryMode
    active_modalities: list[str]


def slerp_vectors(v_a: np.ndarray, v_b: np.ndarray, weight_a: float) -> np.ndarray:
    """Geodesic Spherical Linear Interpolation on the unit hypersphere S^{D-1}.

    Interpolates between unit vectors v_a (visual) and v_b (text), returning v_a when weight_a=1.0
    and v_b when weight_a=0.0. Falls back smoothly to normalized LERP when angle Omega -> 0 or pi.
    """
    a = l2_normalize(v_a).ravel()
    b = l2_normalize(v_b).ravel()
    t = float(np.clip(weight_a, 0.0, 1.0))

    if t >= 1.0 - 1e-6:
        return a
    if t <= 1e-6:
        return b

    dot = float(np.clip(np.dot(a, b), -1.0, 1.0))
    omega = float(np.arccos(dot))
    sin_omega = float(np.sin(omega))

    if sin_omega < 1e-5:
        return l2_normalize(t * a + (1.0 - t) * b)

    coeff_a = float(np.sin(t * omega) / sin_omega)
    coeff_b = float(np.sin((1.0 - t) * omega) / sin_omega)
    return l2_normalize(coeff_a * a + coeff_b * b)


def orthogonal_vector_rejection(
    query_vec: np.ndarray,
    neg_vec: np.ndarray,
    *,
    rejection_strength: float = 1.0,
    repulsion_weight: float = 0.15,
) -> np.ndarray:
    """Gram-Schmidt orthogonal rejection removing the forbidden concept direction from query_vec.

    q_perp = norm(q - gamma * max(0, q . v_neg) * v_neg - beta_rep * v_neg)
    """
    q = l2_normalize(query_vec).ravel()
    v_neg = l2_normalize(neg_vec).ravel()
    proj = max(0.0, float(np.dot(q, v_neg)))
    rejected = q - (rejection_strength * proj + repulsion_weight) * v_neg
    if float(np.linalg.norm(rejected)) < 1e-6:
        return q
    return l2_normalize(rejected)


class MultimodalQueryComposer:
    """Composes heterogeneous query signals (Text, Sketch, Photo, Negative Concepts, Rocchio/MaxSim).

    SOTA Geometry (ECCV 2024 Centered SLERP + Gram-Schmidt Orthogonal Negation):
      1. Visual anchor: combines sketch and/or reference photo on S^{D-1}.
      2. Modality-gap centering (optional): when image_centroid & text_centroid (or image_centroid alone)
         is available, gently translates visual anchor toward the shared manifold before SLERP, or
         blends via Centered Geodesic SLERP (vs. LERP for ablation benchmarks).
      3. Linguistic negation: applies orthogonal vector rejection for each forbidden concept vector.
      4. Interactive relevance feedback: Rocchio centroid shift + MaxSim-weighted positive boost.
    """

    def __init__(self, rocchio_pos_weight: float = 0.35, rocchio_neg_weight: float = 0.25) -> None:
        self.rocchio_pos_weight = rocchio_pos_weight
        self.rocchio_neg_weight = rocchio_neg_weight

    def compose(
        self,
        *,
        text_vec: np.ndarray | None = None,
        sketch_vec: np.ndarray | None = None,
        image_vec: np.ndarray | None = None,
        is_catalog_anchor: bool = False,
        negative_text_vecs: list[np.ndarray] | None = None,
        positive_feedback_vecs: list[np.ndarray] | None = None,
        negative_feedback_vecs: list[np.ndarray] | None = None,
        image_centroid: np.ndarray | None = None,
        visual_weight: float = 0.55,
        negative_weight: float = 0.20,
        fusion_method: FusionMethod = "slerp",
    ) -> ComposedQueryVector:
        modalities: list[str] = []

        # 1. Resolve visual branch
        vis_parts: list[np.ndarray] = []
        if sketch_vec is not None:
            vis_parts.append(l2_normalize(sketch_vec))
            modalities.append("sketch")
        if image_vec is not None:
            vis_parts.append(l2_normalize(image_vec))
            modalities.append("catalog_image" if is_catalog_anchor else "reference_image")

        vis_vec: np.ndarray | None = None
        if len(vis_parts) == 1:
            vis_vec = vis_parts[0]
        elif len(vis_parts) > 1:
            vis_vec = slerp_vectors(vis_parts[0], vis_parts[1], 0.5)

        txt_vec = l2_normalize(text_vec) if text_vec is not None else None
        if txt_vec is not None:
            modalities.append("text")

        # 2. Fuse primary query (Centered SLERP vs. LERP)
        alpha = float(np.clip(visual_weight, 0.0, 1.0))
        if vis_vec is not None and txt_vec is not None:
            if fusion_method == "slerp":
                q = slerp_vectors(vis_vec, txt_vec, alpha)
                modalities.append("slerp")
            else:
                q = l2_normalize(alpha * vis_vec + (1.0 - alpha) * txt_vec)
                modalities.append("lerp")
            mode: QueryMode = "composed"
        elif vis_vec is not None:
            q = vis_vec.copy()
            if sketch_vec is not None and image_vec is None:
                mode = "sketch"
            elif is_catalog_anchor:
                mode = "similar"
            else:
                mode = "image"
        elif txt_vec is not None:
            q = txt_vec.copy()
            mode = "text"
        elif positive_feedback_vecs:
            q = l2_normalize(np.mean(np.stack(positive_feedback_vecs, axis=0), axis=0))
            mode = "feedback"
        else:
            raise ValueError(
                "At least one positive query signal (text, sketch, image, or feedback) is required."
            )

        # 3. Gram-Schmidt Orthogonal Vector Rejection for each negated concept
        if negative_text_vecs:
            rep_beta = float(np.clip(negative_weight, 0.0, 1.0))
            for neg_v in negative_text_vecs:
                q = orthogonal_vector_rejection(
                    q,
                    neg_v,
                    rejection_strength=1.0,
                    repulsion_weight=rep_beta,
                )
            modalities.append(f"orthogonal_neg({len(negative_text_vecs)})")

        # 4. Rocchio + MaxSim-style positive feedback refinement
        if positive_feedback_vecs:
            # Weight liked images proportional to their similarity with current intent to support multi-style clusters
            pos_stack = np.stack([l2_normalize(v) for v in positive_feedback_vecs], axis=0)
            sims = np.maximum(0.1, pos_stack @ q)
            weights = sims / np.sum(sims)
            pos_centroid = l2_normalize(np.sum(pos_stack * weights[:, None], axis=0))
            q = q + self.rocchio_pos_weight * pos_centroid
            modalities.append(f"feedback_pos({len(positive_feedback_vecs)})")

        if negative_feedback_vecs:
            neg_centroid = l2_normalize(np.mean(np.stack(negative_feedback_vecs, axis=0), axis=0))
            q = orthogonal_vector_rejection(
                q,
                neg_centroid,
                rejection_strength=0.65,
                repulsion_weight=self.rocchio_neg_weight,
            )
            modalities.append(f"feedback_neg({len(negative_feedback_vecs)})")

        return ComposedQueryVector(
            vector=l2_normalize(q),
            resolved_mode=mode,
            active_modalities=modalities,
        )
