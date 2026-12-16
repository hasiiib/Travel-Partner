import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db
from app.trip_expiry_worker import expire_once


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
                test_places = [
                    ("CI Natun Bazar", 23.7806, 90.4250),
                    ("CI Badda", 23.7800, 90.4300),
                    ("CI Gulshan", 23.7925, 90.4078),
                    ("CI Rampura", 23.7610, 90.4200),
                ]
                for city, lat, lon in test_places:
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city, city + ", Dhaka, Bangladesh", lat, lon, "ci-trip-" + city.lower().replace(" ","-")),
                    )
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s,%s,%s,%s)",
                    ("CI Natun Bazar", "CI Badda", "CI Gulshan", "CI Rampura"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                get_db().commit()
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
        self.assertIn(b"Pin from map", new_trip_page.data)
        self.assertIn(b"Save selected place", new_trip_page.data)
        response = owner_client.post(
            "/trips/new",
            data={
                "csrf_token": token,
                "origin_location_id": str(locations["CI Natun Bazar"]),
                "stop_1": str(locations["CI Badda"]),
                "stop_2": str(locations["CI Gulshan"]),
                "stop_3": "",
                "destination_location_id": str(locations["CI Rampura"]),
                "departure_at": "2027-01-20T10:00",
                "seats_available": "2",
                "notes": "CI route-order test",
            },
        )
        self.assertEqual(response.status_code, 302, response.get_data(as_text=True))
        self.assertIn("/trips/", response.headers["Location"])

        detail = owner_client.get(response.headers["Location"])
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"CI Badda", detail.data)
        self.assertIn(b"CI Gulshan", detail.data)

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
        self.assertEqual([row["city"] for row in route], ["CI Natun Bazar", "CI Badda", "CI Gulshan", "CI Rampura"])
        trip_id = int(response.headers["Location"].rsplit("/", 1)[-1])

        # A traveler cannot create a second active trip; their personal trip
        # page exposes the existing trip and its seat/request state.
        blocked_create = owner_client.get("/trips/new")
        self.assertEqual(blocked_create.status_code, 302)
        self.assertEqual(blocked_create.headers["Location"], f"/trips/{trip_id}")
        my_trips = owner_client.get("/trips/mine")
        self.assertEqual(my_trips.status_code, 200)
        self.assertIn(b"CI Natun Bazar", my_trips.data)
        my_requests = owner_client.get("/requests")
        self.assertEqual(my_requests.status_code, 200)

        other_client = login(other_email)
        other_detail = other_client.get(f"/trips/{trip_id}")
        other_token = re.search(rb'name="csrf_token" value="([^"]+)"', other_detail.data).group(1).decode()
        denied = other_client.post(f"/trips/{trip_id}/cancel", data={"csrf_token": other_token})
        self.assertEqual(denied.status_code, 404)

        # Simulate the one-hour listing TTL without sleeping. The trip and
        # its participant/history rows must remain available after expiry.
        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute(
                    "UPDATE trips SET listing_active=1,active_until=DATE_SUB(CURRENT_TIMESTAMP, INTERVAL 1 MINUTE) WHERE trip_id=%s",
                    (trip_id,),
                )
                get_db().commit()
            finally:
                cursor.close()
        # Other fixtures may also be past their TTL; assert on this trip only.
        self.assertGreaterEqual(expire_once(), 1)
        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("SELECT listing_active FROM trips WHERE trip_id=%s", (trip_id,))
                self.assertEqual(cursor.fetchone()[0], 0)
            finally:
                cursor.close()
        expired_mine = owner_client.get("/trips/mine")
        self.assertIn(b"Expired", expired_mine.data)
        expired_detail = owner_client.get(f"/trips/{trip_id}")
        reactivate_token = re.search(rb'name="csrf_token" value="([^"]+)"', expired_detail.data).group(1).decode()
        reactivated = owner_client.post(
            f"/trips/{trip_id}/reactivate",
            data={"csrf_token": reactivate_token},
        )
        self.assertEqual(reactivated.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT listing_active,(active_until>CURRENT_TIMESTAMP) AS unexpired FROM trips WHERE trip_id=%s",
                    (trip_id,),
                )
                listing = cursor.fetchone()
                self.assertEqual(listing["listing_active"], 1)
                self.assertEqual(listing["unexpired"], 1)
            finally:
                cursor.close()

        owner_detail = owner_client.get(f"/trips/{trip_id}")
        owner_token = re.search(rb'name="csrf_token" value="([^"]+)"', owner_detail.data).group(1).decode()
        cancelled = owner_client.post(f"/trips/{trip_id}/cancel", data={"csrf_token": owner_token})
        self.assertEqual(cancelled.status_code, 302)
        final_detail = owner_client.get(f"/trips/{trip_id}")
        self.assertIn(b"cancelled", final_detail.data)
        deleted = owner_client.post(f"/trips/{trip_id}/delete", data={"csrf_token": owner_token})
        self.assertEqual(deleted.status_code, 302)
        self.assertEqual(deleted.headers["Location"], "/trips/mine")
        self.assertEqual(owner_client.get(f"/trips/{trip_id}").status_code, 404)
