"""Backend-only Geoapify and local Nominatim/OSRM adapters.

Never expose provider credentials or private service URLs to browser JavaScript.
"""
import json
import math
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app

from . import dhaka_scope
from .dhaka_places import match_score, normalize_tokens, search_known_places
from .dhaka_scope import is_dhaka_point
from .mapping_cache import ttl_cache


class MappingProviderError(Exception):
    """A safe, user-facing mapping-provider failure."""


def _request_json(url, params):
    query = urlencode(params)
    request = Request(
        f"{url}?{query}",
        headers={"Accept": "application/json", "User-Agent": current_app.config.get("LOCAL_NOMINATIM_USER_AGENT", "TravelCompanion/1.0")},
    )
    try:
        timeout = 20 if current_app.config.get("MAP_PROVIDER") == "local" else 8
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read(2_000_000).decode("utf-8"))
    except HTTPError as exc:
        # Do not include the upstream URL: it contains the API key.
        raise MappingProviderError("The mapping provider rejected the request.") from exc
    # OSError covers URLError, timeouts, connection resets and
    # http.client.RemoteDisconnected from a flaky upstream.
    except (OSError, ValueError) as exc:
        raise MappingProviderError("The mapping provider is temporarily unavailable.") from exc
    if not isinstance(payload, (dict, list)):
        raise MappingProviderError("The mapping provider returned an invalid response.")
    return payload


def _api_key():
    if current_app.config.get("MAP_PROVIDER") != "geoapify":
        raise MappingProviderError("The selected mapping provider is not available yet.")
    key = current_app.config.get("GEOAPIFY_API_KEY", "").strip()
    if not key:
        raise MappingProviderError("Geoapify is not configured. Add GEOAPIFY_API_KEY to .env.")
    return key


