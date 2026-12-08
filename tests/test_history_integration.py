import os
import re
import unittest
from datetime import datetime, timedelta

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class TripHistoryLifecycleIntegrationTests(unittest.TestCase):
    def test_all_participants_confirm_bulk_history_delete_and_profile_anonymization(self):
        password = "Correct-Horse-Battery-9!"
        emails = [
            "ci.history.owner@example.test",
            "ci.history.passenger@example.test",
            "ci.history.deleted@example.test",
        ]
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-history-secret"})
        user_ids = []
        trip_id = None

        with app.app_context():
            for name, email in zip(("CI History Owner", "CI History Passenger", "CI History Deleted"), emails):
                user_ids.append(create_user(name, email, password).user_id)
            cursor = get_db().cursor(dictionary=True)
            try:
                for city, lat, lon in (
                    ("CI History Origin", 23.7806, 90.4250),
                    ("CI History Destination", 23.7610, 90.4200),
                ):
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city, city + ", Dhaka, Bangladesh", lat, lon, "ci-history-" + city.lower().replace(" ", "-")),
                    )
                cursor.execute(
                    "SELECT city,location_id FROM locations WHERE city IN (%s,%s)",
                    ("CI History Origin", "CI History Destination"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                cursor.execute(
                    """INSERT INTO trips
                       (owner_user_id,origin_location_id,destination_location_id,departure_at,seats_available,trip_status,vehicle_mode)
                       VALUES (%s,%s,%s,%s,0,'full','car')""",
                    (user_ids[0], locations["CI History Origin"], locations["CI History Destination"],
                     datetime.now() - timedelta(minutes=30)),
                )
                trip_id = cursor.lastrowid
                cursor.executemany(
                    "INSERT INTO trip_participants (trip_id,user_id,participant_role) VALUES (%s,%s,%s)",
                    [(trip_id, user_ids[0], "owner"), (trip_id, user_ids[1], "passenger"), (trip_id, user_ids[2], "passenger")],
                )
                cursor.executemany(
                    "INSERT INTO user_trip_history (user_id,trip_id) VALUES (%s,%s)",
                    [(user_id, trip_id) for user_id in user_ids],
                )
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

        def token(client, path):
            page = client.get(path)
            self.assertEqual(page.status_code, 200)
            found = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
            self.assertIsNotNone(found)
            return found.group(1).decode()

        owner = login(emails[0])
        passenger = login(emails[1])
        deleted = login(emails[2])
        deleted_other_session = login(emails[2])

        owner_confirm = owner.post(
            f"/history/{trip_id}/confirm",
            data={"csrf_token": token(owner, "/history")},
        )
        self.assertEqual(owner_confirm.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute("SELECT trip_status FROM trips WHERE trip_id=%s", (trip_id,))
                self.assertEqual(cursor.fetchone()["trip_status"], "full")
            finally:
                cursor.close()

        passenger_confirm = passenger.post(
            f"/history/{trip_id}/confirm",
            data={"csrf_token": token(passenger, "/history")},
        )
        self.assertEqual(passenger_confirm.status_code, 302)
        still_waiting = passenger.post(
            f"/history/{trip_id}/confirm",
            data={"csrf_token": token(passenger, "/history")},
        )
        self.assertEqual(still_waiting.status_code, 302)

        deleted_confirm = deleted.post(
            f"/history/{trip_id}/confirm",
            data={"csrf_token": token(deleted, "/history")},
        )
        self.assertEqual(deleted_confirm.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute("SELECT trip_status FROM trips WHERE trip_id=%s", (trip_id,))
                self.assertEqual(cursor.fetchone()["trip_status"], "completed")
            finally:
                cursor.close()

        profile_page = deleted.get("/profile")
        delete_token = re.search(rb'name="csrf_token" value="([^"]+)"', profile_page.data).group(1).decode()
        deleted_response = deleted.post(
            "/profile/delete",
            data={"csrf_token": delete_token, "password": password, "confirmation": "DELETE"},
        )
        self.assertEqual(deleted_response.status_code, 302)
        self.assertIn("/auth/login", deleted_response.headers["Location"])
        blocked_old_session = deleted_other_session.get("/history")
        self.assertEqual(blocked_old_session.status_code, 302)
        self.assertIn("/auth/login", blocked_old_session.headers["Location"])

        owner_history = owner.get("/history")
        self.assertEqual(owner_history.status_code, 200)
        self.assertIn(b"Deleted Profile", owner_history.data)
        self.assertIn(b"All participants confirmed", owner_history.data)

        owner_delete = owner.post(
            "/history/delete",
            data={"csrf_token": token(owner, "/history"), "trip_ids": str(trip_id)},
        )
        self.assertEqual(owner_delete.status_code, 302)
        passenger_history = passenger.get("/history")
        self.assertEqual(passenger_history.status_code, 200)
        self.assertIn(b"CI History Origin", passenger_history.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute("SELECT full_name,email,account_status FROM users WHERE user_id=%s", (user_ids[2],))
                deleted_account = cursor.fetchone()
                self.assertEqual(deleted_account["full_name"], "Deleted Profile")
                self.assertEqual(deleted_account["account_status"], "closed")
                self.assertTrue(deleted_account["email"].endswith("@deleted.invalid"))
                cursor.execute("SELECT COUNT(*) AS n FROM user_profiles WHERE user_id=%s", (user_ids[2],))
                self.assertEqual(cursor.fetchone()["n"], 0)
                cursor.execute("SELECT COUNT(*) AS n FROM user_trip_history WHERE user_id=%s AND trip_id=%s", (user_ids[0], trip_id))
                self.assertEqual(cursor.fetchone()["n"], 0)
                cursor.execute("SELECT COUNT(*) AS n FROM user_trip_history WHERE user_id=%s AND trip_id=%s", (user_ids[1], trip_id))
                self.assertEqual(cursor.fetchone()["n"], 1)
            finally:
                cursor.close()

        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("DELETE FROM trips WHERE trip_id=%s", (trip_id,))
                cursor.execute("DELETE FROM users WHERE user_id IN (%s,%s,%s)", tuple(user_ids))
                get_db().commit()
            finally:
                cursor.close()


if __name__ == "__main__":
    unittest.main()
