from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from ...schemas.search import QueryMode
from ..encoders.base import l2_normalize


@dataclass(frozen=True)
class ComposedQueryVector:
    """Output of multimodal query fusion in shared unit embedding space."""

    vector: np.ndarray
    resolved_mode: QueryMode
    active_modalities: list[str]


class MultimodalQueryComposer:
    """Composes heterogeneous query signals (Text, Sketch, Photo, Negative Prompt, Rocchio Feedback).

    Mathematical formulation:
      1. Visual anchor:
         - If both sketch & reference photo exist, averages their L2-normalized vectors.
         - Otherwise uses whichever visual input is provided.
      2. Primary query vector q_base:
         - Visual + Text (CIR):  q_base = norm(α · v_vis + (1 - α) · v_txt)
         - Visual only:          q_base = v_vis
         - Text only:            q_base = v_txt
      3. Negative concept subtraction (mitigates CLIP negation blindness):
         - q = q_base - β · v_neg
      4. Rocchio interactive relevance feedback:
         - q = q + γ_pos · mean(V_pos) - γ_neg · mean(V_neg)
      5. Final projection back onto unit hypersphere: q_hat = q / ||q||_2.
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
        negative_text_vec: np.ndarray | None = None,
        positive_feedback_vecs: list[np.ndarray] | None = None,
        negative_feedback_vecs: list[np.ndarray] | None = None,
        visual_weight: float = 0.55,
        negative_weight: float = 0.35,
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
            vis_vec = l2_normalize(np.mean(np.stack(vis_parts, axis=0), axis=0))

        txt_vec = l2_normalize(text_vec) if text_vec is not None else None
        if txt_vec is not None:
            modalities.append("text")

        # 2. Fuse primary query
        alpha = float(np.clip(visual_weight, 0.0, 1.0))
        if vis_vec is not None and txt_vec is not None:
            q = l2_normalize(alpha * vis_vec + (1.0 - alpha) * txt_vec)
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
            mode = "similar"
        else:
            raise ValueError(
                "At least one positive query signal (text, sketch, image, or feedback) is required."
            )

        # 3. Subtract negative concept embedding
        if negative_text_vec is not None and negative_weight > 0.0:
            beta = float(np.clip(negative_weight, 0.0, 1.0))
            q = q - beta * l2_normalize(negative_text_vec)
            modalities.append("negative_text")

        # 4. Rocchio relevance feedback refinement
        if positive_feedback_vecs:
            pos_centroid = l2_normalize(np.mean(np.stack(positive_feedback_vecs, axis=0), axis=0))
            q = q + self.rocchio_pos_weight * pos_centroid
            modalities.append(f"feedback_pos({len(positive_feedback_vecs)})")

        if negative_feedback_vecs:
            neg_centroid = l2_normalize(np.mean(np.stack(negative_feedback_vecs, axis=0), axis=0))
            q = q - self.rocchio_neg_weight * neg_centroid
            modalities.append(f"feedback_neg({len(negative_feedback_vecs)})")

        return ComposedQueryVector(
            vector=l2_normalize(q),
            resolved_mode=mode,
            active_modalities=modalities,
        )
