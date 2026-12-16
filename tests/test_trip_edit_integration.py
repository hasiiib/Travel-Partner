import json
import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class TripEditMySQLIntegrationTests(unittest.TestCase):
    def test_owner_edits_trip_until_acceptance_and_cancellation_closes_accepted_requests(self):
        owner_email = "ci.trip.edit.owner@example.test"
        requester_email = "ci.trip.edit.requester@example.test"
        other_email = "ci.trip.edit.other@example.test"
        second_owner_email = "ci.trip.edit.owner2@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-trip-edit-test-secret"})

        with app.app_context():
            for name, email in (
                ("CI Trip Edit Owner", owner_email),
                ("CI Trip Edit Requester", requester_email),
                ("CI Trip Edit Other", other_email),
                ("CI Trip Edit Owner Two", second_owner_email),
            ):
                create_user(name, email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                test_places = [
                    ("CI Trip Edit Dhaka", 23.7800, 90.4000),
                    ("CI Trip Edit Badda", 23.7800, 90.4300),
                ]
                for city, lat, lon in test_places:
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city,city + ", Dhaka, Bangladesh",lat,lon,"ci-trip-edit-" + city.lower().replace(" ","-")),
                    )
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s,%s)",
                    ("CI Trip Edit Dhaka", "CI Trip Edit Badda"),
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

        def token(client, path):
            page = client.get(path)
            match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
            self.assertIsNotNone(match, f"No CSRF form at {path}; status={page.status_code}")
            return match.group(1).decode()

        def create_trip(client, note, seats, own_vehicle=False):
            response = client.post(
                "/trips/new",
                data={
                    "csrf_token": token(client, "/trips/new"),
                    "origin_location_id": str(locations["CI Trip Edit Dhaka"]),
                    "destination_location_id": str(locations["CI Trip Edit Badda"]),
                    "stop_1": "",
                    "stop_2": "",
                    "stop_3": "",
                    "departure_at": "2027-10-20T10:00",
                    "seats_available": str(seats),
                    "notes": note,
                    "offering_own_vehicle": "yes" if own_vehicle else "",
                },
            )
            self.assertEqual(response.status_code, 302)
            trip_id = int(response.headers["Location"].rsplit("/", 1)[-1])
            with app.app_context():
                cursor = get_db().cursor()
                try:
                    geometry = {"type":"LineString","coordinates":[[90.4000,23.7800],[90.4300,23.7800]]}
                    cursor.execute(
                        "INSERT INTO trip_route_geometry (trip_id,provider,profile,geometry_json) VALUES (%s,'test','drive',%s)",
                        (trip_id,json.dumps(geometry)),
                    )
                    get_db().commit()
                finally:
                    cursor.close()
            return trip_id

        owner = login(owner_email)
        requester = login(requester_email)
        other = login(other_email)
        second_owner = login(second_owner_email)

        create_trip(requester, "Requester active route", 2)  # gives the requester an active route
        editable_trip = create_trip(owner, "Before edit", 2)
        sent = requester.post(
            f"/requests/trips/{editable_trip}",
            data={"csrf_token": token(requester, f"/trips/{editable_trip}"), "message": "Please join"},
        )
        self.assertEqual(sent.status_code, 302)

        self.assertEqual(owner.get(f"/trips/{editable_trip}/edit").status_code, 200)
        self.assertEqual(other.get(f"/trips/{editable_trip}/edit").status_code, 404)
        edited = owner.post(
            f"/trips/{editable_trip}/edit",
            data={
                "csrf_token": token(owner, f"/trips/{editable_trip}/edit"),
                "departure_at": "2027-10-21T11:30",
                "seats_available": "0",
                "notes": "Updated before any companion accepted",
            },
        )
        self.assertEqual(edited.status_code, 302)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT departure_at, seats_available, trip_status, notes FROM trips WHERE trip_id = %s",
                    (editable_trip,),
                )
                updated_trip = cursor.fetchone()
                cursor.execute(
                    "SELECT request_status FROM connection_requests WHERE trip_id = %s",
                    (editable_trip,),
                )
                pending_state = cursor.fetchone()["request_status"]
            finally:
                cursor.close()
        self.assertEqual(updated_trip["seats_available"], 0)
        self.assertEqual(updated_trip["trip_status"], "full")
        self.assertEqual(updated_trip["notes"], "Updated before any companion accepted")
        self.assertEqual(pending_state, "cancelled")
        self.assertEqual(owner.get(f"/trips/{editable_trip}/edit").status_code, 200)

        committed_trip = create_trip(second_owner, "Accepted companion locks edits", 2, own_vehicle=True)
        sent = requester.post(
            f"/requests/trips/{committed_trip}",
            data={"csrf_token": token(requester, f"/trips/{committed_trip}"), "message": ""},
        )
        self.assertEqual(sent.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_id FROM connection_requests WHERE trip_id = %s",
                    (committed_trip,),
                )
                request_id = cursor.fetchone()["request_id"]
            finally:
                cursor.close()
        accepted = second_owner.post(
            f"/requests/{request_id}/accept",
            data={"csrf_token": token(second_owner, "/requests")},
        )
        self.assertEqual(accepted.status_code, 302)
        self.assertEqual(second_owner.get(f"/trips/{committed_trip}/edit").status_code, 409)

        cancelled = second_owner.post(
            f"/trips/{committed_trip}/cancel",
            data={"csrf_token": token(second_owner, f"/trips/{committed_trip}")},
        )
        self.assertEqual(cancelled.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_status FROM connection_requests WHERE request_id = %s",
                    (request_id,),
                )
                final_status = cursor.fetchone()["request_status"]
            finally:
                cursor.close()
        self.assertEqual(final_status, "cancelled")
