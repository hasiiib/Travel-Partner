import re

import mysql.connector
from flask import Blueprint, current_app, flash, redirect, render_template, request, session, url_for
from flask_login import current_user, login_user, logout_user, login_required
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .extensions import limiter
from .models import User

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
EMAIL_PATTERN = re.compile(r"^[^@\s]{1,64}@[^@\s.]+(?:\.[^@\s.]+)+$")


def find_user_by_email(email: str):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT user_id, full_name, email, password_hash, account_status "
            "FROM users WHERE email = %s LIMIT 1",
            (email,),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
    if row is None:
        return None
    return (
        User(row["user_id"], row["full_name"], row["email"], row["account_status"], row["password_hash"]),
        row["password_hash"],
    )


def find_user_by_id(user_id: int):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            "SELECT user_id, full_name, email, account_status "
            "FROM users WHERE user_id = %s LIMIT 1",
            (user_id,),
        )
        row = cursor.fetchone()
    finally:
        cursor.close()
    if row is None or row["account_status"] != "active":
        return None
    return User(row["user_id"], row["full_name"], row["email"], row["account_status"])


def create_user(full_name: str, email: str, password: str):
    connection = get_db()
    cursor = connection.cursor()
    password_hash = generate_password_hash(password, method="scrypt")
    try:
        cursor.execute(
            "INSERT INTO users (full_name, email, password_hash) VALUES (%s, %s, %s)",
            (full_name, email, password_hash),
        )
        connection.commit()
        user_id = cursor.lastrowid
    except mysql.connector.IntegrityError:
        connection.rollback()
        return None
    except mysql.connector.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()
    return User(user_id, full_name, email, "active")


def load_user(user_id: str):
    try:
        return find_user_by_id(int(user_id))
    except (TypeError, ValueError):
        return None
    except mysql.connector.Error as exc:
        current_app.logger.warning("Session user lookup failed: %s", type(exc).__name__)
        return None


@auth_bp.route("/register", methods=["GET", "POST"])
@limiter.limit("3 per hour", methods=["POST"], error_message="Too many registration attempts. Please try again later.")
def register():
    if current_user.is_authenticated:
        return redirect(url_for("profile.profile"))
    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not 2 <= len(full_name) <= 100:
            flash("Enter a name between 2 and 100 characters.", "error")
        elif len(email) > 190 or not EMAIL_PATTERN.fullmatch(email):
            flash("Enter a valid email address.", "error")
        elif not 12 <= len(password) <= 128:
            flash("Use a password between 12 and 128 characters.", "error")
        elif password != confirm_password:
            flash("The passwords do not match.", "error")
        else:
            try:
                user = create_user(full_name, email, password)
            except mysql.connector.Error as exc:
                current_app.logger.warning("Registration failed: %s", type(exc).__name__)
                flash("Registration is temporarily unavailable. Try again later.", "error")
                return render_template("auth/register.html"), 503
            if user is None:
                flash("An account with those details could not be created.", "error")
            else:
                session.clear()
                login_user(user, remember=False, fresh=True)
                flash("Your account has been created.", "success")
                return redirect(url_for("profile.profile"))
    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"], error_message="Too many sign-in attempts. Please wait before trying again.")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("profile.profile"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        try:
            result = find_user_by_email(email) if email and password else None
        except mysql.connector.Error as exc:
            current_app.logger.warning("Login lookup failed: %s", type(exc).__name__)
            flash("Sign-in is temporarily unavailable. Try again later.", "error")
            return render_template("auth/login.html"), 503
        if result is not None:
            user, password_hash = result
            if user.is_active and check_password_hash(password_hash, password):
                session.clear()
                login_user(user, remember=False, fresh=True)
                return redirect(url_for("profile.profile"))
        flash("Email or password is incorrect.", "error")
    return render_template("auth/login.html")


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))
