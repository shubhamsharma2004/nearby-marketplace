"""Composition root: builds the app and wires infrastructure into services."""

import logging

import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.core.config import Settings
from backend.core.exceptions import register_exception_handlers
from backend.features.geocoding.client import NominatimGeocoder
from backend.features.geocoding.router import router as geocoding_router
from backend.features.geocoding.service import GeocodingService
from backend.features.nearby_search.repository import OverpassBusinessRepository
from backend.features.nearby_search.router import router as nearby_router
from backend.features.nearby_search.service import NearbySearchService
from backend.shared.utils.cache import TTLCache
from backend.shared.utils.throttle import Throttle

API_PREFIX = "/api/v1"


def create_app(settings: Settings, transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    logging.basicConfig(level=settings.log_level)
    # httpx logs full URLs at INFO, which would include users' search terms.
    logging.getLogger("httpx").setLevel(logging.WARNING)

    app = FastAPI(
        title="Nearby Marketplace API",
        version="1.0.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )
    register_exception_handlers(app)
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET"]
        )

    client = httpx.AsyncClient(
        transport=transport, headers={"User-Agent": settings.user_agent}, follow_redirects=False
    )
    app.state.geocoding_service = GeocodingService(
        NominatimGeocoder(
            client, settings.nominatim_base_url, settings.geocode_timeout_s, Throttle(1.0)
        ),
        TTLCache(ttl_s=86_400),
    )
    app.state.nearby_service = NearbySearchService(
        OverpassBusinessRepository(
            client, settings.overpass_endpoints, settings.overpass_timeout_s
        ),
        TTLCache(ttl_s=900, max_entries=64),
    )

    app.include_router(geocoding_router, prefix=API_PREFIX)
    app.include_router(nearby_router, prefix=API_PREFIX)

    @app.get(f"{API_PREFIX}/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app(Settings())
