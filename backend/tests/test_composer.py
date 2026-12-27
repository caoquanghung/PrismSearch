from __future__ import annotations

import numpy as np
import pytest
from app.core.encoders.preprocess import preprocess_sketch_canvas
from app.core.fusion import MultimodalQueryComposer
from PIL import Image, ImageDraw


def test_composed_query_returns_unit_vector_and_interpolates() -> None:
    composer = MultimodalQueryComposer()
    v_vis = np.array([1.0, 0.0, 0.0, 0.0], dtype=np.float32)
    v_txt = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    res = composer.compose(image_vec=v_vis, text_vec=v_txt, visual_weight=0.75)

    assert res.resolved_mode == "composed"
    assert "reference_image" in res.active_modalities
    assert "text" in res.active_modalities
    assert np.isclose(np.linalg.norm(res.vector), 1.0, atol=1e-5)
    # Visual weight 0.75 > text weight 0.25 -> dim 0 must dominate dim 1
    assert res.vector[0] > res.vector[1] > 0.0


def test_negative_concept_subtraction_reduces_alignment_with_negated_axis() -> None:
    composer = MultimodalQueryComposer()
    v_txt = np.array([0.7, 0.7, 0.0, 0.0], dtype=np.float32)
    v_neg = np.array([0.0, 1.0, 0.0, 0.0], dtype=np.float32)

    base = composer.compose(text_vec=v_txt)
    filtered = composer.compose(text_vec=v_txt, negative_text_vec=v_neg, negative_weight=0.5)

    assert "negative_text" in filtered.active_modalities
    assert float(filtered.vector @ v_neg) < float(base.vector @ v_neg)


def test_empty_query_raises_value_error() -> None:
    composer = MultimodalQueryComposer()
    with pytest.raises(ValueError):
        composer.compose()


def test_sketch_preprocessor_crops_tiny_corner_doodle_into_square() -> None:
    canvas = Image.new("RGB", (500, 300), (255, 255, 255))
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((10, 15, 50, 55), outline=(0, 0, 0), width=3)

    processed = preprocess_sketch_canvas(canvas)
    w, h = processed.size
    assert w == h
    assert w < 200  # Tightly framed around the 40x40 corner stroke + symmetric padding
