from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.features.geocoding.schemas import GeocodeQuery, GeocodeResponse, PlaceOut
from backend.features.geocoding.service import GeocodingService

router = APIRouter(prefix="/location", tags=["location"])


def get_service(request: Request) -> GeocodingService:
    return request.app.state.geocoding_service


@router.get("/geocode")
async def geocode(
    query: Annotated[GeocodeQuery, Query()],
    service: Annotated[GeocodingService, Depends(get_service)],
    response: Response,
) -> GeocodeResponse:
    """Turn a place name or address into coordinates. No match returns an empty list."""
    places = await service.geocode(query.q, query.limit)
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=86400"
    return GeocodeResponse(results=[PlaceOut.model_validate(place) for place in places])
