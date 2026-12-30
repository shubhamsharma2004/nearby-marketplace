from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Place:
    id: str
    label: str
    lat: float
    lon: float


class Geocoder(Protocol):
    async def search(self, query: str, limit: int) -> list[Place]: ...
