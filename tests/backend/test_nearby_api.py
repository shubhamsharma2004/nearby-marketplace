from urllib.parse import parse_qs

import httpx
import pytest

URL = "/api/v1/nearby/search"
HERE = {"lat": 28.6, "lon": 77.2}


def element(osm_id, lat, lon=77.2, **tags):
    return {"type": "node", "id": osm_id, "lat": lat, "lon": lon, "tags": tags}


ELEMENTS = [
    element(1, 28.605, name="Far Cafe", amenity="cafe"),
    element(2, 28.601, name="Near Books", shop="books"),
    element(3, 28.602, amenity="cafe"),  # unnamed: skipped
]


def ok(_):
    return httpx.Response(200, json={"elements": ELEMENTS})


def test_returns_named_businesses_nearest_first(make_client):
    body = make_client(ok).get(URL, params=HERE).json()
    assert [r["name"] for r in body["results"]] == ["Near Books", "Far Cafe"]
    assert body["results"][0]["distance_m"] == pytest.approx(111, abs=1)
    assert body["total"] == 2
    assert body["truncated"] is False


def test_limit_marks_result_as_truncated(make_client):
    body = make_client(ok).get(URL, params={**HERE, "limit": 1}).json()
    assert len(body["results"]) == 1
    assert body["total"] == 2
    assert body["truncated"] is True


def test_category_filters_results(make_client):
    body = make_client(ok).get(URL, params={**HERE, "category": "cafe"}).json()
    assert [r["name"] for r in body["results"]] == ["Far Cafe"]


def test_coordinates_are_rounded_before_leaving_the_server(make_client):
    sent = []

    def handler(request):
        sent.append(parse_qs(request.content.decode())["data"][0])
        return ok(request)

    make_client(handler).get(URL, params={"lat": 28.600012345, "lon": 77.200012345})
    assert "(around:1000,28.6,77.2)" in sent[0]


@pytest.mark.parametrize(
    "bad_response",
    [
        httpx.Response(504),
        httpx.Response(200, json={"elements": [], "remark": "runtime error: timed out"}),
    ],
)
def test_falls_back_to_mirror(make_client, bad_response):
    def handler(request):
        return bad_response if request.url.host == "primary.test" else ok(request)

    response = make_client(handler).get(URL, params=HERE)
    assert response.status_code == 200
    assert response.json()["total"] == 2


def test_all_mirrors_down_is_an_error_not_an_empty_list(make_client):
    response = make_client(lambda _: httpx.Response(503)).get(URL, params=HERE)
    assert response.status_code == 502


def test_failures_are_not_cached(make_client):
    state = {"up": False}

    def handler(request):
        return ok(request) if state["up"] else httpx.Response(503)

    client = make_client(handler)
    assert client.get(URL, params=HERE).status_code == 502
    state["up"] = True
    assert client.get(URL, params=HERE).status_code == 200


@pytest.mark.parametrize(
    "bad",
    [
        {"lat": 91},
        {"lon": -181},
        {"lat": "nan"},
        {"radius": 99},
        {"radius": 5001},
        {"category": "nope"},
        {"limit": 0},
        {"limit": 201},
    ],
)
def test_rejects_invalid_input(make_client, bad):
    def handler(_):
        pytest.fail("upstream must not be called")

    response = make_client(handler).get(URL, params={**HERE, **bad})
    assert response.status_code == 422
