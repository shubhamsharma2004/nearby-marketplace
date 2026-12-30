from urllib.parse import parse_qs

import httpx
import pytest

from backend.features.nearby_search.keywords import interpret

URL = "/api/v1/nearby/search"
HERE = {"lat": 28.6, "lon": 77.2}


@pytest.mark.parametrize(
    ("request_text", "label", "text"),
    [
        ("pharmacies", "Pharmacies", ()),
        ("I need a chemist", "Pharmacies", ()),
        ("where can I get coffee", "Cafes", ()),
        ("Coffee shops", "Cafes", ()),
        ("EV charging stations", "EV charging", ()),
        ("italian restaurants", "Restaurants", ("italian",)),
        ("dentists", "Dentists", ()),
        ("someone to fix my car: mechanic", "Car repair", ("car",)),
        ("McDonald's", None, ("mcdonald",)),
        ("sushi", None, ("sushi",)),
    ],
)
def test_understands_requests(request_text, label, text):
    result = interpret(request_text)
    assert (result.term.label if result.term else None) == label
    assert result.text == text


def test_reports_wishes_it_cannot_answer():
    result = interpret("cheap pharmacy open now")
    assert result.term.label == "Pharmacies"
    assert result.ignored == ("cheap", "open", "now")
    assert result.text == ()


def element(osm_id, **tags):
    return {"type": "node", "id": osm_id, "lat": 28.601, "lon": 77.2, "tags": tags}


def search(make_client, q, elements):
    sent = []

    def handler(request):
        sent.append(parse_qs(request.content.decode())["data"][0])
        return httpx.Response(200, json={"elements": elements})

    response = make_client(handler).get(URL, params={**HERE, "q": q})
    assert response.status_code == 200, response.text
    return response.json(), sent


def test_known_kind_uses_its_tags(make_client):
    body, sent = search(make_client, "pharmacies", [element(1, name="A", amenity="pharmacy")])
    assert '["amenity"="pharmacy"]' in sent[0]
    assert '["shop"="chemist"]' in sent[0]
    assert body["results"][0]["category"] == "health"
    assert body["interpretation"]["label"] == "Pharmacies"


def test_unnamed_machine_uses_its_operator(make_client):
    body, _ = search(
        make_client, "atm", [element(1, amenity="atm", operator="HDFC"), element(2, amenity="atm")]
    )
    assert [r["name"] for r in body["results"]] == ["HDFC"]


def test_extra_words_narrow_the_results(make_client):
    elements = [
        element(1, name="Roma", amenity="restaurant", cuisine="italian;pizza"),
        element(2, name="Taj", amenity="restaurant", cuisine="indian"),
    ]
    body, _ = search(make_client, "italian restaurants", elements)
    assert [r["name"] for r in body["results"]] == ["Roma"]
    assert body["interpretation"]["relaxed"] is False

    body, _ = search(make_client, "korean restaurants", elements)
    assert body["total"] == 2
    assert body["interpretation"]["relaxed"] is True


def test_other_words_search_names_and_cannot_change_the_query(make_client):
    _, sent = search(make_client, 'sushi"];out;//', [])
    assert '["name"~"sushi.{0,3}out",i]' in sent[0]
    assert '["cuisine"~"sushi.{0,3}out",i]' in sent[0]


def test_text_search_covers_businesses_outside_the_categories(make_client):
    body, _ = search(make_client, "wework", [element(1, name="WeWork", office="coworking")])
    assert body["results"][0]["kind"] == "coworking"


def test_filler_only_request_shows_everything(make_client):
    body, _ = search(make_client, "shops near me", [element(1, name="A", shop="books")])
    assert body["total"] == 1


def test_rejects_long_request(make_client):
    client = make_client(lambda _: pytest.fail("upstream must not be called"))
    assert client.get(URL, params={**HERE, "q": "x" * 101}).status_code == 422
