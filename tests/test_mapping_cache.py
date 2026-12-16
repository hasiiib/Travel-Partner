from flask import Flask

from app.mapping_cache import _CACHE, _LOCK, ttl_cache


def test_ttl_cache_reuses_successful_results_and_returns_copies():
    app = Flask(__name__)
    calls = []

    @ttl_cache(seconds=60)
    def lookup(query):
        calls.append(query)
        return {"results": [query]}

    with app.app_context():
        with _LOCK:
            _CACHE.clear()
        first = lookup("Dhanmondi")
        first["results"].append("mutated")
        second = lookup("Dhanmondi")
        third = lookup("Gulshan")

    assert second == {"results": ["Dhanmondi"]}
    assert third == {"results": ["Gulshan"]}
    assert calls == ["Dhanmondi", "Gulshan"]
