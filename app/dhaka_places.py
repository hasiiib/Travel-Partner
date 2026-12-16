"""Curated Dhaka areas and landmarks, plus query/label matching for place search.

Commercial geocoders know Dhaka's shops and roads but often have no entry for
the areas people actually type ("Uttara Sector 1", "Mirpur 10", "Banani").
This module answers those from a reviewed list and gives a relevance score the
geocoder uses to rank provider results against the user's words.
"""
import json
import re
from pathlib import Path

_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "geo" / "dhaka_areas.json"
_BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_TOKEN_ALIASES = {"sec": "sector", "sect": "sector", "uttora": "uttara", "dhanmandi": "dhanmondi",
                  "gulshan1": "gulshan 1", "gulshan2": "gulshan 2"}
_NOISE = {"dhaka", "bangladesh", "ঢাকা", "বাংলাদেশ"}


def normalize_tokens(text):
    """Lower-case word tokens; Bengali digits become ASCII, leading zeros drop, "sec" becomes "sector"."""
    text = (text or "").translate(_BENGALI_DIGITS).lower()
    text = re.sub(r"([a-z])(\d)", r"\1 \2", text)  # "sector1" / "mirpur10"
    tokens = []
    for raw in re.findall(r"[\wঀ-৿]+", text):
        raw = _TOKEN_ALIASES.get(raw, raw)
        for token in raw.split():
            if token.isdigit():
                token = str(int(token))
            if token not in _NOISE:
                tokens.append(token)
    return tokens


def match_score(query_tokens, candidate_tokens):
    """0..1 share of query words present in the candidate.

    Numbers must match exactly so "sector 1" never matches "sector 10"; the last
    query word may be a prefix of a candidate word while the user is still typing.
    """
    if not query_tokens:
        return 0.0
    candidates = set(candidate_tokens)
    hits = 0
    for index, token in enumerate(query_tokens):
        typing_last_word = (index == len(query_tokens) - 1 and not token.isdigit() and len(token) >= 2
                            and any(c.startswith(token) and not c.isdigit() for c in candidates))
        if token in candidates or typing_last_word:
            hits += 1
    return hits / len(query_tokens)


def _load():
    with _DATA_PATH.open(encoding="utf-8") as source:
        data = json.load(source)
    places = []
    for item in data["places"]:
        label = item["label"]
        slug = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-")
        names = [label, *item.get("aliases", [])]
        places.append({
            "label": label if "Dhaka" in label else f"{label}, Dhaka",
            "lat": float(item["lat"]), "lon": float(item["lon"]),
            "place_id": f"dhaka-area:{slug}",
            "city": label, "state": "Dhaka", "country": "Bangladesh",
            "kind": item.get("kind", "area"),
            "_names": [normalize_tokens(name) for name in names],
        })
    return places


KNOWN_PLACES = _load()


def search_known_places(query, limit=3):
    """Curated places whose name or alias contains every word of ``query``."""
    tokens = normalize_tokens(query)
    if not tokens:
        return []
    scored = []
    for order, place in enumerate(KNOWN_PLACES):
        best = 0.0
        for name in place["_names"]:
            score = match_score(tokens, name)
            if score == 1.0 and len(name) == len(tokens):
                score = 2.0  # the user typed exactly this name
            best = max(best, score)
        if best >= 1.0:
            scored.append((-best, order, place))
    scored.sort(key=lambda row: row[:2])
    return [{k: v for k, v in place.items() if not k.startswith("_") and k != "kind"}
            for _, _, place in scored[:limit]]
