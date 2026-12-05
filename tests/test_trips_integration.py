import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class TripManagementMySQLIntegrationTests(unittest.TestCase):
    def test_create_ordered_route_and_enforce_owner_only_cancellation(self):
        owner_email = "ci.trip.owner@example.test"
        other_email = "ci.trip.other@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-trip-test-secret"})

        with app.app_context():
            create_user("CI Trip Owner", owner_email, password)
            create_user("CI Trip Other", other_email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s, %s, %s, %s)",
                    ("Dhaka", "Chattogram", "Cumilla", "Cox's Bazar"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
            finally:
                cursor.close()

        def login(email):
            client = app.test_client()
            page = client.get("/auth/login")
            token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
            response = client.post(
                "/auth/login",
                data={"csrf_token": token, "email": email, "password": password},
            )
            self.assertEqual(response.status_code, 302)
            return client

        owner_client = login(owner_email)
        new_trip_page = owner_client.get("/trips/new")
        token = re.search(rb'name="csrf_token" value="([^"]+)"', new_trip_page.data).group(1).decode()
        response = owner_client.post(
            "/trips/new",
            data={
                "csrf_token": token,
                "origin_location_id": str(locations["Dhaka"]),
                "stop_1": str(locations["Chattogram"]),
                "stop_2": str(locations["Cumilla"]),
                "stop_3": "",
                "destination_location_id": str(locations["Cox's Bazar"]),
                "departure_at": "2027-01-20T10:00",
                "seats_available": "2",
                "notes": "CI route-order test",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertIn("/trips/", response.headers["Location"])

        detail = owner_client.get(response.headers["Location"])
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Chattogram", detail.data)
        self.assertIn(b"Cumilla", detail.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    """
                    SELECT ts.stop_order, ts.stop_type, l.city
                    FROM trip_stops AS ts
                    JOIN locations AS l ON l.location_id = ts.location_id
                    JOIN trips AS t ON t.trip_id = ts.trip_id
                    WHERE t.owner_user_id = (SELECT user_id FROM users WHERE email = %s)
                      AND t.notes = %s
                    ORDER BY ts.stop_order
                    """,
                    (owner_email, "CI route-order test"),
                )
                route = cursor.fetchall()
            finally:
                cursor.close()
        self.assertEqual([row["city"] for row in route], ["Dhaka", "Chattogram", "Cumilla", "Cox's Bazar"])
        trip_id = int(response.headers["Location"].rsplit("/", 1)[-1])

        other_client = login(other_email)
        other_detail = other_client.get(f"/trips/{trip_id}")
        other_token = re.search(rb'name="csrf_token" value="([^"]+)"', other_detail.data).group(1).decode()
        denied = other_client.post(f"/trips/{trip_id}/cancel", data={"csrf_token": other_token})
        self.assertEqual(denied.status_code, 404)

        owner_detail = owner_client.get(f"/trips/{trip_id}")
        owner_token = re.search(rb'name="csrf_token" value="([^"]+)"', owner_detail.data).group(1).decode()
        cancelled = owner_client.post(f"/trips/{trip_id}/cancel", data={"csrf_token": owner_token})
        self.assertEqual(cancelled.status_code, 302)
        final_detail = owner_client.get(f"/trips/{trip_id}")
        self.assertIn(b"cancelled", final_detail.data)
