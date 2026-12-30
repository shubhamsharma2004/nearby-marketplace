"""Mocked test setup: every external call goes to an in-memory handler, never the network."""

from collections.abc import Callable

import httpx
import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def make_client() -> Callable[[Handler], TestClient]:
    def _make(handler: Handler, **overrides: str) -> TestClient:
        settings = Settings(
            _env_file=None,
            nominatim_base_url="https://geo.test",
            overpass_urls="https://primary.test,https://mirror.test",
            **overrides,
        )
        app = create_app(settings, transport=httpx.MockTransport(handler))
        return TestClient(app, raise_server_exceptions=False)

    return _make
