"""Reads businesses from OpenStreetMap through the Overpass API."""

import logging
import re
from collections.abc import Callable, Sequence
from functools import partial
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
from backend.features.nearby_search.keywords import Interpretation, Term
from backend.shared.clients.http import request_json

logger = logging.getLogger(__name__)

Classification = tuple[Category, str]
Classifier = Callable[[dict[str, str]], Classification | None]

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
BUSINESS_KEYS = ("amenity", "shop", "tourism", "leisure", "craft", "office", "healthcare")
ANY_BUSINESS = f'[~"^({"|".join(BUSINESS_KEYS)})$"~"."]'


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

    async def find_matching(
        self, center: Coordinates, radius_m: int, request: Interpretation
    ) -> BusinessBatch:
        """Find a known kind of business, or search names and cuisines for other words."""
        around = f"(around:{radius_m},{center.lat},{center.lon})"
        if request.term:
            selectors = [f'["{key}"="{value}"]' for key, value in request.term.tags]
        else:
            pattern = _text_pattern(request.text)
            selectors = [f'{ANY_BUSINESS}["{key}"~"{pattern}",i]' for key in ("name", "cuisine")]
        elements = await self._run(_wrap(around, selectors, int(self._timeout_s)))
        classifier = partial(classify_as, request.term) if request.term else classify_any
        parsed = (parse_business(element, classifier) for element in elements)
        return BusinessBatch([b for b in parsed if b], truncated=len(elements) >= MAX_ELEMENTS)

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
    return _wrap(around, [f'{selector}["name"]' for selector in selectors], timeout_s)


def _wrap(around: str, selectors: Sequence[str], timeout_s: int) -> str:
    body = "".join(f"nwr{around}{selector};" for selector in selectors)
    return f"[out:json][timeout:{timeout_s}];({body});out center tags {MAX_ELEMENTS};"


def _text_pattern(words: Sequence[str]) -> str:
    """Words in order with small gaps, so "mcdonald" also finds "Mc Donald's".

    Only letters and digits survive, so user text cannot alter the query.
    """
    return ".{0,3}".join(re.sub(r"[\W_]", "", word) for word in words)


def _all_tags() -> dict[str, tuple[str, ...]]:
    merged: dict[str, tuple[str, ...]] = {}
    for tags in CATEGORY_TAGS.values():
        for key, values in tags.items():
            if key != "shop":  # covered by the catch-all shop selector
                merged[key] = merged.get(key, ()) + values
    return merged


def _selector(key: str, values: Sequence[str]) -> str:
    return f'["{key}"~"^({"|".join(values)})$"]'


def parse_business(
    element: dict[str, Any], classifier: Classifier | None = None
) -> Business | None:
    tags = element.get("tags") or {}
    point = element.get("center") or element
    classified = (classifier or classify)(tags)
    # Machines and small stalls often have a brand or operator but no name.
    name = next((tags[k] for k in ("name:en", "name", "brand", "operator") if tags.get(k)), None)
    if not name or classified is None or "lat" not in point or "lon" not in point:
        return None

    category, kind = classified
    osm_id = f"{element['type']}/{element['id']}"
    return Business(
        id=osm_id,
        name=name,
        category=category,
        kind=kind.replace("_", " "),
        location=Coordinates(point["lat"], point["lon"]),
        source_url=f"https://www.openstreetmap.org/{osm_id}",
        address=_address(tags),
        phone=tags.get("phone") or tags.get("contact:phone"),
        website=_safe_url(tags.get("website") or tags.get("contact:website")),
        opening_hours=tags.get("opening_hours"),
        cuisine=tags.get("cuisine"),
    )


def classify_any(tags: dict[str, str]) -> Classification | None:
    """For text searches, which also reach businesses outside the browsing categories."""
    if known := classify(tags):
        return known
    for key in BUSINESS_KEYS:
        if tags.get(key) and key != "shop":
            return Category.SERVICES, key if tags[key] == "yes" else tags[key]
    return None


def classify_as(term: Term, tags: dict[str, str]) -> Classification | None:
    kind = next((value for key, value in term.tags if tags.get(key) == value), None)
    return (term.category, kind) if kind else None


def classify(tags: dict[str, str]) -> Classification | None:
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
