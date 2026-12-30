from typing import Any

import httpx

from backend.features.geocoding.domain import Place
from backend.shared.clients.http import request_json
from backend.shared.utils.throttle import Throttle


class NominatimGeocoder:
    """Geocoder backed by OpenStreetMap Nominatim.

    Usage policy: https://operations.osmfoundation.org/policies/nominatim/
    (max 1 request/second, identifying User-Agent, caching, no autocomplete).
    """

    def __init__(
        self, client: httpx.AsyncClient, base_url: str, timeout_s: float, throttle: Throttle
    ) -> None:
        self._client = client
        self._url = f"{base_url.rstrip('/')}/search"
        self._timeout_s = timeout_s
        self._throttle = throttle

    async def search(self, query: str, limit: int) -> list[Place]:
        await self._throttle.wait()
        payload = await request_json(
            self._client,
            "GET",
            self._url,
            service="Location search",
            params={"q": query, "format": "jsonv2", "limit": limit},
            headers={"Accept-Language": "en"},
            timeout=self._timeout_s,
        )
        places = (_parse_place(item) for item in payload)
        return [place for place in places if place is not None]


def _parse_place(item: dict[str, Any]) -> Place | None:
    try:
        return Place(
            id=str(item["place_id"]),
            label=item["display_name"],
            lat=float(item["lat"]),
            lon=float(item["lon"]),
        )
    except (KeyError, TypeError, ValueError):
        return None
