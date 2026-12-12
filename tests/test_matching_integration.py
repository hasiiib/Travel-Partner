from unittest.mock import patch
import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class RouteAwareMatchingIntegrationTests(unittest.TestCase):
    def test_candidate_destination_must_be_on_my_route_and_blocks_exclude_matches(self):
        owner_email = "ci.match.owner@example.test"
        candidate_email = "ci.match.candidate@example.test"
        bypass_email = "ci.match.bypass@example.test"
        local_owner_email = "ci.match.local-owner@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({
            "TESTING": True,
            "SECRET_KEY": "ci-match-test-secret",
            "MAP_PROVIDER": "geoapify",
            "GEOAPIFY_API_KEY": "ci-fake-route-key",
        })

        with app.app_context():
            create_user("CI Match Owner", owner_email, password)
            create_user("CI Match Candidate", candidate_email, password)
            create_user("CI Match Bypass", bypass_email, password)
            create_user("CI Match Local Owner", local_owner_email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                test_places = [
                    ("CI Match Dhaka", 23.7800, 90.4000),
                    ("CI Match Dhaka Nearby", 23.7805, 90.4000),
                    ("CI Match Badda", 23.7800, 90.4300),
                    ("CI Match Rampura", 23.7600, 90.4200),
                    ("CI Match Gulshan", 23.7900, 90.4100),
                    ("CI Match Tejgaon", 23.7700, 90.3900),
                ]
                for city, lat, lon in test_places:
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city, city + ", Dhaka, Bangladesh", lat, lon, "ci-match-" + city.lower().replace(" ","-")),
                    )
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s,%s,%s,%s,%s,%s)",
                    ("CI Match Dhaka", "CI Match Dhaka Nearby", "CI Match Badda", "CI Match Rampura", "CI Match Gulshan", "CI Match Tejgaon"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                cursor.execute("SELECT user_id, email FROM users WHERE email IN (%s, %s)", (owner_email, candidate_email))
                user_ids = {row["email"]: row["user_id"] for row in cursor.fetchall()}
                get_db().commit()
            finally:
                cursor.close()

        def login(email):
            client = app.test_client()
            page = client.get("/auth/login")
            token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
            response = client.post("/auth/login", data={"csrf_token": token, "email": email, "password": password})
            self.assertEqual(response.status_code, 302)
            return client

        def create_trip(client, origin, destination, departure, stop_1="", stop_2=""):
            page = client.get("/trips/new")
            token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
            response = client.post(
                "/trips/new",
                data={
                    "csrf_token": token,
                    "origin_location_id": str(origin),
                    "stop_1": str(stop_1) if stop_1 else "",
                    "stop_2": str(stop_2) if stop_2 else "",
                    "stop_3": "",
                    "destination_location_id": str(destination),
                    "departure_at": departure,
                    "seats_available": "2",
                    "notes": "CI route-match test",
                },
            )
            self.assertEqual(response.status_code, 302)
            return int(response.headers["Location"].rsplit("/", 1)[-1])

        owner_client = login(owner_email)
        candidate_client = login(candidate_email)
        bypass_client = login(bypass_email)
        local_owner_client = login(local_owner_email)

        def fake_route(waypoints, mode="drive"):
            return {
                "features": [{
                    "type": "Feature",
                    "geometry": {
                        "type": "LineString",
                        "coordinates": [[point["lon"], point["lat"]] for point in waypoints],
                    },
                    "properties": {},
                }],
                "summary": {"distance_m": 1000, "duration_s": 120},
            }

        with patch("app.trips.route_geojson", side_effect=fake_route):
            owner_trip_id = create_trip(
                owner_client,
                locations["CI Match Dhaka"],
                locations["CI Match Gulshan"],
                "2027-08-20T10:00",
                locations["CI Match Badda"],
                locations["CI Match Rampura"],
            )
            candidate_trip_id = create_trip(
                candidate_client,
                locations["CI Match Dhaka Nearby"],
                locations["CI Match Rampura"],
                "2027-08-20T10:30",
            )
            bypass_trip_id = create_trip(
                bypass_client,
                locations["CI Match Dhaka"],
                locations["CI Match Tejgaon"],
                "2027-08-20T10:45",
            )

        app.config["MAP_PROVIDER"] = "local"
        with patch("app.trips.route_geojson", side_effect=fake_route):
            local_trip_id = create_trip(
                local_owner_client,
                locations["CI Match Dhaka"],
                locations["CI Match Badda"],
                "2027-08-20T11:00",
            )

        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute(
                    "SELECT provider FROM trip_route_geometry WHERE trip_id = %s",
                    (local_trip_id,),
                )
                self.assertEqual(cursor.fetchone()[0], "local")
                cursor.execute(
                    "SELECT COUNT(*) FROM trip_route_geometry WHERE trip_id IN (%s, %s)",
                    (owner_trip_id, candidate_trip_id),
                )
                self.assertEqual(cursor.fetchone()[0], 2)
            finally:
                cursor.close()

        matches_url = f"/trips/{owner_trip_id}/matches"
        results = owner_client.get(matches_url)
        self.assertEqual(results.status_code, 200)
        self.assertIn(b"CI Match Candidate", results.data)
        self.assertIn(b"CI Match Rampura", results.data)
        self.assertIn(b'class="route-map match-route-map"', results.data)
        self.assertIn(b'data-candidate-route=', results.data)
        detail = owner_client.get(f"/trips/{owner_trip_id}")
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b'class="route-map trip-map"', detail.data)
        self.assertIn(b'data-route-geometry=', detail.data)
        self.assertIn(f"/trips/{candidate_trip_id}".encode(), results.data)
        self.assertNotIn(f"/trips/{bypass_trip_id}".encode(), results.data)

        browse = owner_client.get("/trips")
        self.assertEqual(browse.status_code, 200)
        self.assertIn(f"/trips/{candidate_trip_id}".encode(), browse.data)
        self.assertNotIn(f"/trips/{bypass_trip_id}".encode(), browse.data)

        denied = candidate_client.get(matches_url)
        self.assertEqual(denied.status_code, 404)

        with app.app_context():
            connection = get_db()
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "INSERT INTO user_blocks (blocker_user_id, blocked_user_id) VALUES (%s, %s)",
                    (user_ids[owner_email], user_ids[candidate_email]),
                )
                connection.commit()
            finally:
                cursor.close()

        blocked_results = owner_client.get(matches_url)
        self.assertNotIn(b"CI Match Candidate", blocked_results.data)

        with app.app_context():
            connection = get_db()
            cursor = connection.cursor()
            try:
                cursor.execute(
                    "DELETE FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s",
                    (user_ids[owner_email], user_ids[candidate_email]),
                )
                cursor.execute(
                    "INSERT INTO user_blocks (blocker_user_id, blocked_user_id) VALUES (%s, %s)",
                    (user_ids[candidate_email], user_ids[owner_email]),
                )
                connection.commit()
            finally:
                cursor.close()

        reverse_block_results = owner_client.get(matches_url)
        self.assertNotIn(b"CI Match Candidate", reverse_block_results.data)

        self.assertGreater(candidate_trip_id, 0)
