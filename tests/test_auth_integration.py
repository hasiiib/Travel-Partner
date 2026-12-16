import os
import re
import unittest

from werkzeug.security import check_password_hash

from app import create_app
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class AuthenticationMySQLIntegrationTests(unittest.TestCase):
    def test_register_login_logout_and_password_hash(self):
        email = "ci.auth@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-auth-test-secret"})
        client = app.test_client()

        register_page = client.get("/auth/register")
        token_match = re.search(rb'name="csrf_token" value="([^"]+)"', register_page.data)
        self.assertIsNotNone(token_match)
        csrf_token = token_match.group(1).decode()

        response = client.post(
            "/auth/register",
            data={
                "csrf_token": csrf_token,
                "full_name": "CI Authentication User",
                "email": email,
                "password": password,
                "confirm_password": password,
            },
        )
        # Sign-up shows the one-time recovery code popup, then continues to the profile.
        self.assertEqual(response.status_code, 200)
        self.assertRegex(response.data, rb'id="recovery-code">[A-Z0-9]{4}(-[A-Z0-9]{4}){3}<')
        self.assertIn(b'href="/profile"', response.data)

        profile = client.get("/profile")
        self.assertEqual(profile.status_code, 200)
        self.assertIn(email.encode(), profile.data)

        with app.app_context():
            connection = get_db()
            cursor = connection.cursor(dictionary=True)
            try:
                cursor.execute("SELECT password_hash FROM users WHERE email = %s", (email,))
                row = cursor.fetchone()
            finally:
                cursor.close()
            self.assertIsNotNone(row)
            self.assertNotEqual(row["password_hash"], password)
            self.assertTrue(check_password_hash(row["password_hash"], password))

        logout_token = re.search(rb'name="csrf_token" value="([^"]+)"', profile.data).group(1).decode()
        logout_response = client.post("/auth/logout", data={"csrf_token": logout_token})
        self.assertEqual(logout_response.status_code, 302)
        self.assertIn("/auth/login", logout_response.headers["Location"])
        self.assertEqual(client.get("/profile").status_code, 302)

        login_page = client.get("/auth/login")
        login_token = re.search(rb'name="csrf_token" value="([^"]+)"', login_page.data).group(1).decode()
        bad_login = client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": email, "password": "incorrect-password"},
        )
        self.assertEqual(bad_login.status_code, 200)
        self.assertIn(b"Email/phone or password is incorrect.", bad_login.data)

        refreshed_token = re.search(rb'name="csrf_token" value="([^"]+)"', bad_login.data).group(1).decode()
        good_login = client.post(
            "/auth/login",
            data={"csrf_token": refreshed_token, "email": email, "password": password},
        )
        self.assertEqual(good_login.status_code, 302)
        self.assertEqual(good_login.headers["Location"], "/profile")
