from dataclasses import dataclass

from backend.features.nearby_search.domain import (
    Business,
    BusinessBatch,
    BusinessRepository,
    Category,
    Coordinates,
)
from backend.features.nearby_search.keywords import Interpretation, interpret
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
    interpretation: Interpretation | None = None
    # True when no result matched the extra words, so all of that kind are shown.
    relaxed: bool = False


class NearbySearchService:
    def __init__(self, repository: BusinessRepository, cache: TTLCache[BusinessBatch]) -> None:
        self._repository = repository
        self._cache = cache

    async def search(
        self,
        lat: float,
        lon: float,
        radius_m: int,
        category: Category | None,
        limit: int,
        request: str | None = None,
    ) -> NearbyResult:
        """Find businesses around a point, nearest first.

        `request` is a keyword or plain-language wish and takes the place of `category`.
        """
        center = Coordinates(round(lat, COORDINATE_PRECISION), round(lon, COORDINATE_PRECISION))
        wanted = interpret(request) if request else None
        relaxed = False
        if wanted and not wanted.is_empty:
            words = () if wanted.term else wanted.text
            batch = await self._cache.get_or_load(
                (center, radius_m, wanted.term, words),
                lambda: self._repository.find_matching(center, radius_m, wanted),
            )
            if wanted.term and wanted.text:
                refined = [b for b in batch.businesses if _mentions(b, wanted.text)]
                relaxed = not refined
                batch = batch if relaxed else BusinessBatch(refined, batch.truncated)
        else:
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
            interpretation=wanted,
            relaxed=relaxed,
        )


def _mentions(business: Business, words: tuple[str, ...]) -> bool:
    haystack = f"{business.name} {business.cuisine or ''}".casefold()
    return all(word in haystack for word in words)
