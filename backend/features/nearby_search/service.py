from dataclasses import dataclass

from backend.features.nearby_search.domain import (
    Business,
    BusinessBatch,
    BusinessRepository,
    Category,
    Coordinates,
)
from backend.shared.utils.cache import TTLCache

# 4 decimals is about 11 m: enough for a nearby search, better for caching and privacy.
COORDINATE_PRECISION = 4


@dataclass(frozen=True, slots=True)
class NearbyBusiness:
    business: Business
    distance_m: int


@dataclass(frozen=True, slots=True)
class NearbyResult:
    items: list[NearbyBusiness]
    total: int
    truncated: bool


class NearbySearchService:
    def __init__(self, repository: BusinessRepository, cache: TTLCache[BusinessBatch]) -> None:
        self._repository = repository
        self._cache = cache

    async def search(
        self, lat: float, lon: float, radius_m: int, category: Category | None, limit: int
    ) -> NearbyResult:
        """Find businesses around a point, nearest first."""
        center = Coordinates(round(lat, COORDINATE_PRECISION), round(lon, COORDINATE_PRECISION))
        batch = await self._cache.get_or_load(
            (center, radius_m, category),
            lambda: self._repository.find_near(center, radius_m, category),
        )
        ranked = sorted(
            (NearbyBusiness(b, round(center.distance_to(b.location))) for b in batch.businesses),
            key=lambda item: (item.distance_m, item.business.name),
        )
        return NearbyResult(
            items=ranked[:limit],
            total=len(ranked),
            truncated=batch.truncated or len(ranked) > limit,
        )
