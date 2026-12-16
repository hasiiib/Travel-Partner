import os
import unittest
from unittest.mock import patch

import mysql.connector

from app import create_app


class FakeCursor:
    def __init__(self):
        self.statement = None
        self.closed = False

    def execute(self, statement):
        self.statement = statement

    def fetchone(self):
        return (15,)

    def close(self):
        self.closed = True


class FakeConnection:
    def __init__(self):
        self.fake_cursor = FakeCursor()

    def cursor(self):
        return self.fake_cursor

    def close(self):
        pass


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

    def test_database_health_executes_parameter_free_read(self):
        connection = FakeConnection()
        with patch("app.get_db", return_value=connection):
            response = self.client.get("/health/db")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json()["database"], "connected")
        self.assertEqual(connection.fake_cursor.statement, "SELECT COUNT(*) FROM users")
        self.assertTrue(connection.fake_cursor.closed)

    def test_database_health_does_not_leak_connection_error(self):
        with patch("app.get_db", side_effect=mysql.connector.Error("private connection detail")):
            response = self.client.get("/health/db")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json()["status"], "unavailable")
        self.assertNotIn(b"private connection detail", response.data)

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
