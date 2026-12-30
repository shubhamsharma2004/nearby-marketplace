import asyncio

import pytest

from backend.features.nearby_search.domain import Category, Coordinates
from backend.features.nearby_search.repository import classify, parse_business
from backend.shared.utils.cache import TTLCache


def test_distance_matches_known_value():
    delhi, mumbai = Coordinates(28.6139, 77.2090), Coordinates(19.0760, 72.8777)
    assert delhi.distance_to(mumbai) == pytest.approx(1_148_000, rel=0.01)


@pytest.mark.parametrize(
    ("tags", "expected"),
    [
        ({"amenity": "fast_food"}, (Category.FOOD, "fast_food")),
        ({"shop": "bakery"}, (Category.CAFE, "bakery")),
        ({"shop": "florist"}, (Category.SHOPPING, "florist")),
        ({"shop": "yes"}, (Category.SHOPPING, "shop")),
        ({"shop": "vacant"}, None),
        ({"amenity": "bench"}, None),
    ],
)
def test_classification(tags, expected):
    assert classify(tags) == expected


@pytest.mark.parametrize(
    ("website", "expected"),
    [
        ("https://a.example/x", "https://a.example/x"),
        ("a.example", "https://a.example"),
        ("https://a.example; https://b.example", "https://a.example"),
        ("javascript:alert(1)", None),
        ("javascript://a.example/%0aalert(1)", None),
        ("", None),
    ],
)
def test_only_web_links_are_accepted(website, expected):
    business = parse_business(
        {
            "type": "way",
            "id": 9,
            "center": {"lat": 1, "lon": 2},
            "tags": {"name": "X", "shop": "yes", "website": website},
        }
    )
    assert business.website == expected


async def test_cache_merges_concurrent_requests():
    calls = 0

    async def load():
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.01)
        return "value"

    cache = TTLCache(ttl_s=60)
    results = await asyncio.gather(*(cache.get_or_load("key", load) for _ in range(5)))
    assert results == ["value"] * 5
    assert calls == 1
