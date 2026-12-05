import re
import unittest

from app import create_app


class AuthenticationUnitTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "unit-test-secret"})
        self.client = self.app.test_client()

    def _csrf(self, path):
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = re.search(rb'name="csrf_token" value="([^"]+)"', response.data)
        self.assertIsNotNone(match)
        return match.group(1).decode()

    def test_csrf_rejects_post_without_token(self):
        response = self.client.post("/auth/login", data={"email": "a@example.test", "password": "password"})
        self.assertEqual(response.status_code, 400)

    def test_short_password_is_rejected_before_database_access(self):
        token = self._csrf("/auth/register")
        response = self.client.post(
            "/auth/register",
            data={
                "csrf_token": token,
                "full_name": "Test Person",
                "email": "test@example.test",
                "password": "short",
                "confirm_password": "short",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Use a password between 12 and 128 characters.", response.data)

    def test_profile_requires_authentication(self):
        response = self.client.get("/profile")
        self.assertEqual(response.status_code, 302)
        self.assertIn("/auth/login", response.headers["Location"])


if __name__ == "__main__":
    unittest.main()
