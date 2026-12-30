from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class GeocodeQuery(BaseModel):
    q: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=200)]
    limit: int = Field(default=5, ge=1, le=10)


class PlaceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    label: str
    lat: float
    lon: float


class GeocodeResponse(BaseModel):
    results: list[PlaceOut]
