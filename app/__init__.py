import os
import secrets

import mysql.connector
from flask import Flask, jsonify, render_template

from .db import get_db, init_app as init_db_app


def create_app(test_config=None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "0") == "1",
        MAX_CONTENT_LENGTH=1 * 1024 * 1024,
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3306")),
        DB_NAME=os.getenv("DB_NAME", "travel_companion"),
        DB_USER=os.getenv("DB_USER", "travel_app"),
        DB_PASSWORD=os.getenv("DB_PASSWORD", ""),
        DB_CONNECT_TIMEOUT=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
    )
    if test_config:
        app.config.update(test_config)

    init_db_app(app)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; form-action 'self'; "
            "frame-ancestors 'none'; object-src 'none'",
        )
        return response

    @app.get("/")
    def home():
        return render_template("index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok", "application": "Travel Companion"})

    @app.get("/health/db")
    def database_health():
        try:
            connection = get_db()
            cursor = connection.cursor()
            try:
                cursor.execute("SELECT COUNT(*) FROM users")
                cursor.fetchone()
            finally:
                cursor.close()
        except mysql.connector.Error as exc:
            app.logger.warning("Database health check failed: %s", type(exc).__name__)
            return jsonify({"status": "unavailable", "database": "unavailable"}), 503
        return jsonify({"status": "ok", "database": "connected"})

    return app