def _normalize_geocode_result(item):
    try:
        lat, lon = float(item["lat"]), float(item["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if not is_dhaka_point(lat, lon):
        return None
    return {
        "label": item.get("formatted") or item.get("address_line1") or "Selected place",
        "lat": lat, "lon": lon, "place_id": item.get("place_id"),
        "city": item.get("city") or item.get("town") or item.get("village") or item.get("suburb"),
        "state": item.get("state") or item.get("state_district") or item.get("county"),
        "country": item.get("country") or "Bangladesh",
    }

def _normalize_nominatim_result(item):
    address = item.get("address") or {}
    try:
        lat, lon = float(item["lat"]), float(item["lon"])
    except (KeyError, TypeError, ValueError):
        return None
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return None
    if not is_dhaka_point(lat, lon):
        return None
    country = address.get("country") or "Bangladesh"
    if str(country).strip().lower() not in {"bangladesh", "বাংলাদেশ"}:
        return None
    return {
        "label": item.get("display_name") or "Selected place",
        "lat": lat, "lon": lon,
        "place_id": str(item.get("place_id") or item.get("osm_id") or ""),
        "city": address.get("city") or address.get("town") or address.get("village") or address.get("suburb"),
        "state": address.get("state") or address.get("state_district") or address.get("county"),
        "country": country,
    }

# Area-level provider results describe a whole neighbourhood or street and are
# preferred over individual shops when both match the user's words equally.
_AREA_TYPES = {"suburb", "district", "neighbourhood", "locality", "city", "quarter", "street", "postcode"}
_MAX_RESULTS = 6


@ttl_cache(seconds=24 * 60 * 60)
def _provider_search(query):
    provider = current_app.config.get("MAP_PROVIDER", "geoapify")
    if provider == "geoapify":
        rect = f"rect:{dhaka_scope.WEST},{dhaka_scope.SOUTH},{dhaka_scope.EAST},{dhaka_scope.NORTH}"
        centre = f"proximity:{(dhaka_scope.WEST + dhaka_scope.EAST) / 2:.5f},{(dhaka_scope.SOUTH + dhaka_scope.NORTH) / 2:.5f}"
        payload = _request_json(current_app.config["GEOAPIFY_GEOCODING_BASE_URL"] + "/search", {
            "text": query, "lang": current_app.config.get("GEOAPIFY_LANGUAGE", "en"),
            "limit": 12, "filter": rect, "bias": centre, "format": "json", "apiKey": _api_key(),
        })
        items = payload.get("results", []) if isinstance(payload, dict) else []
        normalize = _normalize_geocode_result
    elif provider == "local":
        payload = _request_json(current_app.config["LOCAL_GEOCODING_BASE_URL"] + "/search", {
            "q": query, "format": "jsonv2", "addressdetails": 1, "limit": 12, "countrycodes": "bd",
            "viewbox": f"{dhaka_scope.WEST},{dhaka_scope.NORTH},{dhaka_scope.EAST},{dhaka_scope.SOUTH}",
            "bounded": 1,
        })
        items = payload if isinstance(payload, list) else []
        normalize = _normalize_nominatim_result
    else:
        raise MappingProviderError("The selected mapping provider is not supported.")
    results = []
    for item in items:
        if isinstance(item, dict):
            normalized = normalize(item)
            if normalized:
                kind = item.get("result_type") or item.get("addresstype") or item.get("type")
                results.append([normalized, kind in _AREA_TYPES])
    return results


def geocode_address(text, limit=_MAX_RESULTS):
    """Dhaka place suggestions for ``text``, best match first.

    Curated areas ("Uttara Sector 1") come first, then provider results ranked
    by how many of the typed words they contain. If the provider fails but a
    curated place matched, those are still returned.
    """
    query = " ".join((text or "").split())
    if not query or len(query) > 200:
        raise ValueError("Enter an address between 1 and 200 characters.")
    limit = max(1, min(int(limit), _MAX_RESULTS))
    known = search_known_places(query, limit=3)
    try:
        provided = _provider_search(query)
    except MappingProviderError as exc:
        if known:
            current_app.logger.warning("Place search fell back to curated Dhaka places: %s", exc)
            return known[:limit]
        raise
    tokens = normalize_tokens(query)
    ranked = sorted(
        enumerate(provided),
        key=lambda row: (-match_score(tokens, normalize_tokens(row[1][0]["label"])), not row[1][1], row[0]),
    )
    results = list(known)
    for _, (place, _is_area) in ranked:
        if any(place["label"] == seen["label"] for seen in results):
            continue
        results.append(place)
    return results[:limit]

@ttl_cache(seconds=7 * 24 * 60 * 60)
def reverse_geocode(latitude, longitude):
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError("Map coordinates must be valid numbers.")
    try:
        latitude, longitude = float(latitude), float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError("Map coordinates must be valid numbers.") from exc
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError("Map coordinates must be finite numbers.")
    if not is_dhaka_point(latitude, longitude):
        raise ValueError("Choose a point inside the Dhaka service area.")
    provider = current_app.config.get("MAP_PROVIDER", "geoapify")
    if provider == "geoapify":
        payload = _request_json(current_app.config["GEOAPIFY_GEOCODING_BASE_URL"] + "/reverse", {
            "lat": f"{latitude:.7f}", "lon": f"{longitude:.7f}",
            "lang": current_app.config.get("GEOAPIFY_LANGUAGE", "en"), "limit": 1,
            "filter": "countrycode:bd", "format": "json", "apiKey": _api_key(),
        })
        items = payload.get("results", []) if isinstance(payload, dict) else []
        normalize = _normalize_geocode_result
    elif provider == "local":
        payload = _request_json(current_app.config["LOCAL_GEOCODING_BASE_URL"] + "/reverse", {
            "lat": f"{latitude:.7f}", "lon": f"{longitude:.7f}",
            "format": "jsonv2", "addressdetails": 1,
        })
        items = [payload] if isinstance(payload, dict) else []
        normalize = _normalize_nominatim_result
    else:
        raise MappingProviderError("The selected mapping provider is not supported.")
    for item in items:
        if isinstance(item, dict):
            normalized = normalize(item)
            if normalized:
                return normalized
    raise MappingProviderError("No Dhaka address was found at that map point.")


@ttl_cache(seconds=6 * 60 * 60)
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
        except (TypeError, ValueError) as exc:
            raise ValueError("Route coordinates must be valid numbers.") from exc
        if not math.isfinite(lat) or not math.isfinite(lon):
            raise ValueError("Route coordinates must be finite numbers.")
        if not is_dhaka_point(lat, lon):
            raise ValueError("All route points must be inside the Dhaka service area.")
        normalized.append((lat, lon))

    provider = current_app.config.get("MAP_PROVIDER", "geoapify")
    if provider == "geoapify":
        payload = _request_json(current_app.config["GEOAPIFY_ROUTING_BASE_URL"], {
            "waypoints": "|".join(f"{lat:.7f},{lon:.7f}" for lat, lon in normalized),
            "mode": mode, "intermediate_waypoint_mode": "pass_through",
            "format": "geojson", "apiKey": _api_key(),
        })
        features = payload.get("features") if isinstance(payload, dict) else None
        if not isinstance(features, list) or not features:
            raise MappingProviderError("No road route was found for these points.")
        feature = features[0]
        geometry = feature.get("geometry") if isinstance(feature, dict) else None
        if not isinstance(geometry, dict) or geometry.get("type") not in {"LineString", "MultiLineString"}:
            raise MappingProviderError("The mapping provider returned invalid route geometry.")
        properties = feature.get("properties", {})
        distance, duration = properties.get("distance"), properties.get("time")
    elif provider == "local":
        if mode != "drive":
            raise ValueError("The local OSRM adapter currently supports driving routes only.")
        path = ";".join(f"{lon:.7f},{lat:.7f}" for lat, lon in normalized)
        payload = _request_json(
            current_app.config["LOCAL_ROUTING_BASE_URL"] + f"/route/v1/driving/{path}",
            {"overview": "full", "geometries": "geojson", "steps": "false", "alternatives": "false"},
        )
        routes = payload.get("routes") if isinstance(payload, dict) else None
        if not isinstance(routes, list) or not routes:
            raise MappingProviderError("The local routing service found no road route.")
        route = routes[0]
        geometry = route.get("geometry")
        if not isinstance(geometry, dict) or geometry.get("type") not in {"LineString", "MultiLineString"}:
            raise MappingProviderError("The local routing service returned invalid route geometry.")
        distance, duration = route.get("distance"), route.get("duration")
    else:
        raise MappingProviderError("The selected mapping provider is not supported.")

    feature = {"type": "Feature", "geometry": geometry, "properties": {}}
    return {
        "type": "FeatureCollection",
        "features": [feature],
        "summary": {"distance_m": distance, "duration_s": duration, "provider": provider, "mode": mode},
    }
