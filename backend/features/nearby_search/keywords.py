"""Turns a plain-language request into something the map data can answer.

A fixed vocabulary is used instead of an AI model: it is instant, free, predictable and
easy to test. Words it does not know are still searched for in business names and cuisines.
"""

import re
from dataclasses import dataclass

from backend.features.nearby_search.domain import Category

TagFilter = tuple[str, str]


@dataclass(frozen=True, slots=True)
class Term:
    """A kind of business people ask for, and how OpenStreetMap tags it."""

    label: str
    category: Category
    tags: tuple[TagFilter, ...]
    words: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Interpretation:
    term: Term | None
    text: tuple[str, ...]  # remaining words, matched against name and cuisine
    ignored: tuple[str, ...]  # wishes the data cannot answer, such as "cheap"

    @property
    def is_empty(self) -> bool:
        return self.term is None and not self.text


def _term(label: str, category: Category, tags: str, words: str) -> Term:
    pairs = tuple((key, value) for key, value in (tag.split("=") for tag in tags.split()))
    return Term(label, category, pairs, tuple(word.strip() for word in words.split(",")))


_C = Category
TERMS = (
    _term("Pharmacies", _C.HEALTH, "amenity=pharmacy shop=chemist healthcare=pharmacy",
          "pharmacy, chemist, drugstore, drug store, medical store, medicine, medicine shop"),
    _term("Hospitals", _C.HEALTH, "amenity=hospital", "hospital, emergency room"),
    _term("Doctors and clinics", _C.HEALTH, "amenity=doctors amenity=clinic healthcare=doctor",
          "doctor, clinic, physician, gp, medical centre, medical center"),
    _term("Dentists", _C.HEALTH, "amenity=dentist healthcare=dentist", "dentist, dental, dental clinic"),
    _term("Opticians", _C.HEALTH, "shop=optician", "optician, optometrist, glasses, eye doctor"),
    _term("Vets", _C.HEALTH, "amenity=veterinary", "vet, veterinary, veterinarian, animal hospital"),
    _term("Restaurants", _C.FOOD, "amenity=restaurant amenity=fast_food amenity=food_court",
          "restaurant, food, eat, place to eat, dinner, lunch, meal, dining, dhaba"),
    _term("Fast food", _C.FOOD, "amenity=fast_food", "fast food, takeaway, takeout"),
    _term("Bars and pubs", _C.FOOD, "amenity=bar amenity=pub", "bar, pub, drink, beer"),
    _term("Cafes", _C.CAFE, "amenity=cafe shop=coffee", "cafe, coffee, coffee shop, tea"),
    _term("Bakeries", _C.CAFE, "shop=bakery shop=pastry", "bakery, cake, bread, pastry"),
    _term("Ice cream", _C.CAFE, "amenity=ice_cream shop=ice_cream", "ice cream, gelato"),
    _term("Groceries", _C.GROCERY, "shop=supermarket shop=convenience shop=grocery shop=greengrocer",
          "grocery, grocery store, supermarket, convenience store, kirana, vegetable, fruit, milk"),
    _term("Markets", _C.GROCERY, "amenity=marketplace", "market, marketplace"),
    _term("Banks", _C.SERVICES, "amenity=bank", "bank"),
    _term("ATMs", _C.SERVICES, "amenity=atm", "atm, cash machine, cash"),
    _term("Fuel stations", _C.SERVICES, "amenity=fuel",
          "petrol, petrol pump, petrol station, fuel, gas station, diesel"),
    _term("EV charging", _C.SERVICES, "amenity=charging_station",
          "ev charging, ev charging station, ev charger, charging station, electric car charger"),
    _term("Post offices", _C.SERVICES, "amenity=post_office", "post office, courier"),
    _term("Hair and beauty", _C.SERVICES, "shop=hairdresser shop=beauty",
          "salon, hairdresser, haircut, barber, beauty parlour, beauty salon, parlour, spa"),
    _term("Laundries", _C.SERVICES, "shop=laundry shop=dry_cleaning",
          "laundry, laundromat, dry cleaner, dry cleaning"),
    _term("Car repair", _C.SERVICES, "shop=car_repair",
          "mechanic, car repair, garage, car service, auto repair"),
    _term("Gyms", _C.SERVICES, "leisure=fitness_centre", "gym, fitness, fitness centre, fitness center"),
    _term("Plumbers", _C.SERVICES, "craft=plumber", "plumber, plumbing"),
    _term("Electricians", _C.SERVICES, "craft=electrician", "electrician"),
    _term("Tailors", _C.SERVICES, "shop=tailor craft=tailor", "tailor, alteration"),
    _term("Hotels", _C.LODGING,
          "tourism=hotel tourism=guest_house tourism=hostel tourism=motel",
          "hotel, hostel, guest house, guesthouse, motel, place to stay, accommodation, lodge"),
    _term("Clothes", _C.SHOPPING, "shop=clothes shop=boutique", "clothes, clothing, fashion, boutique"),
    _term("Shoes", _C.SHOPPING, "shop=shoes", "shoe, footwear"),
    _term("Electronics", _C.SHOPPING, "shop=electronics shop=computer shop=mobile_phone",
          "electronics, computer, laptop, mobile, mobile phone, phone"),
    _term("Bookshops", _C.SHOPPING, "shop=books", "book, bookshop, bookstore"),
    _term("Hardware", _C.SHOPPING, "shop=hardware shop=doityourself", "hardware, tool, diy"),
    _term("Florists", _C.SHOPPING, "shop=florist", "florist, flower"),
    _term("Jewellers", _C.SHOPPING, "shop=jewelry", "jeweller, jeweler, jewellery, jewelry"),
    _term("Furniture", _C.SHOPPING, "shop=furniture", "furniture"),
    _term("Toys", _C.SHOPPING, "shop=toys", "toy"),
    _term("Sports shops", _C.SHOPPING, "shop=sports", "sport, sporting goods"),
    _term("Pet shops", _C.SHOPPING, "shop=pet", "pet, pet shop, pet food"),
    _term("Shopping centres", _C.SHOPPING, "shop=mall shop=department_store",
          "mall, shopping mall, shopping centre, shopping center, department store"),
)  # fmt: skip

