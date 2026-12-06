import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class BlockManagementMySQLIntegrationTests(unittest.TestCase):
    def test_block_prevents_requests_and_unblock_restores_access(self):
        owner_email = "ci.block.owner@example.test"
        blocker_email = "ci.block.user@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-block-test-secret"})

        with app.app_context():
            create_user("CI Blocked Trip Owner", owner_email, password)
            create_user("CI Blocking Traveler", blocker_email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                test_places = [
                    ("CI Block Dhaka", 23.7800, 90.4000),
                    ("CI Block Badda", 23.7800, 90.4300),
                ]
                for city, lat, lon in test_places:
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city,city + ", Dhaka, Bangladesh",lat,lon,"ci-block-" + city.lower().replace(" ","-")),
                    )
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s,%s)",
                    ("CI Block Dhaka", "CI Block Badda"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                cursor.execute(
                    "SELECT user_id, email FROM users WHERE email IN (%s, %s)",
                    (owner_email, blocker_email),
                )
                user_ids = {row["email"]: row["user_id"] for row in cursor.fetchall()}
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

        def csrf(client, path):
            page = client.get(path)
            self.assertEqual(page.status_code, 200)
            match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
            self.assertIsNotNone(match)
            return match.group(1).decode()

        owner = login(owner_email)
        blocker = login(blocker_email)
        new_trip_token = csrf(owner, "/trips/new")
        created = owner.post(
            "/trips/new",
            data={
                "csrf_token": new_trip_token,
                "origin_location_id": str(locations["CI Block Dhaka"]),
                "destination_location_id": str(locations["CI Block Badda"]),
                "stop_1": "",
                "stop_2": "",
                "stop_3": "",
                "departure_at": "2027-10-20T10:00",
                "seats_available": "2",
                "notes": "CI block workflow",
            },
        )
        self.assertEqual(created.status_code, 302)
        trip_id = int(created.headers["Location"].rsplit("/", 1)[-1])

        detail_path = f"/trips/{trip_id}"
        block_token = csrf(blocker, detail_path)
        blocked = blocker.post(
            f"/blocks/{user_ids[owner_email]}/block",
            data={"csrf_token": block_token, "trip_id": str(trip_id), "reason": "CI privacy test"},
        )
        self.assertEqual(blocked.status_code, 302)
        self.assertIn(detail_path, blocked.headers["Location"])

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT reason FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s",
                    (user_ids[blocker_email], user_ids[owner_email]),
                )
                block_row = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(block_row["reason"], "CI privacy test")

        blocked_detail = blocker.get(detail_path)
        self.assertIn(b"Unblock CI Blocked Trip Owner", blocked_detail.data)
        denied_request = blocker.post(
            f"/requests/trips/{trip_id}",
            data={"csrf_token": csrf(blocker, detail_path), "message": "This should be blocked"},
        )
        self.assertEqual(denied_request.status_code, 404)

        block_list = blocker.get("/blocks")
        self.assertEqual(block_list.status_code, 200)
        self.assertIn(b"CI Blocked Trip Owner", block_list.data)
        unblocked = blocker.post(
            f"/blocks/{user_ids[owner_email]}/unblock",
            data={"csrf_token": csrf(blocker, "/blocks")},
        )
        self.assertEqual(unblocked.status_code, 302)

        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute(
                    "SELECT COUNT(*) FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s",
                    (user_ids[blocker_email], user_ids[owner_email]),
                )
                self.assertEqual(cursor.fetchone()[0], 0)
            finally:
                cursor.close()

        self_block = blocker.post(
            f"/blocks/{user_ids[blocker_email]}/block",
            data={"csrf_token": csrf(blocker, detail_path), "trip_id": str(trip_id)},
        )
        self.assertEqual(self_block.status_code, 404)
