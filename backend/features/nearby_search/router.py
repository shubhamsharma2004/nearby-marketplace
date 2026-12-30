from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, Response

from backend.features.nearby_search.schemas import NearbyQuery, NearbyResponse
from backend.features.nearby_search.service import NearbySearchService

router = APIRouter(prefix="/nearby", tags=["nearby"])


def get_service(request: Request) -> NearbySearchService:
    return request.app.state.nearby_service


@router.get("/search")
async def search_nearby(
    query: Annotated[NearbyQuery, Query()],
    service: Annotated[NearbySearchService, Depends(get_service)],
    response: Response,
) -> NearbyResponse:
    """List businesses around a point, nearest first, optionally matching a request."""
    result = await service.search(
        query.lat, query.lon, query.radius, query.category, query.limit, query.q
    )
    response.headers["Cache-Control"] = "public, max-age=0, s-maxage=900"
    return NearbyResponse.from_result(result)
