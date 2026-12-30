"""Reads businesses from OpenStreetMap through the Overpass API."""

import logging
from collections.abc import Sequence
from typing import Any
from urllib.parse import urlsplit

import httpx

from backend.core.exceptions import AppError, UpstreamUnavailableError
from backend.features.nearby_search.domain import (
    Business,
    BusinessBatch,
    Category,
    Coordinates,
)
from backend.shared.clients.http import request_json

logger = logging.getLogger(__name__)

SERVICE = "OpenStreetMap business data"
MAX_ELEMENTS = 1500

# OSM tag values per category, checked in order. Any shop not listed counts as SHOPPING.
CATEGORY_TAGS: dict[Category, dict[str, tuple[str, ...]]] = {
    Category.FOOD: {"amenity": ("restaurant", "fast_food", "food_court", "bar", "pub")},
    Category.CAFE: {"amenity": ("cafe", "ice_cream"), "shop": ("bakery", "coffee", "tea")},
    Category.GROCERY: {
        "shop": ("supermarket", "convenience", "greengrocer", "grocery", "butcher", "dairy"),
        "amenity": ("marketplace",),
    },
    Category.HEALTH: {
        "amenity": ("pharmacy", "hospital", "clinic", "doctors", "dentist"),
        "shop": ("chemist", "optician", "medical_supply"),
    },
    Category.SERVICES: {
        "amenity": ("bank", "post_office", "fuel", "car_wash", "car_rental"),
        "shop": ("hairdresser", "beauty", "laundry", "dry_cleaning", "car_repair", "tailor"),
    },
    Category.LODGING: {"tourism": ("hotel", "guest_house", "hostel", "motel", "apartment")},
}
NOT_BUSINESSES = {"vacant", "no"}


class OverpassBusinessRepository:
    def __init__(
        self, client: httpx.AsyncClient, endpoints: Sequence[str], timeout_s: float
    ) -> None:
        self._client = client
        self._endpoints = endpoints
        self._timeout_s = timeout_s

    async def find_near(
        self, center: Coordinates, radius_m: int, category: Category | None
    ) -> BusinessBatch:
        query = build_query(center, radius_m, category, int(self._timeout_s))
        elements = await self._run(query)
        businesses = [b for b in map(parse_business, elements) if b is not None]
        if category is not None:
            businesses = [b for b in businesses if b.category is category]
        return BusinessBatch(businesses, truncated=len(elements) >= MAX_ELEMENTS)

    async def _run(self, query: str) -> list[dict[str, Any]]:
        """Try each mirror in turn, raising the last failure if none answers."""
        last_error: AppError = UpstreamUnavailableError(f"{SERVICE} is not configured.")
        for endpoint in self._endpoints:
            try:
                payload = await request_json(
                    self._client,
                    "POST",
                    endpoint,
                    service=SERVICE,
                    data={"data": query},
                    timeout=self._timeout_s,
                )
                # Overpass reports query timeouts as HTTP 200 with a "remark".
                if "error" in payload.get("remark", ""):
                    raise UpstreamUnavailableError(f"{SERVICE} is overloaded. Try again shortly.")
                return payload.get("elements", [])
            except AppError as exc:
                logger.warning("Overpass mirror failed with %s", exc.code)
                last_error = exc
        raise last_error


def build_query(
    center: Coordinates, radius_m: int, category: Category | None, timeout_s: int
) -> str:
    """Every interpolated value is a validated number or a constant from this module."""
    if category is None:
        selectors = [_selector(key, values) for key, values in _all_tags().items()] + ['["shop"]']
    elif category is Category.SHOPPING:
        selectors = ['["shop"]']
    else:
        selectors = [_selector(key, values) for key, values in CATEGORY_TAGS[category].items()]

    around = f"(around:{radius_m},{center.lat},{center.lon})"
    body = "".join(f'nwr{around}{selector}["name"];' for selector in selectors)
    return f"[out:json][timeout:{timeout_s}];({body});out center tags {MAX_ELEMENTS};"


def _all_tags() -> dict[str, tuple[str, ...]]:
    merged: dict[str, tuple[str, ...]] = {}
    for tags in CATEGORY_TAGS.values():
        for key, values in tags.items():
            if key != "shop":  # covered by the catch-all shop selector
                merged[key] = merged.get(key, ()) + values
    return merged


def _selector(key: str, values: Sequence[str]) -> str:
    return f'["{key}"~"^({"|".join(values)})$"]'


def parse_business(element: dict[str, Any]) -> Business | None:
    tags = element.get("tags") or {}
    point = element.get("center") or element
    classified = classify(tags)
    if not tags.get("name") or classified is None or "lat" not in point or "lon" not in point:
        return None

    category, kind = classified
    osm_id = f"{element['type']}/{element['id']}"
    return Business(
        id=osm_id,
        name=tags.get("name:en") or tags["name"],
        category=category,
        kind=kind.replace("_", " "),
        location=Coordinates(point["lat"], point["lon"]),
        source_url=f"https://www.openstreetmap.org/{osm_id}",
        address=_address(tags),
        phone=tags.get("phone") or tags.get("contact:phone"),
        website=_safe_url(tags.get("website") or tags.get("contact:website")),
        opening_hours=tags.get("opening_hours"),
    )


def classify(tags: dict[str, str]) -> tuple[Category, str] | None:
    for category, keys in CATEGORY_TAGS.items():
        for key, values in keys.items():
            if tags.get(key) in values:
                return category, tags[key]
    shop = tags.get("shop")
    if shop and shop not in NOT_BUSINESSES:
        return Category.SHOPPING, "shop" if shop == "yes" else shop
    return None


def _address(tags: dict[str, str]) -> str | None:
    if tags.get("addr:full"):
        return tags["addr:full"]
    street = " ".join(filter(None, (tags.get("addr:housenumber"), tags.get("addr:street"))))
    parts = [street, tags.get("addr:suburb"), tags.get("addr:city")]
    return ", ".join(part for part in parts if part) or None


def _safe_url(value: str | None) -> str | None:
    """OSM is publicly editable, so only plain web links are allowed through."""
    if not value:
        return None
    url = value.split(";")[0].strip()
    if "://" not in url:
        url = f"https://{url}"
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    is_web_link = parsed.scheme in ("http", "https") and "." in (parsed.hostname or "")
    return url if is_web_link else None
