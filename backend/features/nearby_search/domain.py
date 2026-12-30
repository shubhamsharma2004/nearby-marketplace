from dataclasses import dataclass
from enum import StrEnum
from math import asin, cos, radians, sin, sqrt
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from backend.features.nearby_search.keywords import Interpretation

EARTH_RADIUS_M = 6_371_000


class Category(StrEnum):
    FOOD = "food"
    CAFE = "cafe"
    GROCERY = "grocery"
    HEALTH = "health"
    SERVICES = "services"
    LODGING = "lodging"
    SHOPPING = "shopping"


@dataclass(frozen=True, slots=True)
class Coordinates:
    lat: float
    lon: float

    def distance_to(self, other: "Coordinates") -> float:
        """Great-circle distance in metres."""
        lat1, lat2 = radians(self.lat), radians(other.lat)
        d_lat, d_lon = lat2 - lat1, radians(other.lon - self.lon)
        a = sin(d_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(d_lon / 2) ** 2
        return 2 * EARTH_RADIUS_M * asin(min(1.0, sqrt(a)))


@dataclass(frozen=True, slots=True)
class Business:
    id: str
    name: str
    category: Category
    kind: str
    location: Coordinates
    source_url: str
    address: str | None = None
    phone: str | None = None
    website: str | None = None
    opening_hours: str | None = None
    cuisine: str | None = None


@dataclass(frozen=True, slots=True)
class BusinessBatch:
    businesses: list[Business]
    truncated: bool  # the data source held more matches than it returned


class BusinessRepository(Protocol):
    async def find_near(
        self, center: Coordinates, radius_m: int, category: Category | None
    ) -> BusinessBatch: ...

    async def find_matching(
        self, center: Coordinates, radius_m: int, request: "Interpretation"
    ) -> BusinessBatch: ...
