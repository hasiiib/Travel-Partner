"""Validated configuration for optional mapping providers.

Secrets are read from environment variables and are never logged or returned
from public application endpoints.
"""
import os


SUPPORTED_MAP_PROVIDERS = {"geoapify", "local"}


def load_mapping_config() -> dict:
    provider = os.getenv("MAP_PROVIDER", "geoapify").strip().lower()
    if provider not in SUPPORTED_MAP_PROVIDERS:
        raise ValueError(
            f"Unsupported MAP_PROVIDER {provider!r}; choose geoapify or local."
        )

    return {
        "MAP_PROVIDER": provider,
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
    }
