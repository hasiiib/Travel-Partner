"""Validated configuration for optional mapping providers.

Secrets are read from environment variables and are never logged or returned
from public application endpoints.
"""
import math
import os


SUPPORTED_MAP_PROVIDERS = {"geoapify", "local"}


def load_mapping_config() -> dict:
    provider = os.getenv("MAP_PROVIDER", "geoapify").strip().lower()
    if provider not in SUPPORTED_MAP_PROVIDERS:
        raise ValueError(
            f"Unsupported MAP_PROVIDER {provider!r}; choose geoapify or local."
        )

    try:
        corridor_m = float(os.getenv("ROUTE_MATCH_CORRIDOR_M", "250"))
    except ValueError as exc:
        raise ValueError("ROUTE_MATCH_CORRIDOR_M must be a positive finite number.") from exc
    if not math.isfinite(corridor_m) or corridor_m <= 0:
        raise ValueError("ROUTE_MATCH_CORRIDOR_M must be a positive finite number.")

    return {
        "MAP_PROVIDER": provider,
        "ROUTE_MATCH_CORRIDOR_M": corridor_m,
        "GEOAPIFY_API_KEY": os.getenv("GEOAPIFY_API_KEY", "").strip(),
        "GEOAPIFY_GEOCODING_BASE_URL": os.getenv(
            "GEOAPIFY_GEOCODING_BASE_URL",
            "https://api.geoapify.com/v1/geocode",
        ).rstrip("/"),
        "GEOAPIFY_ROUTING_BASE_URL": os.getenv(
            "GEOAPIFY_ROUTING_BASE_URL",
            "https://api.geoapify.com/v1/routing",
        ).rstrip("/"),
        "GEOAPIFY_LANGUAGE": os.getenv("GEOAPIFY_LANGUAGE", "en").strip() or "en",
        "LOCAL_GEOCODING_BASE_URL": os.getenv(
            "LOCAL_GEOCODING_BASE_URL", "http://nominatim:8080"
        ).rstrip("/"),
        "LOCAL_ROUTING_BASE_URL": os.getenv(
            "LOCAL_ROUTING_BASE_URL", "http://osrm:5000"
        ).rstrip("/"),
        "LOCAL_NOMINATIM_USER_AGENT": os.getenv(
            "LOCAL_NOMINATIM_USER_AGENT", "TravelCompanion/1.0 (self-hosted offline instance)"
        ).strip(),
        "MAP_TILE_URL": os.getenv(
            "MAP_TILE_URL", "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        ).strip(),
        "MAP_TILE_ATTRIBUTION": os.getenv(
            "MAP_TILE_ATTRIBUTION", "&copy; OpenStreetMap contributors"
        ).strip(),
    }
