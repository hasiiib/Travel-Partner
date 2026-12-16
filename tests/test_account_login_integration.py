"""Sign-in by email or phone, unique login identifiers and account settings."""
import os
import random
import re
import unittest
import uuid

from app import create_app
from app.auth import create_user
from app.db import get_db

PASSWORD = "Correct-Horse-Battery-9!"


def _token(response):
    return re.search(rb'name="csrf_token" value="([^"]+)"', response.data).group(1).decode()


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class AccountLoginIntegrationTests(unittest.TestCase):
    def setUp(self):
        # The restricted app role cannot delete users, so every run uses fresh
        # identifiers instead of cleaning up afterwards.
        self.app = create_app({"TESTING": True, "SECRET_KEY": "ci-account-login", "RATELIMIT_ENABLED": False})
        run = uuid.uuid4().hex[:10]
        self.emails = [f"ci.acct.{n}.{run}@example.test" for n in ("one", "two", "new")]
        digits = f"{random.randrange(10**8):08d}"
        self.phone_local = "017" + digits                    # 01712345678 style
        self.phone_dashed = f"017-{digits[:4]}-{digits[4:]}"
        self.phone_intl = "+88" + self.phone_local
        self.other_phone = "019" + digits
        with self.app.app_context():
            self.first = create_user("CI Account One", self.emails[0], PASSWORD)
            self.second = create_user("CI Account Two", self.emails[1], PASSWORD)

    def _login(self, client, identifier, password=PASSWORD):
        page = client.get("/auth/login")
        return client.post("/auth/login", data={"csrf_token": _token(page), "login": identifier, "password": password})

    def _account(self, client, **fields):
        page = client.get("/profile")
        data = {"csrf_token": _token(page), "email": fields.pop("email"), "phone": "", "current_password": PASSWORD}
        data.update(fields)
        return client.post("/profile/account", data=data)

    def test_phone_login_unique_identifiers_and_password_change(self):
        one = self.app.test_client()
        self.assertEqual(self._login(one, self.emails[0].upper()).status_code, 302)
        profile = one.get("/profile")
        self.assertIn(f"TC-{self.first.user_id:06d}".encode(), profile.data)

        # Wrong current password changes nothing.
        refused = self._account(one, email=self.emails[2], phone=self.phone_local, current_password="not-my-password")
        self.assertEqual(refused.status_code, 400)

        saved = self._account(one, email=self.emails[0], phone=self.phone_local)
        self.assertEqual(saved.status_code, 302)

        # The same phone or email cannot be claimed by another account.
        two = self.app.test_client()
        self._login(two, self.emails[1])
        taken_phone = self._account(two, email=self.emails[1], phone=self.phone_intl)
        self.assertEqual(taken_phone.status_code, 409)
        self.assertIn(b"phone number is already used", taken_phone.data)
        taken_email = self._account(two, email=self.emails[0])
        self.assertEqual(taken_email.status_code, 409)
        self.assertIn(b"email is already used", taken_email.data)

        # Phone sign-in works in any common format.
        self.assertEqual(self._login(self.app.test_client(), self.phone_dashed).status_code, 302)
        self.assertEqual(self._login(self.app.test_client(), self.other_phone).status_code, 200)

        # Email and password change; the old credentials stop working.
        changed = self._account(one, email=self.emails[2], phone=self.phone_local,
                                new_password="Brand-New-Password-42", confirm_password="Brand-New-Password-42")
        self.assertEqual(changed.status_code, 302)
        self.assertEqual(self._login(self.app.test_client(), self.emails[0]).status_code, 200)
        self.assertEqual(self._login(self.app.test_client(), self.emails[2], "Brand-New-Password-42").status_code, 302)
        self.assertEqual(self._login(self.app.test_client(), self.phone_local, "Brand-New-Password-42").status_code, 302)

    def test_database_rejects_duplicate_phone(self):
        import mysql.connector
        with self.app.app_context():
            connection = get_db()
            cursor = connection.cursor()
            try:
                cursor.execute("INSERT INTO user_profiles (user_id, phone) VALUES (%s, %s)", (self.first.user_id, "+88" + self.other_phone))
                with self.assertRaises(mysql.connector.IntegrityError):
                    cursor.execute("INSERT INTO user_profiles (user_id, phone) VALUES (%s, %s)", (self.second.user_id, "+88" + self.other_phone))
            finally:
                connection.rollback()
                cursor.close()


if __name__ == "__main__":
    unittest.main()
