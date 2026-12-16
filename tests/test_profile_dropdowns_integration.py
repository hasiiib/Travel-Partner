import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class ProfileDropdownMySQLIntegrationTests(unittest.TestCase):
    def test_gender_dropdown_renders_saves_and_rejects_invalid_values(self):
        email = "ci.profile.dropdown@example.test"
        password = "Correct-Horse-Battery-9!"
        app = create_app({"TESTING": True, "SECRET_KEY": "ci-profile-dropdown-secret"})

        with app.app_context():
            create_user("CI Profile Dropdown User", email, password)

        client = app.test_client()
        login_page = client.get("/auth/login")
        login_token = re.search(rb'name="csrf_token" value="([^"]+)"', login_page.data).group(1).decode()
        login = client.post(
            "/auth/login",
            data={"csrf_token": login_token, "email": email, "password": password},
        )
        self.assertEqual(login.status_code, 302)

        page = client.get("/profile")
        self.assertEqual(page.status_code, 200)
        for value in (b"woman", b"man", b"non_binary", b"prefer_not_to_say"):
            self.assertIn(b'value="' + value + b'"', page.data)
        # Fields dropped from the profile form must not be rendered any more.
        for removed in (b"blood_group", b"date_of_birth", b"present_address", b"student_id"):
            self.assertNotIn(removed, page.data)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()

        saved = client.post(
            "/profile",
            data={
                "csrf_token": token,
                "full_name": "CI Profile Dropdown User",
                "gender": "non_binary",
            },
        )
        self.assertEqual(saved.status_code, 302)
        updated_page = client.get("/profile")
        self.assertIn(b'value="non_binary" selected', updated_page.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT gender FROM user_profiles WHERE user_id = "
                    "(SELECT user_id FROM users WHERE email = %s)",
                    (email,),
                )
                stored = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(stored, {"gender": "non_binary"})

        refreshed_token = re.search(
            rb'name="csrf_token" value="([^"]+)"', updated_page.data
        ).group(1).decode()
        invalid = client.post(
            "/profile",
            data={
                "csrf_token": refreshed_token,
                "full_name": "CI Profile Dropdown User",
                "gender": "not-a-gender",
            },
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn(b"Choose a valid gender option", invalid.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT gender FROM user_profiles WHERE user_id = "
                    "(SELECT user_id FROM users WHERE email = %s)",
                    (email,),
                )
                unchanged = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(unchanged, {"gender": "non_binary"})


if __name__ == "__main__":
    unittest.main()
