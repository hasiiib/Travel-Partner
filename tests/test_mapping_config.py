import unittest
from unittest.mock import patch

from app.mapping_config import load_mapping_config


class MappingConfigTests(unittest.TestCase):
    def test_geoapify_defaults_do_not_require_a_key_at_startup(self):
        with patch.dict("os.environ", {}, clear=True):
            config = load_mapping_config()

        self.assertEqual(config["MAP_PROVIDER"], "geoapify")
        self.assertEqual(config["GEOAPIFY_API_KEY"], "")
        self.assertEqual(config["ROUTE_MATCH_CORRIDOR_M"], 250.0)
        self.assertEqual(
            config["GEOAPIFY_GEOCODING_BASE_URL"],
            "https://api.geoapify.com/v1/geocode",
        )

    def test_reads_key_and_normalizes_base_urls(self):
        values = {
            "MAP_PROVIDER": " GEOAPIFY ",
            "GEOAPIFY_API_KEY": "test-secret",
            "GEOAPIFY_GEOCODING_BASE_URL": "https://example.test/geocode/",
            "GEOAPIFY_ROUTING_BASE_URL": "https://example.test/route/",
            "GEOAPIFY_LANGUAGE": "bn",
        }
        with patch.dict("os.environ", values, clear=True):
            config = load_mapping_config()

        self.assertEqual(config["GEOAPIFY_API_KEY"], "test-secret")
        self.assertEqual(config["GEOAPIFY_GEOCODING_BASE_URL"], "https://example.test/geocode")
        self.assertEqual(config["GEOAPIFY_ROUTING_BASE_URL"], "https://example.test/route")
        self.assertEqual(config["GEOAPIFY_LANGUAGE"], "bn")

    def test_rejects_unknown_provider_instead_of_silent_fallback(self):
        with patch.dict("os.environ", {"MAP_PROVIDER": "unknown"}, clear=True):
            with self.assertRaises(ValueError):
                load_mapping_config()

    def test_local_provider_can_be_selected_explicitly(self):
        with patch.dict("os.environ", {"MAP_PROVIDER": "local"}, clear=True):
            self.assertEqual(load_mapping_config()["MAP_PROVIDER"], "local")

    def test_route_match_corridor_can_be_configured(self):
        with patch.dict("os.environ", {"ROUTE_MATCH_CORRIDOR_M": "120"}, clear=True):
            self.assertEqual(load_mapping_config()["ROUTE_MATCH_CORRIDOR_M"], 120.0)

    def test_rejects_invalid_route_match_corridor(self):
        for value in ("0", "-1", "nan", "infinity", "invalid"):
            with self.subTest(value=value), patch.dict(
                "os.environ", {"ROUTE_MATCH_CORRIDOR_M": value}, clear=True
            ):
                with self.assertRaises(ValueError):
                    load_mapping_config()


    def test_local_provider_uses_internal_service_defaults_without_api_key(self):
        with patch.dict("os.environ", {"MAP_PROVIDER": "local"}, clear=True):
            config = load_mapping_config()
        self.assertEqual(config["MAP_PROVIDER"], "local")
        self.assertEqual(config["GEOAPIFY_API_KEY"], "")
        self.assertEqual(config["LOCAL_GEOCODING_BASE_URL"], "http://nominatim:8080")
        self.assertEqual(config["LOCAL_ROUTING_BASE_URL"], "http://osrm:5000")

if __name__ == "__main__":
    unittest.main()
