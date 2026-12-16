import os
import unittest
from unittest.mock import patch

from flask import Flask

from app import create_app
from app.extensions import client_ip


class ClientIpTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)

    def ip_for(self, headers, behind):
        env = {"BEHIND_CLOUDFLARE": "1" if behind else "0"}
        with patch.dict(os.environ, env), self.app.test_request_context(
            "/", headers=headers, environ_base={"REMOTE_ADDR": "172.18.0.5"}
        ):
            return client_ip()

    def test_uses_cf_connecting_ip_behind_cloudflare(self):
        self.assertEqual(self.ip_for({"CF-Connecting-IP": "203.0.113.7"}, behind=True), "203.0.113.7")

    def test_ignores_header_when_not_behind_cloudflare(self):
        self.assertEqual(self.ip_for({"CF-Connecting-IP": "203.0.113.7"}, behind=False), "172.18.0.5")

    def test_falls_back_to_socket_address_without_header(self):
        self.assertEqual(self.ip_for({}, behind=True), "172.18.0.5")


class ProxyFixTests(unittest.TestCase):
    def test_https_scheme_is_trusted_only_behind_cloudflare(self):
        for behind, expected in (("1", "https"), ("0", "http")):
            with patch.dict(os.environ, {"BEHIND_CLOUDFLARE": behind}):
                app = create_app({"TESTING": True, "RATELIMIT_ENABLED": False})

            @app.get("/_scheme")
            def scheme():
                from flask import request
                return request.scheme

            response = app.test_client().get("/_scheme", headers={"X-Forwarded-Proto": "https"})
            self.assertEqual(response.get_data(as_text=True), expected)


if __name__ == "__main__":
    unittest.main()