FILLER = set(
    "a an the some any i me my we want need find show search looking for to buy get where is are "
    "can please nearby near around here local store shop place service that with and or good go "
    "someone who fix".split()
)
UNSUPPORTED = set(
    "open now 24 24x7 247 hour hours today tonight late cheap cheapest affordable best top rated "
    "popular famous".split()
)
MAX_PHRASE = 3


def _singular(word: str) -> str:
    if len(word) <= 3 or word.endswith("ss"):
        return word
    if word.endswith("ies"):
        return word[:-3] + "y"
    if word.endswith(("ches", "shes", "sses", "xes")):
        return word[:-2]
    return word[:-1] if word.endswith("s") else word


def _words(text: str) -> list[str]:
    joined = re.sub(r"['’]", "", text.casefold())
    return [_singular(word) for word in re.findall(r"\w+", joined.replace("_", " "))]


_VOCABULARY = {tuple(_words(word)): term for term in TERMS for word in term.words}
_FILLER = {_singular(word) for word in FILLER}
_UNSUPPORTED = {_singular(word) for word in UNSUPPORTED}


def interpret(request: str) -> Interpretation:
    words = _words(request)
    term, words = _take_term(words)
    # "24 hour" and similar mean something only as a wish, never as a name.
    ignored = tuple(dict.fromkeys(word for word in words if word in _UNSUPPORTED))
    text = tuple(w for w in words if w not in _UNSUPPORTED and w not in _FILLER)
    return Interpretation(term, text, ignored)


def _take_term(words: list[str]) -> tuple[Term | None, list[str]]:
    """Remove the longest known phrase. On a tie the last wins: "pizza bar" is a bar."""
    for size in range(MAX_PHRASE, 0, -1):
        for start in range(len(words) - size, -1, -1):
            term = _VOCABULARY.get(tuple(words[start : start + size]))
            if term:
                return term, words[:start] + words[start + size :]
    return None, words
