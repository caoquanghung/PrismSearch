from __future__ import annotations

import numpy as np
import pytest
from app.config import Settings
from app.core.encoders.preprocess import extract_edge_contour_image, preprocess_sketch_canvas
from app.core.fusion import MultimodalQueryComposer
from app.core.fusion.composer import orthogonal_vector_rejection, slerp_vectors
from app.core.query_parser import build_sparse_bm25_vector, parse_multimodal_text_query
from PIL import Image, ImageDraw


def test_slerp_geodesic_unit_interpolation() -> None:
    v_vis = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    v_txt = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    mid = slerp_vectors(v_vis, v_txt, 0.5)
    assert np.isclose(np.linalg.norm(mid), 1.0, atol=1e-5)
    assert np.isclose(mid[0], mid[1], atol=1e-5)

    vis_heavy = slerp_vectors(v_vis, v_txt, 0.75)
    assert vis_heavy[0] > vis_heavy[1] > 0.0


def test_orthogonal_rejection_removes_forbidden_projection() -> None:
    q = np.array([0.8, 0.6, 0.0, 0.0], dtype=np.float32)
    v_neg = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    # Pure projection removal (repulsion=0) must make q_perp orthogonal to v_neg
    q_perp = orthogonal_vector_rejection(q, v_neg, rejection_strength=1.0, repulsion_weight=0.0)
    assert np.isclose(float(np.dot(q_perp, v_neg)), 0.0, atol=1e-5)
    assert q_perp[0] > 0.99


def test_composed_query_slerp_and_negation() -> None:
    composer = MultimodalQueryComposer()
    v_vis = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    v_txt = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)
    v_neg = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    res = composer.compose(
        image_vec=v_vis,
        text_vec=v_txt,
        negative_text_vecs=[v_neg],
        visual_weight=0.7,
        negative_weight=0.1,
        fusion_method="slerp",
    )
    assert res.resolved_mode == "composed"
    assert "slerp" in res.active_modalities
    assert "orthogonal_neg(1)" in res.active_modalities
    assert np.isclose(np.linalg.norm(res.vector), 1.0, atol=1e-5)
    assert float(res.vector @ v_neg) < 0.0


def test_empty_query_raises_value_error() -> None:
    composer = MultimodalQueryComposer()
    with pytest.raises(ValueError):
        composer.compose()


def test_query_parser_extracts_without_no_and_dash_negations() -> None:
    parsed = parse_multimodal_text_query(
        "misty mountain lake without snow -people, no cars",
        explicit_negative_text="fog, rain",
    )
    assert parsed.positive_text == "misty mountain lake"
    assert parsed.negative_concepts == ["people", "snow", "cars", "fog", "rain"]

    sv = build_sparse_bm25_vector("misty mountain lake")
    assert len(sv.indices) == 3


def test_sketch_preprocess_and_edge_contour_extraction() -> None:
    canvas = Image.new("RGB", (500, 300), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((10, 15, 50, 55), outline=(0, 0, 0), width=2)

    processed = preprocess_sketch_canvas(canvas)
    assert processed.size[0] == processed.size[1]
    assert processed.size[0] < 200

    photo = Image.new("RGB", (320, 240), (220, 220, 220))
    p_draw = ImageDraw.Draw(photo)
    p_draw.rectangle((60, 40, 260, 200), fill=(30, 80, 180))
    edge_img = extract_edge_contour_image(photo, target_size=256)
    arr = np.asarray(edge_img)
    assert arr.max() == 255 and arr.min() < 50


def test_dual_profile_settings_defaults() -> None:
    local_cfg = Settings(profile="local")
    assert local_cfg.model_name == "ViT-B-16-SigLIP"
    assert local_cfg.enable_vlm_rewriter is False

    kaggle_cfg = Settings(profile="kaggle")
    assert kaggle_cfg.model_name == "ViT-SO400M-14-SigLIP-384"
    assert kaggle_cfg.use_fp16 is True
    assert kaggle_cfg.enable_vlm_rewriter is True
    assert kaggle_cfg.vlm_device == "cuda:1"
