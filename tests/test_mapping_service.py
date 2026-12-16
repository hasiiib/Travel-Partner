import http.client
import unittest
from unittest.mock import patch

from flask import Flask

from app import mapping_cache
from app.dhaka_places import normalize_tokens, search_known_places
from app.mapping_service import (
    MappingProviderError,
    _request_json,
    geocode_address,
    reverse_geocode,
    route_geojson,
)


class GeoapifyServiceTests(unittest.TestCase):
    def setUp(self):
        mapping_cache._CACHE.clear()
        self.app = Flask(__name__)
        self.app.config.update(
            MAP_PROVIDER="geoapify",
            GEOAPIFY_API_KEY="unit-test-secret",
            GEOAPIFY_GEOCODING_BASE_URL="https://api.geoapify.com/v1/geocode",
            GEOAPIFY_ROUTING_BASE_URL="https://api.geoapify.com/v1/routing",
            GEOAPIFY_LANGUAGE="en",
            LOCAL_GEOCODING_BASE_URL="http://nominatim:8080",
            LOCAL_ROUTING_BASE_URL="http://osrm:5000",
        )

    @patch("app.mapping_service._request_json")
    def test_geocode_returns_readable_label_and_coordinates(self, request_json):
        request_json.return_value = {
            "results": [
                {"formatted": "Road 7, Block C, Dhaka, Bangladesh", "lat": 23.7806, "lon": 90.4250, "place_id": "abc"},
                {"formatted": "Bad coordinate", "lat": 999, "lon": 1},
            ]
        }
        with self.app.app_context():
            result = geocode_address("  Road 7,  Block C ")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["label"], "Road 7, Block C, Dhaka, Bangladesh")
        self.assertEqual(result[0]["lat"], 23.7806)
        params = request_json.call_args.args[1]
        self.assertEqual(params["text"], "Road 7, Block C")
        self.assertTrue(params["filter"].startswith("rect:"))
        self.assertTrue(params["bias"].startswith("proximity:"))
        self.assertEqual(params["apiKey"], "unit-test-secret")

    @patch("app.mapping_service._request_json")
    def test_reverse_geocode_returns_canonical_place_metadata(self, request_json):
        request_json.return_value = {
            "results": [{
                "formatted": "Natun Bazar, Dhaka, Bangladesh",
                "lat": 23.7806,
                "lon": 90.4250,
                "place_id": "geo-place-1",
                "city": "Dhaka",
                "state": "Dhaka",
                "country": "Bangladesh",
            }]
        }
        with self.app.app_context():
            result = reverse_geocode(23.7806, 90.4250)
        self.assertEqual(result["label"], "Natun Bazar, Dhaka, Bangladesh")
        self.assertEqual(result["place_id"], "geo-place-1")
        self.assertEqual(request_json.call_args.args[1]["filter"], "countrycode:bd")

    def test_reverse_geocode_rejects_points_outside_bangladesh(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                reverse_geocode(51.5, -0.12)

    def test_geocode_rejects_empty_or_overlong_query(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                geocode_address(" ")
            with self.assertRaises(ValueError):
                geocode_address("x" * 201)

    @patch("app.mapping_service._request_json")
    def test_route_uses_ordered_lat_lon_and_geojson(self, request_json):
        request_json.return_value = {
            "features": [{
                "type": "Feature",
                "geometry": {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]},
                "properties": {"distance": 1200, "time": 240},
            }]
        }
        points = [{"lat": 23.7, "lon": 90.4}, {"lat": 23.8, "lon": 90.5}]
        with self.app.app_context():
            result = route_geojson(points)
        params = request_json.call_args.args[1]
        self.assertEqual(params["waypoints"], "23.7000000,90.4000000|23.8000000,90.5000000")
        self.assertEqual(params["intermediate_waypoint_mode"], "pass_through")
        self.assertEqual(result["summary"]["distance_m"], 1200)

    def test_route_rejects_bad_coordinates_and_unsupported_modes(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                route_geojson([{"lat": 91, "lon": 90}, {"lat": 23, "lon": 90}])
            with self.assertRaises(ValueError):
                route_geojson([{"lat": 23, "lon": 90}, {"lat": 24, "lon": 91}], "transit")

    @patch("app.mapping_service._request_json")
    def test_missing_key_is_reported_without_calling_provider(self, request_json):
        self.app.config["GEOAPIFY_API_KEY"] = ""
        with self.app.app_context():
            with self.assertRaises(MappingProviderError):
                geocode_address("Road 7, Block C")
        request_json.assert_not_called()


    @patch("app.mapping_service._request_json")
    def test_local_nominatim_search_normalizes_place_results(self, request_json):
        self.app.config["MAP_PROVIDER"] = "local"
        request_json.return_value = [{
            "place_id": 12345,
            "lat": "23.7806",
            "lon": "90.4250",
            "display_name": "Road 7, Block C, Dhaka, Bangladesh",
            "address": {"city": "Dhaka", "state": "Dhaka", "country": "Bangladesh"},
        }]
        with self.app.app_context():
            result = geocode_address("Road 7 Block C")
        self.assertEqual(result[0]["label"], "Road 7, Block C, Dhaka, Bangladesh")
        self.assertEqual(result[0]["place_id"], "12345")
        self.assertEqual(request_json.call_args.args[0], "http://nominatim:8080/search")
        self.assertEqual(request_json.call_args.args[1]["countrycodes"], "bd")
        self.assertNotIn("apiKey", request_json.call_args.args[1])

    @patch("app.mapping_service._request_json")
    def test_local_nominatim_reverse_geocoding(self, request_json):
        self.app.config["MAP_PROVIDER"] = "local"
        request_json.return_value = {
            "place_id": 54321,
            "lat": "23.7800",
            "lon": "90.4300",
            "display_name": "Badda, Dhaka, Bangladesh",
            "address": {"suburb": "Badda", "city": "Dhaka", "state": "Dhaka", "country": "Bangladesh"},
        }
        with self.app.app_context():
            result = reverse_geocode(23.7800, 90.4300)
        self.assertEqual(result["label"], "Badda, Dhaka, Bangladesh")
        self.assertEqual(result["place_id"], "54321")
        self.assertEqual(request_json.call_args.args[0], "http://nominatim:8080/reverse")

    @patch("app.mapping_service._request_json")
    def test_local_osrm_route_returns_geojson_and_distance(self, request_json):
        self.app.config["MAP_PROVIDER"] = "local"
        request_json.return_value = {
            "code": "Ok",
            "routes": [{
                "geometry": {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]},
                "distance": 1234.5,
                "duration": 321.0,
            }],
        }
        with self.app.app_context():
            result = route_geojson([{"lat": 23.7, "lon": 90.4}, {"lat": 23.8, "lon": 90.5}])
        self.assertEqual(result["summary"]["provider"], "local")
        self.assertEqual(result["summary"]["distance_m"], 1234.5)
        self.assertIn("/route/v1/driving/90.4000000,23.7000000;90.5000000,23.8000000", request_json.call_args.args[0])

    def test_dropped_connections_become_safe_provider_errors(self):
        for failure in (ConnectionResetError(), http.client.RemoteDisconnected("closed")):
            with self.subTest(failure=type(failure).__name__), self.app.app_context():
                with patch("app.mapping_service.urlopen", side_effect=failure):
                    with self.assertRaises(MappingProviderError) as raised:
                        _request_json("https://api.geoapify.com/v1/geocode/search", {"apiKey": "unit-test-secret"})
                self.assertNotIn("unit-test-secret", str(raised.exception))

    def test_local_osrm_rejects_non_driving_profiles(self):
        self.app.config["MAP_PROVIDER"] = "local"
        with self.app.app_context():
            with self.assertRaises(ValueError):
                route_geojson([{"lat": 23.7, "lon": 90.4}, {"lat": 23.8, "lon": 90.5}], "walk")

    def test_route_rejects_points_outside_bangladesh(self):
        with self.app.app_context():
            with self.assertRaises(ValueError):
                route_geojson([{"lat": 51.5, "lon": -0.12}, {"lat": 23.7, "lon": 90.4}])

class DhakaPlaceSearchTests(unittest.TestCase):
    def setUp(self):
        mapping_cache._CACHE.clear()
        self.app = Flask(__name__)
        self.app.config.update(
            MAP_PROVIDER="geoapify", GEOAPIFY_API_KEY="unit-test-secret", GEOAPIFY_LANGUAGE="en",
            GEOAPIFY_GEOCODING_BASE_URL="https://api.geoapify.com/v1/geocode",
        )

    def test_numbered_sector_matches_exactly_not_its_tens(self):
        labels = [p["label"] for p in search_known_places("Uttara sector 1")]
        self.assertEqual(labels[0], "Sector 1, Uttara, Dhaka")
        self.assertNotIn("Sector 10, Uttara, Dhaka", labels)
        for spelling in ("uttara sec-01", "Sector1 Uttara", "উত্তরা সেক্টর ১", "uttara 1"):
            self.assertEqual(search_known_places(spelling)[0]["label"], "Sector 1, Uttara, Dhaka", spelling)

    def test_aliases_and_typing_prefixes(self):
        self.assertEqual(search_known_places("uiu")[0]["label"], "United International University, Dhaka")
        self.assertEqual(search_known_places("mirpur 10")[0]["label"], "Mirpur 10, Dhaka")
        self.assertEqual(search_known_places("Banan")[0]["label"], "Banani, Dhaka")
        self.assertEqual(search_known_places("zzzz qqq"), [])
        self.assertEqual(normalize_tokens("Sec-07, Dhaka"), ["sector", "7"])

    @patch("app.mapping_service._request_json")
    def test_curated_area_first_then_best_matching_provider_results(self, request_json):
        request_json.return_value = {"results": [
            {"formatted": "Uttara Center, Avenue 2, Diabari", "lat": 23.8597, "lon": 90.3652, "place_id": "far", "result_type": "amenity"},
            {"formatted": "Road 15 Sector 1, Uttara", "lat": 23.8608, "lon": 90.3986, "place_id": "road", "result_type": "street"},
            {"formatted": "Sector 10 Park, Uttara", "lat": 23.8823, "lon": 90.3894, "place_id": "ten", "result_type": "amenity"},
        ]}
        with self.app.app_context():
            result = geocode_address("Uttara sector 1")
        self.assertEqual(result[0]["place_id"], "dhaka-area:sector-1-uttara")
        self.assertEqual(result[1]["place_id"], "road")
        self.assertEqual({r["place_id"] for r in result[2:]}, {"far", "ten"})

    @patch("app.mapping_service._request_json", side_effect=MappingProviderError("down"))
    def test_curated_places_survive_provider_outage_without_being_cached(self, request_json):
        with self.app.app_context():
            self.assertEqual(geocode_address("Gulshan 2")[0]["label"], "Gulshan 2, Dhaka")
            with self.assertRaises(MappingProviderError):
                geocode_address("Road 7 Block C")
        self.assertEqual(mapping_cache._CACHE, {})


if __name__ == "__main__":
    unittest.main()
