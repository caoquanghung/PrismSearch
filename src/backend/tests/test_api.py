from __future__ import annotations

from app.core.service import RetrievalService
from app.main import create_app
from fastapi.testclient import TestClient

from .conftest import make_png_data_url


def test_health_and_catalog_stats(seeded_service: RetrievalService) -> None:
    client = TestClient(create_app(seeded_service.settings, seeded_service))

    health = client.get("/api/health")
    assert health.status_code == 200
    h_json = health.json()
    assert h_json["index_ready"] is True
    assert h_json["has_edge_vectors"] is True
    assert h_json["indexed_images"] == 4
    assert h_json["profile"] == "local"

    stats = client.get("/api/catalog/stats")
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_images"] == 4
    assert body["categories"]["nature"] == 2


def test_multimodal_hybrid_sketch_cir_cache_and_feedback(
    seeded_service: RetrievalService,
) -> None:
    client = TestClient(create_app(seeded_service.settings, seeded_service))

    # 1. Text search with inline negation & cache hit check on repeat
    r_text = client.post("/api/search", json={"text": "sunset orange without snow"})
    assert r_text.status_code == 200
    data_text = r_text.json()
    assert data_text["diagnostics"]["resolved_mode"] == "text"
    assert data_text["diagnostics"]["extracted_negatives"] == ["snow"]
    assert data_text["diagnostics"]["cache_hit"] is False
    assert data_text["hits"][0]["image"]["id"] == "img-sunset"

    r_text_cached = client.post("/api/search", json={"text": "sunset orange without snow"})
    assert r_text_cached.status_code == 200
    assert r_text_cached.json()["diagnostics"]["cache_hit"] is True

    # 2. Dual Photo+Edge Sketch search
    sketch_url = make_png_data_url(color=(255, 255, 255), draw_stroke=True)
    r_sketch = client.post("/api/search", json={"sketch_data_url": sketch_url, "diversity": 0.4})
    assert r_sketch.status_code == 200
    s_diag = r_sketch.json()["diagnostics"]
    assert s_diag["resolved_mode"] == "sketch"
    assert "edge_sbir" in s_diag["active_modalities"]
    assert "mmr(0.40)" in s_diag["active_modalities"]

    # 3. Composed SLERP + Orthogonal Negation search
    r_cir = client.post(
        "/api/search",
        json={
            "reference_image_id": "img-ocean",
            "text": "sunset orange",
            "negative_text": "blue",
            "visual_weight": 0.4,
            "fusion_method": "slerp",
            "hybrid_fusion": "dbsf",
        },
    )
    assert r_cir.status_code == 200
    diag = r_cir.json()["diagnostics"]
    assert diag["resolved_mode"] == "composed"
    assert "slerp" in diag["active_modalities"]
    assert "orthogonal_neg(1)" in diag["active_modalities"]
    assert "bm25_dbsf" in diag["active_modalities"]

    # 4. Feedback-only query routes through Qdrant RecommendQuery
    r_fb = client.post(
        "/api/search",
        json={"positive_feedback_ids": ["img-sunset"], "negative_feedback_ids": ["img-neon"]},
    )
    assert r_fb.status_code == 200
    assert r_fb.json()["diagnostics"]["resolved_mode"] == "feedback"
    fb_ids = [h["image"]["id"] for h in r_fb.json()["hits"]]
    assert "img-sunset" not in fb_ids and "img-neon" not in fb_ids

    # 5. Find similar excludes self
    r_sim = client.get("/api/search/similar/img-forest")
    assert r_sim.status_code == 200
    returned_ids = [h["image"]["id"] for h in r_sim.json()["hits"]]
    assert "img-forest" not in returned_ids
    assert len(returned_ids) == 3
