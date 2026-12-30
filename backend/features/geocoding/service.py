from backend.features.geocoding.domain import Geocoder, Place
from backend.shared.utils.cache import TTLCache


class GeocodingService:
    def __init__(self, geocoder: Geocoder, cache: TTLCache[list[Place]]) -> None:
        self._geocoder = geocoder
        self._cache = cache

    async def geocode(self, query: str, limit: int) -> list[Place]:
        normalized = " ".join(query.split())
        return await self._cache.get_or_load(
            (normalized.casefold(), limit), lambda: self._geocoder.search(normalized, limit)
        )
