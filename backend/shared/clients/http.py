"""Thin wrapper that turns transport failures into application errors."""

import logging
from typing import Any

import httpx

from backend.core.exceptions import (
    UpstreamRateLimitedError,
    UpstreamTimeoutError,
    UpstreamUnavailableError,
)

logger = logging.getLogger(__name__)


async def request_json(
    client: httpx.AsyncClient, method: str, url: str, *, service: str, **kwargs: Any
) -> Any:
    """Call an external API and return its JSON.

    Only the service name and status are logged: URLs may contain a user's location.
    """
    try:
        response = await client.request(method, url, **kwargs)
    except httpx.TimeoutException as exc:
        logger.warning("%s timed out", service)
        raise UpstreamTimeoutError(f"{service} took too long to respond.") from exc
    except httpx.HTTPError as exc:
        logger.warning("%s request failed: %s", service, type(exc).__name__)
        raise UpstreamUnavailableError(f"{service} could not be reached.") from exc

    if response.status_code == 429:
        logger.warning("%s rate limited the request", service)
        raise UpstreamRateLimitedError(f"{service} is busy. Try again in a moment.")
    if response.is_error:
        logger.warning("%s returned HTTP %s", service, response.status_code)
        raise UpstreamUnavailableError(f"{service} is unavailable right now.")

    try:
        return response.json()
    except ValueError as exc:
        logger.warning("%s returned a non-JSON body", service)
        raise UpstreamUnavailableError(f"{service} returned an unexpected response.") from exc
