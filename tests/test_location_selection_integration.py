import os
import re
import unittest
from unittest.mock import patch

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class CanonicalLocationIntegrationTests(unittest.TestCase):
    def test_address_and_map_point_are_saved_as_reusable_canonical_locations(self):
        email = "ci.location.owner@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({
            "TESTING": True,
            "SECRET_KEY": "ci-location-test-secret",
            "MAP_PROVIDER": "geoapify",
            "GEOAPIFY_API_KEY": "ci-fake-location-key",
        })

        with app.app_context():
            create_user("CI Location Owner", email, password)

        client = app.test_client()
        login_page = client.get("/auth/login")
        login_token = re.search(rb'name="csrf_token" value="([^"]+)"', login_page.data).group(1).decode()
        login = client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": email, "password": password},
        )
        self.assertEqual(login.status_code, 302)

        trip_page = client.get("/trips/new")
        csrf = re.search(rb'name="csrf_token" value="([^"]+)"', trip_page.data).group(1).decode()
        headers = {"X-CSRFToken": csrf, "Content-Type": "application/json"}

        outside_point = client.post("/api/map/locations", json={"lat": 23.7806, "lon": 90.60}, headers=headers)
        self.assertEqual(outside_point.status_code, 400)
        outside_route = client.post("/api/map/route", json={"waypoints": [
            {"lat": 23.7806, "lon": 90.4250}, {"lat": 23.7806, "lon": 90.60}
        ]}, headers=headers)
        self.assertEqual(outside_route.status_code, 400)

        address = {
            "label": "Natun Bazar, Dhaka, Bangladesh",
            "lat": 23.7806,
            "lon": 90.4250,
            "place_id": "ci-natun-bazar-place",
            "city": "Dhaka",
            "state": "Dhaka",
            "country": "Bangladesh",
        }
        with patch("app.mapping.geocode_address", return_value=[address]):
            first = client.post("/api/map/locations", json={"query": "Natun Bazar, Dhaka"}, headers=headers)
            second = client.post("/api/map/locations", json={"query": "Natun Bazar, Dhaka"}, headers=headers)

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)
        self.assertEqual(first.json["location_id"], second.json["location_id"])
        self.assertEqual(first.json["label"], address["label"])

        map_point = {
            "label": "Badda, Dhaka, Bangladesh",
            "lat": 23.7800,
            "lon": 90.4300,
            "place_id": "ci-badda-map-point",
            "city": "Dhaka",
            "state": "Dhaka",
            "country": "Bangladesh",
        }
        with patch("app.mapping.reverse_geocode", return_value=map_point):
            picked = client.post(
                "/api/map/locations",
                json={"lat": 23.7800, "lon": 90.4300},
                headers=headers,
            )
        self.assertEqual(picked.status_code, 201)
        self.assertNotEqual(picked.json["location_id"], first.json["location_id"])

        local_place = {
            "label": "Gulshan, Dhaka, Bangladesh",
            "lat": 23.7925,
            "lon": 90.4078,
            "place_id": "ci-local-gulshan-place",
            "city": "Dhaka",
            "state": "Dhaka",
            "country": "Bangladesh",
        }
        app.config["MAP_PROVIDER"] = "local"
        with patch("app.mapping.geocode_address", return_value=[local_place]):
            local_saved = client.post("/api/map/locations", json={"query": "Gulshan, Dhaka"}, headers=headers)
        self.assertEqual(local_saved.status_code, 201)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT display_name, latitude, longitude FROM locations WHERE location_id = %s",
                    (first.json["location_id"],),
                )
                saved = cursor.fetchone()
                cursor.execute(
                    "SELECT provider FROM locations WHERE location_id = %s",
                    (local_saved.json["location_id"],),
                )
                local_provider = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(saved["display_name"], address["label"])
        self.assertAlmostEqual(float(saved["latitude"]), 23.7806, places=5)
        self.assertAlmostEqual(float(saved["longitude"]), 90.4250, places=5)
        self.assertEqual(local_provider["provider"], "local")


if __name__ == "__main__":
    unittest.main()
