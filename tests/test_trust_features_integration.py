"""Recovery codes, women-only trips, co-traveller phone sharing and ratings."""
import os
import re
import unittest
import uuid
from unittest.mock import patch

from app import create_app
from app.auth import create_user
from app.db import get_db

PASSWORD = "Correct-Horse-Battery-9!"


def _token(response):
    return re.search(rb'name="csrf_token" value="([^"]+)"', response.data).group(1).decode()


def _fake_route(waypoints, mode="drive"):
    return {
        "features": [{"type": "Feature", "properties": {},
                      "geometry": {"type": "LineString",
                                   "coordinates": [[p["lon"], p["lat"]] for p in waypoints]}}],
        "summary": {"distance_m": 1000, "duration_s": 120},
    }


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class RecoveryCodeIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "ci-recovery", "RATELIMIT_ENABLED": False})
        self.email = f"ci.recovery.{uuid.uuid4().hex[:10]}@example.test"

    def test_sign_up_code_resets_password_once_and_is_replaced(self):
        client = self.app.test_client()
        page = client.get("/auth/register")
        created = client.post("/auth/register", data={
            "csrf_token": _token(page), "full_name": "CI Recovery", "email": self.email,
            "password": "eight888", "confirm_password": "eight888",  # 8 characters is now enough
        })
        self.assertEqual(created.status_code, 200)
        self.assertIn(b"data-modal", created.data)
        code = re.search(rb'id="recovery-code">([A-Z0-9-]+)<', created.data).group(1).decode()

        anonymous = self.app.test_client()

        def reset(recovery_code, new_password):
            form = anonymous.get("/auth/forgot")
            return anonymous.post("/auth/forgot", data={
                "csrf_token": _token(form), "login": self.email, "recovery_code": recovery_code,
                "password": new_password, "confirm_password": new_password,
            })

        wrong = reset("AAAA-BBBB-CCCC-DDDD", "new-password-1")
        self.assertEqual(wrong.status_code, 400)
        self.assertIn(b"do not match", wrong.data)

        done = reset(code.lower().replace("-", " "), "new-password-1")
        self.assertEqual(done.status_code, 200)
        new_code = re.search(rb'id="recovery-code">([A-Z0-9-]+)<', done.data).group(1).decode()
        self.assertNotEqual(code, new_code)
        self.assertEqual(reset(code, "another-password").status_code, 400)  # used code is gone

        login = anonymous.get("/auth/login")
        signed_in = anonymous.post("/auth/login", data={"csrf_token": _token(login), "login": self.email,
                                                        "password": "new-password-1"})
        self.assertEqual(signed_in.status_code, 302)

        profile = anonymous.get("/profile")
        refused = anonymous.post("/profile/recovery-code", data={"csrf_token": _token(profile), "password": "wrong"})
        self.assertEqual(refused.status_code, 302)
        regenerated = anonymous.post("/profile/recovery-code",
                                     data={"csrf_token": _token(profile), "password": "new-password-1"})
        self.assertEqual(regenerated.status_code, 200)
        latest = re.search(rb'id="recovery-code">([A-Z0-9-]+)<', regenerated.data).group(1).decode()
        anonymous.post("/auth/logout", data={"csrf_token": _token(anonymous.get("/profile"))})
        self.assertEqual(reset(new_code, "third-password").status_code, 400)
        self.assertEqual(reset(latest, "third-password").status_code, 200)


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class TrustFeaturesIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "ci-trust", "RATELIMIT_ENABLED": False,
                               "MAP_PROVIDER": "geoapify", "GEOAPIFY_API_KEY": "ci-fake-route-key"})
        run = uuid.uuid4().hex[:10]
        self.emails = {who: f"ci.trust.{who}.{run}@example.test" for who in ("host", "man", "woman")}
        with self.app.app_context():
            self.ids = {who: create_user(f"CI Trust {who.title()}", email, PASSWORD).user_id
                        for who, email in self.emails.items()}
            cursor = get_db().cursor(dictionary=True)
            try:
                # A corner of Dhaka no other integration test uses.
                places = [("CI Trust Start", 23.7050, 90.4900), ("CI Trust Start Nearby", 23.7053, 90.4900),
                          ("CI Trust Middle", 23.7150, 90.4900), ("CI Trust End", 23.7250, 90.4900)]
                for city, lat, lon in places:
                    cursor.execute(
                        "INSERT INTO locations (city,region,country,display_name,latitude,longitude,provider,provider_place_id) "
                        "VALUES (%s,'Dhaka','Bangladesh',%s,%s,%s,'test',%s) "
                        "ON DUPLICATE KEY UPDATE latitude=VALUES(latitude),longitude=VALUES(longitude)",
                        (city, city + ", Dhaka", lat, lon, "ci-trust-" + city.lower().replace(" ", "-")))
                cursor.execute("SELECT city, location_id FROM locations WHERE provider='test' AND city LIKE 'CI Trust %%'")
                self.places = {row["city"]: row["location_id"] for row in cursor.fetchall()}
                get_db().commit()
            finally:
                cursor.close()

    def _login(self, who):
        client = self.app.test_client()
        page = client.get("/auth/login")
        response = client.post("/auth/login", data={"csrf_token": _token(page), "login": self.emails[who],
                                                    "password": PASSWORD})
        self.assertEqual(response.status_code, 302)
        return client

    def _profile(self, client, **fields):
        page = client.get("/profile")
        data = {"csrf_token": _token(page), "full_name": fields.pop("full_name", "CI Trust Person")}
        data.update(fields)
        self.assertEqual(client.post("/profile", data=data).status_code, 302)

    def _trip(self, client, origin, destination, departure, women_only=False, expect=302):
        page = client.get("/trips/new")
        data = {"csrf_token": _token(page), "origin_location_id": str(self.places[origin]),
                "destination_location_id": str(self.places[destination]), "stop_1": "", "stop_2": "", "stop_3": "",
                "departure_at": departure, "seats_available": "2", "vehicle_mode": "car", "fare_type": "free"}
        if women_only:
            data["women_only"] = "yes"
        with patch("app.trips.route_geojson", side_effect=_fake_route):
            response = client.post("/trips/new", data=data)
        self.assertEqual(response.status_code, expect)
        return int(response.headers["Location"].rsplit("/", 1)[-1]) if expect == 302 else None

    def test_women_only_trip_phone_sharing_and_ratings(self):
        host, man, woman = self._login("host"), self._login("man"), self._login("woman")
        self._profile(host, gender="woman", share_phone="1")
        self._profile(woman, gender="woman")
        self._profile(man, gender="man")
        page = host.get("/profile")
        phone = "018" + uuid.uuid4().int.__str__()[:8]
        host.post("/profile/account", data={"csrf_token": _token(page), "email": self.emails["host"],
                                            "phone": phone, "current_password": PASSWORD})

        self.assertNotIn(b'name="women_only"', man.get("/trips/new").data)
        self._trip(man, "CI Trust Start", "CI Trust End", "2027-09-14T09:00", women_only=True, expect=400)

        shared = self._trip(host, "CI Trust Start", "CI Trust End", "2027-09-14T09:00", women_only=True)
        self._trip(man, "CI Trust Start Nearby", "CI Trust Middle", "2027-09-14T09:10")
        self._trip(woman, "CI Trust Start Nearby", "CI Trust Middle", "2027-09-14T09:20")

        # Men neither see nor can request a women-only trip; women can.
        self.assertNotIn(f"/trips/{shared}".encode(), man.get("/trips").data)
        man.post(f"/requests/trips/{shared}", data={"csrf_token": _token(man.get("/trips"))})
        with self.app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("SELECT COUNT(*) FROM connection_requests WHERE trip_id=%s AND requester_user_id=%s",
                               (shared, self.ids["man"]))
                self.assertEqual(cursor.fetchone()[0], 0)
            finally:
                cursor.close()
        self.assertIn(f"/trips/{shared}".encode(), woman.get("/trips").data)
        self.assertIn(b"Women only", woman.get(f"/trips/{shared}").data)
        self.assertEqual(woman.post(f"/requests/trips/{shared}",
                                    data={"csrf_token": _token(woman.get("/trips"))}).status_code, 302)

        with self.app.app_context():
            cursor = get_db().cursor()
            try:
                cursor.execute("SELECT request_id FROM connection_requests WHERE trip_id=%s AND requester_user_id=%s",
                               (shared, self.ids["woman"]))
                request_id = cursor.fetchone()[0]
            finally:
                cursor.close()
        accepted = host.post(f"/requests/{request_id}/accept", data={"csrf_token": _token(host.get("/requests"))})
        self.assertEqual(accepted.status_code, 302)

        # Co-travellers see each other; the host's phone is shared, the passenger's is not.
        passenger_view = woman.get(f"/trips/{shared}").data
        self.assertIn(b"Co-travellers", passenger_view)
        self.assertIn(f"tel:+88{phone}".encode(), passenger_view)
        self.assertIn(b"Phone not shared", host.get(f"/trips/{shared}").data)
        self.assertNotIn(b"Co-travellers", man.get(f"/trips/{shared}").data)

        # Ratings open only after completion, only between participants.
        history_token = _token(woman.get("/profile"))
        early = woman.post(f"/history/{shared}/rate/{self.ids['host']}", data={"csrf_token": history_token, "stars": "4"})
        self.assertEqual(early.status_code, 404)
        with self.app.app_context():
            connection = get_db()
            cursor = connection.cursor()
            try:
                cursor.execute("UPDATE trips SET trip_status='completed' WHERE trip_id=%s", (shared,))
                connection.commit()
            finally:
                cursor.close()
        self.assertEqual(woman.post(f"/history/{shared}/rate/{self.ids['host']}",
                                    data={"csrf_token": history_token, "stars": "4"}).status_code, 302)
        self.assertEqual(man.post(f"/history/{shared}/rate/{self.ids['host']}",
                                  data={"csrf_token": _token(man.get("/profile")), "stars": "1"}).status_code, 404)
        woman.post(f"/history/{shared}/rate/{self.ids['host']}", data={"csrf_token": history_token, "stars": "9"})
        self.assertIn("★ 4.0".encode(), woman.get(f"/trips/{shared}").data)
        self.assertIn(b'<option value="4" selected>', woman.get("/history").data)


if __name__ == "__main__":
    unittest.main()
