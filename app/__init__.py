import os
import secrets
from datetime import timedelta

import mysql.connector
from flask import Flask, jsonify, render_template
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

from .auth import auth_bp, load_user
from .blocks import blocks_bp
from .connection_requests import requests_bp
from .db import get_db, init_app as init_db_app
from .extensions import limiter
from .preferences import preferences_bp
from .profile import profile_bp
from .mapping_config import load_mapping_config
from .mapping import mapping_bp
from .trips import trips_bp
from .history import history_bp
from .saved_locations import saved_locations_bp

csrf = CSRFProtect()
login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message = "Please sign in to continue."
login_manager.login_message_category = "warning"
login_manager.session_protection = "strong"


def create_app(test_config=None) -> Flask:
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.getenv("FLASK_SECRET_KEY") or secrets.token_hex(32),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=timedelta(hours=8),
        MAX_CONTENT_LENGTH=3 * 1024 * 1024,
        RATELIMIT_ENABLED=os.getenv("RATELIMIT_ENABLED", "1") == "1",
        RATELIMIT_STORAGE_URI=os.getenv("RATELIMIT_STORAGE_URI", "memory://"),
        RATELIMIT_HEADERS_ENABLED=True,
        DB_HOST=os.getenv("DB_HOST", "127.0.0.1"),
        DB_PORT=int(os.getenv("DB_PORT", "3306")),
        DB_NAME=os.getenv("DB_NAME", "travel_companion"),
        DB_USER=os.getenv("DB_USER", "travel_app"),
        DB_PASSWORD=os.getenv("DB_PASSWORD", ""),
        DB_CONNECT_TIMEOUT=int(os.getenv("DB_CONNECT_TIMEOUT", "5")),
        ORIGIN_MATCH_RADIUS_M=float(os.getenv("ORIGIN_MATCH_RADIUS_M", "1000")),
    )
    app.config.update(load_mapping_config())
    if test_config:
        app.config.update(test_config)

    if os.getenv("BEHIND_CLOUDFLARE", "0") == "1":
        # cloudflared terminates HTTPS: trust its X-Forwarded-Proto/Host (one proxy hop).
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    init_db_app(app)
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.user_loader(load_user)
    app.register_blueprint(auth_bp)
    app.register_blueprint(trips_bp)
    app.register_blueprint(requests_bp)
    app.register_blueprint(blocks_bp)
    app.register_blueprint(preferences_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(history_bp)
    app.register_blueprint(saved_locations_bp)
    app.register_blueprint(mapping_bp)

    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; base-uri 'self'; form-action 'self'; "
            "frame-ancestors 'none'; object-src 'none'; "
            "script-src 'self'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: https://*.tile.openstreetmap.org http://localhost:8080 http://127.0.0.1:8080; "
            "connect-src 'self'",
        )
        return response

    @app.errorhandler(429)
    def rate_limit_exceeded(error):
        message = getattr(error, "description", "Too many requests. Please wait before trying again.")
        return render_template("errors/429.html", message=message), 429

    @app.context_processor
    def inject_matching_settings():
        radius_m = float(app.config.get("ORIGIN_MATCH_RADIUS_M", 1000))
        radius_label = f"{radius_m / 1000:g} km" if radius_m >= 1000 else f"{radius_m:g} m"
        return {"pickup_radius_label": radius_label}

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
