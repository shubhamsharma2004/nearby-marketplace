import httpx
import pytest

URL = "/api/v1/location/geocode"
PLACE = {"place_id": 1, "display_name": "Delhi, India", "lat": "28.6", "lon": "77.2"}


def test_returns_places_and_identifies_the_app(make_client):
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=[PLACE, {"place_id": 2}])  # second one is malformed

    response = make_client(handler).get(URL, params={"q": "  New   Delhi "})

    assert response.status_code == 200
    assert response.json() == {
        "results": [{"id": "1", "label": "Delhi, India", "lat": 28.6, "lon": 77.2}]
    }
    assert "s-maxage" in response.headers["cache-control"]
    assert seen[0].url.params["q"] == "New Delhi"
    assert seen[0].headers["user-agent"].startswith("NearbyMarketplace/")


def test_repeated_search_is_served_from_cache(make_client):
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json=[PLACE])

    client = make_client(handler)
    client.get(URL, params={"q": "Delhi"})
    client.get(URL, params={"q": "delhi"})
    assert len(calls) == 1


def test_no_match_is_an_empty_list(make_client):
    response = make_client(lambda _: httpx.Response(200, json=[])).get(URL, params={"q": "zzzz"})
    assert response.status_code == 200
    assert response.json() == {"results": []}


@pytest.mark.parametrize("params", [{}, {"q": " "}, {"q": "a"}, {"q": "x" * 201}])
def test_rejects_invalid_query_without_calling_upstream(make_client, params):
    def handler(_):
        pytest.fail("upstream must not be called")

    response = make_client(handler).get(URL, params=params)
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"


def _timeout(request):
    raise httpx.ReadTimeout("slow", request=request)


def _refused(request):
    raise httpx.ConnectError("refused", request=request)


@pytest.mark.parametrize(
    ("handler", "status", "code"),
    [
        (_timeout, 504, "upstream_timeout"),
        (_refused, 502, "upstream_unavailable"),
        (lambda _: httpx.Response(500), 502, "upstream_unavailable"),
        (lambda _: httpx.Response(429), 503, "upstream_rate_limited"),
        (lambda _: httpx.Response(200, text="<html>"), 502, "upstream_unavailable"),
    ],
)
def test_upstream_failures_become_clear_errors(make_client, handler, status, code):
    response = make_client(handler).get(URL, params={"q": "Delhi"})
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert response.headers["cache-control"] == "no-store"


def test_cors_allows_only_configured_origins(make_client):
    client = make_client(
        lambda _: httpx.Response(200, json=[]), allowed_origins="https://ok.example"
    )
    allowed = client.get(URL, params={"q": "Delhi"}, headers={"Origin": "https://ok.example"})
    denied = client.get(URL, params={"q": "Delhi"}, headers={"Origin": "https://bad.example"})
    assert allowed.headers["access-control-allow-origin"] == "https://ok.example"
    assert "access-control-allow-origin" not in denied.headers
