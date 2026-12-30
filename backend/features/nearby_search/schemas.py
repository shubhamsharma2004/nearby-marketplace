from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from backend.features.nearby_search.domain import Category
from backend.features.nearby_search.service import NearbyBusiness, NearbyResult


class NearbyQuery(BaseModel):
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    radius: int = Field(default=1000, ge=100, le=5000, description="Metres")
    category: Category | None = Field(default=None, description="Omit for every category")
    limit: int = Field(default=100, ge=1, le=200)
    q: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = Field(
        default=None, description="Keyword or plain-language request. Replaces category"
    )


class BusinessOut(BaseModel):
    id: str
    name: str
    category: Category
    kind: str
    lat: float
    lon: float
    distance_m: int
    address: str | None
    phone: str | None
    website: str | None
    opening_hours: str | None
    source_url: str

    @classmethod
    def from_result(cls, item: NearbyBusiness) -> "BusinessOut":
        b = item.business
        return cls(
            id=b.id,
            name=b.name,
            category=b.category,
            kind=b.kind,
            lat=b.location.lat,
            lon=b.location.lon,
            distance_m=item.distance_m,
            address=b.address,
            phone=b.phone,
            website=b.website,
            opening_hours=b.opening_hours,
            source_url=b.source_url,
        )


class InterpretationOut(BaseModel):
    """How the request was understood, so the user can see and correct it."""

    label: str | None
    text: str | None
    ignored: list[str]
    relaxed: bool


class NearbyResponse(BaseModel):
    results: list[BusinessOut]
    total: int
    truncated: bool
    interpretation: InterpretationOut | None

    @classmethod
    def from_result(cls, result: NearbyResult) -> "NearbyResponse":
        wanted = result.interpretation
        return cls(
            results=[BusinessOut.from_result(item) for item in result.items],
            total=result.total,
            truncated=result.truncated,
            interpretation=wanted
            and InterpretationOut(
                label=wanted.term.label if wanted.term else None,
                text=" ".join(wanted.text) or None,
                ignored=list(wanted.ignored),
                relaxed=result.relaxed,
            ),
        )
