import json
import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class ConnectionRequestMySQLIntegrationTests(unittest.TestCase):
    def test_requester_owner_and_trip_state_transitions(self):
        owner_email = "ci.request.owner@example.test"
        requester_email = "ci.request.sender@example.test"
        other_email = "ci.request.other@example.test"
        owner_two_email = "ci.request.owner2@example.test"
        owner_three_email = "ci.request.owner3@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-request-test-secret"})

        with app.app_context():
            for name, email in (
                ("CI Request Owner", owner_email),
                ("CI Request Sender", requester_email),
                ("CI Request Other", other_email),
                ("CI Request Owner Two", owner_two_email),
                ("CI Request Owner Three", owner_three_email),
            ):
                create_user(name, email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                test_places = [
                    ("CI Connection Dhaka", 23.7800, 90.4000),
                    ("CI Connection Badda", 23.7800, 90.4300),
                ]
                for city, lat, lon in test_places:
                    cursor.execute(
                        """INSERT INTO locations
                           (city,region,country,display_name,latitude,longitude,provider,provider_place_id)
                           VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s)
                           ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)""",
                        (city,city + ", Dhaka, Bangladesh",lat,lon,"ci-connection-" + city.lower().replace(" ","-")),
                    )
                cursor.execute(
                    "SELECT city, location_id FROM locations WHERE city IN (%s,%s)",
                    ("CI Connection Dhaka", "CI Connection Badda"),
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

        def csrf_token(client, path):
            page = client.get(path)
            self.assertEqual(page.status_code, 200)
            match = re.search(rb'name="csrf_token" value="([^"]+)"', page.data)
            self.assertIsNotNone(match, f"No CSRF form found at {path}")
            return match.group(1).decode()

        def create_trip(client, note, seats, own_vehicle=False):
            token = csrf_token(client, "/trips/new")
            response = client.post(
                "/trips/new",
                data={
                    "csrf_token": token,
                    "origin_location_id": str(locations["CI Connection Dhaka"]),
                    "destination_location_id": str(locations["CI Connection Badda"]),
                    "stop_1": "",
                    "stop_2": "",
                    "stop_3": "",
                    "departure_at": "2027-09-20T10:00",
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
        owner_two = login(owner_two_email)
        owner_three = login(owner_three_email)

        requester_own_trip = create_trip(requester, "CI requester own route", 2)
        first_trip = create_trip(owner, "CI request accept flow", 2)

        incompatible = other.post(
            f"/requests/trips/{first_trip}",
            data={"csrf_token": csrf_token(other, f"/trips/{first_trip}"), "message": "No matching route"},
        )
        self.assertEqual(incompatible.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("SELECT COUNT(*) FROM connection_requests WHERE trip_id=%s AND requester_user_id=(SELECT user_id FROM users WHERE email=%s)",(first_trip,other_email))
                self.assertEqual(cursor.fetchone()[0],0)
            finally:
                cursor.close()

        sent = requester.post(
            f"/requests/trips/{first_trip}",
            data={"csrf_token": csrf_token(requester, f"/trips/{first_trip}"), "message": "Hello, may I join?"},
        )
        self.assertEqual(sent.status_code, 302)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_id, request_status FROM connection_requests WHERE trip_id = %s",
                    (first_trip,),
                )
                first_request = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(first_request["request_status"], "pending")

        wrong_owner = other.post(
            f"/requests/{first_request['request_id']}/accept",
            data={"csrf_token": csrf_token(other, f"/trips/{first_trip}")},
        )
        self.assertEqual(wrong_owner.status_code, 404)

        accepted = owner.post(
            f"/requests/{first_request['request_id']}/accept",
            data={"csrf_token": csrf_token(owner, "/requests")},
        )
        self.assertEqual(accepted.status_code, 302)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT seats_available, trip_status FROM trips WHERE trip_id = %s",
                    (first_trip,),
                )
                trip_after_accept = cursor.fetchone()
                cursor.execute(
                    "SELECT request_status, responded_at FROM connection_requests WHERE request_id = %s",
                    (first_request["request_id"],),
                )
                request_after_accept = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(trip_after_accept["seats_available"], 1)
        self.assertEqual(trip_after_accept["trip_status"], "open")
        self.assertEqual(request_after_accept["request_status"], "accepted")
        self.assertIsNotNone(request_after_accept["responded_at"])

        other_own_trip = create_trip(other, "CI second passenger own route", 2)
        other_sent = other.post(
            f"/requests/trips/{first_trip}",
            data={"csrf_token": csrf_token(other, f"/trips/{first_trip}"), "message": "I also fit this route"},
        )
        self.assertEqual(other_sent.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_id FROM connection_requests WHERE trip_id=%s AND requester_user_id=(SELECT user_id FROM users WHERE email=%s)",
                    (first_trip,other_email),
                )
                other_request_id = cursor.fetchone()["request_id"]
            finally:
                cursor.close()
        other_accepted = owner.post(
            f"/requests/{other_request_id}/accept",
            data={"csrf_token": csrf_token(owner, "/requests")},
        )
        self.assertEqual(other_accepted.status_code, 302)

        # A public-vehicle owner cancellation asks every confirmed passenger
        # whether they want to help find a replacement owner. The volunteer's
        # own route becomes the shared trip route and their old route is closed.
        public_cancel = owner.post(
            f"/trips/{first_trip}/cancel",
            data={"csrf_token": csrf_token(owner, f"/trips/{first_trip}")},
        )
        self.assertEqual(public_cancel.status_code, 302)
        replacement_page = requester.get("/requests")
        self.assertIn(b"Yes, help find a new owner", replacement_page.data)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT offer_id,passenger_user_id,source_trip_id,response_status FROM trip_replacement_offers WHERE trip_id=%s ORDER BY passenger_user_id",
                    (first_trip,),
                )
                replacement_offers = cursor.fetchall()
                self.assertEqual(len(replacement_offers),2)
                self.assertEqual(
                    {row["source_trip_id"] for row in replacement_offers},
                    {requester_own_trip,other_own_trip},
                )
                self.assertTrue(all(row["response_status"] == "pending" for row in replacement_offers))
            finally:
                cursor.close()
        requester_offer = next(row for row in replacement_offers if row["source_trip_id"] == requester_own_trip)
        other_offer = next(row for row in replacement_offers if row["source_trip_id"] == other_own_trip)
        opted_in = requester.post(
            f"/requests/replacements/{requester_offer['offer_id']}/opt_in",
            data={"csrf_token": csrf_token(requester, "/requests")},
        )
        self.assertEqual(opted_in.status_code, 302)
        waiting_page = other.get("/requests")
        self.assertIn(b"Replacement-owner requests", waiting_page.data)
        other_opted_in = other.post(
            f"/requests/replacements/{other_offer['offer_id']}/opt_in",
            data={"csrf_token": csrf_token(other, "/requests")},
        )
        self.assertEqual(other_opted_in.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT owner_user_id,trip_status,seats_available FROM trips WHERE trip_id=%s",
                    (first_trip,),
                )
                replaced_trip = cursor.fetchone()
                cursor.execute("SELECT user_id FROM users WHERE email=%s",(requester_email,))
                requester_id = cursor.fetchone()["user_id"]
                cursor.execute("SELECT user_id FROM users WHERE email=%s",(other_email,))
                other_id = cursor.fetchone()["user_id"]
                self.assertIn(replaced_trip["owner_user_id"],(requester_id,other_id))
                self.assertEqual(replaced_trip["trip_status"], "open")
                self.assertEqual(replaced_trip["seats_available"], 1)
                selected_id = replaced_trip["owner_user_id"]
                remaining_id = other_id if selected_id == requester_id else requester_id
                selected_source = requester_own_trip if selected_id == requester_id else other_own_trip
                remaining_source = other_own_trip if selected_id == requester_id else requester_own_trip
                cursor.execute("SELECT trip_status FROM trips WHERE trip_id=%s",(selected_source,))
                self.assertEqual(cursor.fetchone()["trip_status"], "cancelled")
                cursor.execute("SELECT trip_status FROM trips WHERE trip_id=%s",(remaining_source,))
                self.assertEqual(cursor.fetchone()["trip_status"], "open")
                cursor.execute(
                    "SELECT participant_role,participant_status FROM trip_participants WHERE trip_id=%s AND user_id=%s",
                    (first_trip,selected_id),
                )
                new_owner_participant = cursor.fetchone()
                self.assertEqual(new_owner_participant["participant_role"], "owner")
                self.assertEqual(new_owner_participant["participant_status"], "active")
                cursor.execute(
                    "SELECT participant_role,participant_status FROM trip_participants WHERE trip_id=%s AND user_id=%s",
                    (first_trip,remaining_id),
                )
                remaining_participant = cursor.fetchone()
                self.assertEqual(remaining_participant["participant_role"], "passenger")
                self.assertEqual(remaining_participant["participant_status"], "active")
            finally:
                cursor.close()
        browse_client = requester if remaining_id == requester_id else other
        replacement_browse = browse_client.get("/trips/browse")
        self.assertIn(str(first_trip).encode(), replacement_browse.data)

        second_trip = create_trip(owner_two, "CI request cancel and decline flow", 1)
        sent_again = requester.post(
            f"/requests/trips/{second_trip}",
            data={"csrf_token": csrf_token(requester, f"/trips/{second_trip}"), "message": ""},
        )
        self.assertEqual(sent_again.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_id FROM connection_requests WHERE trip_id = %s",
                    (second_trip,),
                )
                second_request_id = cursor.fetchone()["request_id"]
            finally:
                cursor.close()

        cancelled = requester.post(
            f"/requests/{second_request_id}/cancel",
            data={"csrf_token": csrf_token(requester, "/requests")},
        )
        self.assertEqual(cancelled.status_code, 302)
        resent = requester.post(
            f"/requests/trips/{second_trip}",
            data={"csrf_token": csrf_token(requester, f"/trips/{second_trip}"), "message": "Trying again"},
        )
        self.assertEqual(resent.status_code, 302)
        declined = owner_two.post(
            f"/requests/{second_request_id}/decline",
            data={"csrf_token": csrf_token(owner_two, "/requests")},
        )
        self.assertEqual(declined.status_code, 302)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_status, message FROM connection_requests WHERE request_id = %s",
                    (second_request_id,),
                )
                second_state = cursor.fetchone()
                cursor.execute(
                    "SELECT COUNT(*) AS total FROM activity_logs WHERE entity_type = 'connection_request' AND entity_id = %s",
                    (second_request_id,),
                )
                audit_count = cursor.fetchone()["total"]
            finally:
                cursor.close()
        self.assertEqual(second_state["request_status"], "declined")
        self.assertEqual(second_state["message"], "Trying again")
        self.assertGreaterEqual(audit_count, 4)

        third_trip = create_trip(owner_three, "CI request trip cancellation", 1, own_vehicle=True)
        requester.post(
            f"/requests/trips/{third_trip}",
            data={"csrf_token": csrf_token(requester, f"/trips/{third_trip}"), "message": ""},
        )
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_id FROM connection_requests WHERE trip_id = %s",
                    (third_trip,),
                )
                third_request_id = cursor.fetchone()["request_id"]
            finally:
                cursor.close()
        private_accepted = owner_three.post(
            f"/requests/{third_request_id}/accept",
            data={"csrf_token": csrf_token(owner_three, "/requests")},
        )
        self.assertEqual(private_accepted.status_code, 302)
        cancelled_trip = owner_three.post(
            f"/trips/{third_trip}/cancel",
            data={"csrf_token": csrf_token(owner_three, f"/trips/{third_trip}")},
        )
        self.assertEqual(cancelled_trip.status_code, 302)
        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT request_status FROM connection_requests WHERE request_id = %s",
                    (third_request_id,),
                )
                third_state = cursor.fetchone()["request_status"]
                cursor.execute(
                    "SELECT COUNT(*) AS n FROM user_notifications WHERE user_id=(SELECT user_id FROM users WHERE email=%s) AND trip_id=%s AND notification_type='trip_cancelled'",
                    (requester_email,third_trip),
                )
                private_notice_count = cursor.fetchone()["n"]
                cursor.execute("SELECT COUNT(*) AS n FROM trip_replacement_offers WHERE trip_id=%s",(third_trip,))
                private_offer_count = cursor.fetchone()["n"]
            finally:
                cursor.close()
        self.assertEqual(third_state, "cancelled")
        self.assertEqual(private_notice_count, 1)
        self.assertEqual(private_offer_count, 0)
