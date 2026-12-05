import os
import unittest
from unittest.mock import patch

from app import create_app


class AppSmokeTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "SECRET_KEY": "test-only-secret"})
        self.client = self.app.test_client()

    def test_home_page_loads(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Travel", response.data)
        self.assertIn(b"One route. Different destinations.", response.data)

    def test_health_endpoint(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["status"], "ok")

    def test_security_headers_are_present(self):
        response = self.client.get("/")
        self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(response.headers["X-Frame-Options"], "DENY")
        self.assertEqual(
            response.headers["Referrer-Policy"],
            "strict-origin-when-cross-origin",
        )
        self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])

    def test_secret_key_can_be_injected_for_tests(self):
        app = create_app({"TESTING": True, "SECRET_KEY": "injected-test-secret"})
        self.assertEqual(app.config["SECRET_KEY"], "injected-test-secret")

    def test_missing_environment_secret_uses_random_local_key(self):
        with patch.dict(os.environ, {}, clear=True):
            first = create_app()
            second = create_app()
        self.assertTrue(first.config["SECRET_KEY"])
        self.assertNotEqual(first.config["SECRET_KEY"], second.config["SECRET_KEY"])


if __name__ == "__main__":
    unittest.main()
