"""Backend-only Geoapify adapter for address lookup and road routing.

Never expose the server API key to templates or browser JavaScript.
"""
import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app


class MappingProviderError(Exception):
    """A safe, user-facing mapping-provider failure."""


def _request_json(url, params):
    query = urlencode(params)
    request = Request(
        f"{url}?{query}",
        headers={"Accept": "application/json", "User-Agent": "TravelCompanion/1.0"},
    )
    try:
        with urlopen(request, timeout=8) as response:
            payload = json.loads(response.read(2_000_000).decode("utf-8"))
    except HTTPError as exc:
        # Do not include the upstream URL: it contains the API key.
        raise MappingProviderError("The mapping provider rejected the request.") from exc
    except (URLError, TimeoutError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise MappingProviderError("The mapping provider is temporarily unavailable.") from exc
    if not isinstance(payload, dict):
        raise MappingProviderError("The mapping provider returned an invalid response.")
    return payload


def _api_key():
    if current_app.config.get("MAP_PROVIDER") != "geoapify":
        raise MappingProviderError("The selected mapping provider is not available yet.")
    key = current_app.config.get("GEOAPIFY_API_KEY", "").strip()
    if not key:
        raise MappingProviderError("Geoapify is not configured. Add GEOAPIFY_API_KEY to .env.")
    return key


def geocode_address(text, limit=5):
    query = " ".join((text or "").split())
    if not query or len(query) > 200:
        raise ValueError("Enter an address between 1 and 200 characters.")
    payload = _request_json(
        current_app.config["GEOAPIFY_GEOCODING_BASE_URL"] + "/search",
        {
            "text": query,
            "lang": current_app.config.get("GEOAPIFY_LANGUAGE", "en"),
            "limit": max(1, min(int(limit), 5)),
            "filter": "countrycode:bd",
            "format": "json",
            "apiKey": _api_key(),
        },
    )
    results = []
    for item in payload.get("results", []):
        try:
            lat, lon = float(item["lat"]), float(item["lon"])
        except (KeyError, TypeError, ValueError):
            continue
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            continue
        results.append({
            "label": item.get("formatted") or item.get("address_line1") or "Selected place",
            "lat": lat,
            "lon": lon,
            "place_id": item.get("place_id"),
        })
    return results


def route_geojson(waypoints, mode="drive"):
    if mode not in {"drive", "walk", "bicycle"}:
        raise ValueError("Choose drive, walk or bicycle routing.")
    if not isinstance(waypoints, list) or not 2 <= len(waypoints) <= 5:
        raise ValueError("A route must contain between 2 and 5 ordered points.")

    normalized = []
    for point in waypoints:
        if not isinstance(point, dict):
            raise ValueError("Each route point must contain latitude and longitude.")
        lat, lon = point.get("lat"), point.get("lon")
        if isinstance(lat, bool) or isinstance(lon, bool):
            raise ValueError("Route coordinates must be valid numbers.")
        try:
            lat, lon = float(lat), float(lon)
        except (TypeError, ValueError):
            raise ValueError("Route coordinates must be valid numbers.")
        if not math.isfinite(lat) or not math.isfinite(lon):
            raise ValueError("Route coordinates must be finite numbers.")
        if not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError("Route coordinates are outside valid bounds.")
        normalized.append(f"{lat:.7f},{lon:.7f}")

    payload = _request_json(
        current_app.config["GEOAPIFY_ROUTING_BASE_URL"],
        {
            "waypoints": "|".join(normalized),
            "mode": mode,
            "intermediate_waypoint_mode": "pass_through",
            "format": "geojson",
            "apiKey": _api_key(),
        },
    )
    features = payload.get("features")
    if not isinstance(features, list) or not features:
        raise MappingProviderError("No road route was found for these points.")
    feature = features[0]
    geometry = feature.get("geometry") if isinstance(feature, dict) else None
    if not isinstance(geometry, dict) or geometry.get("type") not in {"LineString", "MultiLineString"}:
        raise MappingProviderError("The mapping provider returned invalid route geometry.")
    properties = feature.get("properties", {})
    return {
        "type": "FeatureCollection",
        "features": [feature],
        "summary": {
            "distance_m": properties.get("distance"),
            "duration_s": properties.get("time"),
            "provider": "geoapify",
            "mode": mode,
        },
    }
