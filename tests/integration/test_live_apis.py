"""Real calls to OpenStreetMap services. Not part of the default test run.

Run: pytest tests/integration
"""

import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

pytestmark = pytest.mark.integration


def test_find_a_place_then_its_businesses():
    with TestClient(create_app(Settings())) as client:
        geocoded = client.get("/api/v1/location/geocode", params={"q": "Connaught Place, Delhi"})
        assert geocoded.status_code == 200, geocoded.text
        place = geocoded.json()["results"][0]
        assert place["lat"] == pytest.approx(28.63, abs=0.05)

        nearby = client.get(
            "/api/v1/nearby/search",
            params={"lat": place["lat"], "lon": place["lon"], "radius": 800, "category": "cafe"},
        )
        assert nearby.status_code == 200, nearby.text
        results = nearby.json()["results"]
        assert results
        assert all(r["category"] == "cafe" and r["distance_m"] <= 900 for r in results)
