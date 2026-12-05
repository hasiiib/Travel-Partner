import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class PreferencesMySQLIntegrationTests(unittest.TestCase):
    def test_private_preferences_default_update_and_validation(self):
        email = "ci.preferences@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-preferences-test-secret"})

        with app.app_context():
            create_user("CI Preferences User", email, password)
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute("SELECT user_id FROM users WHERE email = %s", (email,))
                user_id = cursor.fetchone()["user_id"]
            finally:
                cursor.close()

        client = app.test_client()
        login_page = client.get("/auth/login")
        login_token = re.search(rb'name="csrf_token" value="([^"]+)"', login_page.data).group(1).decode()
        login = client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": email, "password": password},
        )
        self.assertEqual(login.status_code, 302)

        page = client.get("/preferences")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Flexible", page.data)
        self.assertIn(b"Medium", page.data)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT travel_style, luggage_size, preferred_contact FROM travel_preferences WHERE user_id = %s",
                    (user_id,),
                )
                defaults = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(defaults["travel_style"], "flexible")
        self.assertEqual(defaults["luggage_size"], "medium")
        self.assertEqual(defaults["preferred_contact"], "in_app")

        saved = client.post(
            "/preferences",
            data={
                "csrf_token": token,
                "travel_style": "social",
                "luggage_size": "large",
                "preferred_contact": "email",
            },
        )
        self.assertEqual(saved.status_code, 302)
        updated_page = client.get("/preferences")
        self.assertIn(b'value="social" selected', updated_page.data)
        self.assertIn(b'value="large" selected', updated_page.data)

        updated_token = re.search(rb'name="csrf_token" value="([^"]+)"', updated_page.data).group(1).decode()
        invalid = client.post(
            "/preferences",
            data={
                "csrf_token": updated_token,
                "travel_style": "invalid",
                "luggage_size": "large",
                "preferred_contact": "email",
            },
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn(b"Choose valid values", invalid.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT travel_style, luggage_size, preferred_contact FROM travel_preferences WHERE user_id = %s",
                    (user_id,),
                )
                final_values = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(final_values["travel_style"], "social")
        self.assertEqual(final_values["luggage_size"], "large")
        self.assertEqual(final_values["preferred_contact"], "email")
