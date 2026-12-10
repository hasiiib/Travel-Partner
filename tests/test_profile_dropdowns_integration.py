import os
import re
import unittest

from app import create_app
from app.auth import create_user
from app.db import get_db


@unittest.skipUnless(os.getenv("RUN_MYSQL_INTEGRATION") == "1", "MySQL integration test is opt-in")
class ProfileDropdownMySQLIntegrationTests(unittest.TestCase):
    def test_gender_and_blood_group_dropdowns_render_save_and_reject_invalid_values(self):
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
        for value in (b"A+", b"A-", b"B+", b"B-", b"AB+", b"AB-", b"O+", b"O-"):
            self.assertIn(b"<option value=\"" + value + b"\"", page.data)
        token = re.search(rb'name="csrf_token" value="([^"]+)"', page.data).group(1).decode()

        saved = client.post(
            "/profile",
            data={
                "csrf_token": token,
                "full_name": "CI Profile Dropdown User",
                "gender": "non_binary",
                "blood_group": "AB+",
            },
        )
        self.assertEqual(saved.status_code, 302)
        updated_page = client.get("/profile")
        self.assertIn(b'value="non_binary" selected', updated_page.data)
        self.assertIn(b'value="AB+" selected', updated_page.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT gender, blood_group FROM user_profiles WHERE user_id = "
                    "(SELECT user_id FROM users WHERE email = %s)",
                    (email,),
                )
                stored = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(stored, {"gender": "non_binary", "blood_group": "AB+"})

        refreshed_token = re.search(
            rb'name="csrf_token" value="([^"]+)"', updated_page.data
        ).group(1).decode()
        invalid = client.post(
            "/profile",
            data={
                "csrf_token": refreshed_token,
                "full_name": "CI Profile Dropdown User",
                "gender": "not-a-gender",
                "blood_group": "INVALID",
            },
        )
        self.assertEqual(invalid.status_code, 400)
        self.assertIn(b"Choose a valid gender option", invalid.data)

        with app.app_context():
            cursor = get_db().cursor(dictionary=True)
            try:
                cursor.execute(
                    "SELECT gender, blood_group FROM user_profiles WHERE user_id = "
                    "(SELECT user_id FROM users WHERE email = %s)",
                    (email,),
                )
                unchanged = cursor.fetchone()
            finally:
                cursor.close()
        self.assertEqual(unchanged, {"gender": "non_binary", "blood_group": "AB+"})


if __name__ == "__main__":
    unittest.main()
