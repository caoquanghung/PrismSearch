from __future__ import annotations

from app.core.service import RetrievalService
from app.main import create_app
from fastapi.testclient import TestClient

from .conftest import make_png_data_url


def test_health_and_catalog_stats(seeded_service: RetrievalService) -> None:
    client = TestClient(create_app(seeded_service.settings, seeded_service))

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["index_ready"] is True
    assert health.json()["indexed_images"] == 4

    stats = client.get("/api/catalog/stats")
    assert stats.status_code == 200
    body = stats.json()
    assert body["total_images"] == 4
    assert body["categories"]["nature"] == 2


def test_text_sketch_composed_and_similar_search_endpoints(
    seeded_service: RetrievalService,
) -> None:
    client = TestClient(create_app(seeded_service.settings, seeded_service))

    # 1. Text search ("sunset orange" aligns with img-sunset in mock color-semantic channel)
    r_text = client.post("/api/search", json={"text": "sunset orange"})
    assert r_text.status_code == 200
    data_text = r_text.json()
    assert data_text["diagnostics"]["resolved_mode"] == "text"
    assert data_text["hits"][0]["image"]["id"] == "img-sunset"

    # 2. Sketch search
    sketch_url = make_png_data_url(color=(255, 255, 255), draw_stroke=True)
    r_sketch = client.post("/api/search", json={"sketch_data_url": sketch_url})
    assert r_sketch.status_code == 200
    assert r_sketch.json()["diagnostics"]["resolved_mode"] == "sketch"
    assert len(r_sketch.json()["hits"]) == 4

    # 3. Composed search (Catalog reference image + modification text + negative text)
    r_cir = client.post(
        "/api/search",
        json={
            "reference_image_id": "img-ocean",
            "text": "sunset orange",
            "negative_text": "blue",
            "visual_weight": 0.4,
            "negative_weight": 0.3,
        },
    )
    assert r_cir.status_code == 200
    diag = r_cir.json()["diagnostics"]
    assert diag["resolved_mode"] == "composed"
    assert "catalog_image" in diag["active_modalities"]
    assert "text" in diag["active_modalities"]
    assert "negative_text" in diag["active_modalities"]

    # 4. Find similar excludes self
    r_sim = client.get("/api/search/similar/img-forest")
    assert r_sim.status_code == 200
    returned_ids = [h["image"]["id"] for h in r_sim.json()["hits"]]
    assert "img-forest" not in returned_ids
    assert len(returned_ids) == 3
