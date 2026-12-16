import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class AccountLifecycleIntegrationTests(unittest.TestCase):
    password = "Correct-Horse-Battery-9!"

    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "ci-account-lifecycle-secret"})

    def test_database_session_uses_dhaka_time(self):
        with self.app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("SELECT @@session.time_zone")
                self.assertEqual(cursor.fetchone()[0], "+06:00")
            finally:
                cursor.close()

    def test_owner_account_deletion_releases_and_notifies_confirmed_passengers(self):
        emails = ("ci.lifecycle.owner@example.test", "ci.lifecycle.passenger@example.test")
        with self.app.app_context():
            owner_id = create_user("CI Lifecycle Owner", emails[0], self.password).user_id
            passenger_id = create_user("CI Lifecycle Passenger", emails[1], self.password).user_id
            connection = get_db()
            cursor = connection.cursor(dictionary=True)
            try:
                for city, lat, lon in (
                    ("CI Lifecycle Origin", 23.7806, 90.4250),
                    ("CI Lifecycle Destination", 23.7610, 90.4200),
                ):
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city, city + ", Dhaka", lat, lon, "ci-lifecycle-" + city.lower().replace(" ", "-")),
                    )
                cursor.execute(
                    "SELECT city,location_id FROM locations WHERE city IN (%s,%s)",
                    ("CI Lifecycle Origin", "CI Lifecycle Destination"),
                )
                locations = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                cursor.execute(
                    """INSERT INTO trips
                       (owner_user_id,origin_location_id,destination_location_id,departure_at,
                        seats_available,trip_status,vehicle_mode,listing_active,active_until)
                       VALUES (%s,%s,%s,CURRENT_TIMESTAMP + INTERVAL 1 DAY,1,'open','car',1,
                               CURRENT_TIMESTAMP + INTERVAL 1 HOUR)""",
                    (owner_id, locations["CI Lifecycle Origin"], locations["CI Lifecycle Destination"]),
                )
                trip_id = cursor.lastrowid
                cursor.executemany(
                    "INSERT INTO trip_participants (trip_id,user_id,participant_role) VALUES (%s,%s,%s)",
                    [(trip_id, owner_id, "owner"), (trip_id, passenger_id, "passenger")],
                )
                cursor.execute(
                    "INSERT INTO connection_requests (trip_id,requester_user_id,request_status,responded_at) "
                    "VALUES (%s,%s,'accepted',CURRENT_TIMESTAMP)",
                    (trip_id, passenger_id),
                )
                connection.commit()
            finally:
                cursor.close()

        client = self.app.test_client()
        page = client.get("/auth/login")
        csrf = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
        response = client.post("/auth/login", data={"csrf_token": csrf, "email": emails[0], "password": self.password})
        self.assertEqual(response.status_code, 302)
        page = client.get("/profile")
        csrf = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()
        response = client.post(
            "/profile/delete",
            data={"csrf_token": csrf, "password": self.password, "confirmation": "DELETE"},
        )
        self.assertEqual(response.status_code, 302)

        with self.app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute("SELECT trip_status,listing_active,seats_available FROM trips WHERE trip_id=%s", (trip_id,))
                trip = cursor.fetchone()
                self.assertEqual(trip["trip_status"], "cancelled")
                self.assertEqual(trip["listing_active"], 0)
                self.assertEqual(trip["seats_available"], 0)
                cursor.execute(
                    "SELECT participant_status FROM trip_participants WHERE trip_id=%s AND user_id=%s",
                    (trip_id, passenger_id),
                )
                self.assertEqual(cursor.fetchone()["participant_status"], "withdrawn")
                cursor.execute(
                    "SELECT request_status FROM connection_requests WHERE trip_id=%s AND requester_user_id=%s",
                    (trip_id, passenger_id),
                )
                self.assertEqual(cursor.fetchone()["request_status"], "cancelled")
                cursor.execute(
                    "SELECT COUNT(*) AS n FROM user_notifications "
                    "WHERE user_id=%s AND trip_id=%s AND notification_type='trip_cancelled'",
                    (passenger_id, trip_id),
                )
                self.assertEqual(cursor.fetchone()["n"], 1)
            finally:
                cursor.close()

        # The MySQL CI job performs fixture cleanup with its administrative connection.


if __name__ == "__main__":
    unittest.main()
