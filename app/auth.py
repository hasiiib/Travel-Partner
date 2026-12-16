import mysql.connector
from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_login import current_user, login_required, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from .db import get_db
from .extensions import limiter
from .models import User
from .recovery import code_matches, issue_code, password_problem
from .validators import EMAIL_PATTERN, normalize_bd_phone

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")
# Checked when the email is unknown so both login paths do the same scrypt
# work; otherwise response timing reveals which emails have accounts.
_DUMMY_PASSWORD_HASH = generate_password_hash("timing-equaliser-not-a-password", method="scrypt")


_USER_COLUMNS = ("SELECT u.user_id, u.full_name, u.email, u.password_hash, u.account_status, "
                 "p.profile_photo_path "
                 "FROM users u LEFT JOIN user_profiles p ON p.user_id = u.user_id ")


def _user_from_row(row, with_hash=False):
    return User(row["user_id"], row["full_name"], row["email"], row["account_status"],
                row["password_hash"] if with_hash else None,
                (row["profile_photo_path"] or "")[:12] or None)


def _fetch_user(where, params):
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(_USER_COLUMNS + where + " LIMIT 1", params)
        return cursor.fetchone()
    finally:
        cursor.close()


def find_user_by_email(email: str):
    row = _fetch_user("WHERE u.email = %s", (email,))
    return None if row is None else (_user_from_row(row, with_hash=True), row["password_hash"])


def find_user_by_login(identifier: str):
    """Look an account up by email, or by the mobile number saved on its profile."""
    identifier = (identifier or "").strip()
    if "@" in identifier:
        return find_user_by_email(identifier.lower())
    try:
        phone = normalize_bd_phone(identifier)
    except ValueError:
        return None
    if not phone:
        return None
    row = _fetch_user("WHERE p.phone = %s", (phone,))
    return None if row is None else (_user_from_row(row, with_hash=True), row["password_hash"])


def find_user_by_id(user_id: int):
    row = _fetch_user("WHERE u.user_id = %s", (user_id,))
    if row is None or row["account_status"] != "active":
        return None
    return _user_from_row(row)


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
        elif problem := password_problem(password, confirm_password):
            flash(problem, "error")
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
                try:
                    code = _issue_and_commit(user.user_id)
                except mysql.connector.Error as exc:
                    current_app.logger.warning("Recovery code issue failed: %s", type(exc).__name__)
                    flash("Your account has been created. Generate a recovery code from your profile.", "success")
                    return redirect(url_for("profile.profile"))
                # Rendered directly (never stored in the session) so the code is shown once.
                return render_template("auth/recovery_code.html", code=code, email=user.email,
                                       heading="Your account is ready",
                                       next_url=url_for("profile.profile"), next_label="Go to my profile")
    return render_template("auth/register.html")


def _issue_and_commit(user_id):
    connection = get_db()
    cursor = connection.cursor()
    try:
        code = issue_code(cursor, user_id)
        connection.commit()
        return code
    except mysql.connector.Error:
        connection.rollback()
        raise
    finally:
        cursor.close()


@auth_bp.route("/forgot", methods=["GET", "POST"])
@limiter.limit("5 per minute;20 per hour", methods=["POST"],
               error_message="Too many reset attempts. Please wait before trying again.")
def forgot_password():
    """Reset a password with the account's recovery code; the code is then replaced."""
    if current_user.is_authenticated:
        return redirect(url_for("profile.profile"))
    if request.method == "POST":
        identifier = request.form.get("login", "").strip()
        password = request.form.get("password", "")
        problem = password_problem(password, request.form.get("confirm_password", ""))
        if problem:
            flash(problem, "error")
            return render_template("auth/forgot.html"), 400
        try:
            found = find_user_by_login(identifier) if identifier else None
            connection = get_db()
            cursor = connection.cursor(dictionary=True)
            try:
                connection.rollback()
                connection.start_transaction()
                row = None
                if found is not None and found[0].is_active:
                    cursor.execute("SELECT user_id, email, recovery_code_hash FROM users "
                                   "WHERE user_id=%s AND account_status='active' FOR UPDATE", (found[0].user_id,))
                    row = cursor.fetchone()
                if not code_matches(row["recovery_code_hash"] if row else None, request.form.get("recovery_code", "")):
                    connection.rollback()
                    flash("That account and recovery code do not match.", "error")
                    return render_template("auth/forgot.html"), 400
                cursor.execute("UPDATE users SET password_hash=%s WHERE user_id=%s",
                               (generate_password_hash(password, method="scrypt"), row["user_id"]))
                code = issue_code(cursor, row["user_id"])
                connection.commit()
            except mysql.connector.Error:
                connection.rollback()
                raise
            finally:
                cursor.close()
        except mysql.connector.Error as exc:
            current_app.logger.warning("Password reset failed: %s", type(exc).__name__)
            flash("Password reset is temporarily unavailable. Try again later.", "error")
            return render_template("auth/forgot.html"), 503
        return render_template("auth/recovery_code.html", code=code, email=row["email"],
                               heading="Password changed",
                               intro="Your old recovery code no longer works. Save this new one.",
                               next_url=url_for("auth.login"), next_label="Sign in")
    return render_template("auth/forgot.html")


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute", methods=["POST"], error_message="Too many sign-in attempts. Please wait before trying again.")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("profile.profile"))
    if request.method == "POST":
        # "login" is the email-or-phone field; "email" is accepted for older clients.
        identifier = (request.form.get("login") or request.form.get("email") or "").strip()
        password = request.form.get("password", "")
        try:
            result = find_user_by_login(identifier) if identifier and password else None
        except mysql.connector.Error as exc:
            current_app.logger.warning("Login lookup failed: %s", type(exc).__name__)
            flash("Sign-in is temporarily unavailable. Try again later.", "error")
            return render_template("auth/login.html"), 503
        if result is not None:
            user, password_hash = result
            if check_password_hash(password_hash, password) and user.is_active:
                session.clear()
                login_user(user, remember=False, fresh=True)
                return redirect(url_for("profile.profile"))
        elif password:
            check_password_hash(_DUMMY_PASSWORD_HASH, password)
        flash("Email/phone or password is incorrect.", "error")
    return render_template("auth/login.html")


@auth_bp.post("/logout")
@login_required
def logout():
    logout_user()
    session.clear()
    flash("You have been signed out.", "success")
    return redirect(url_for("auth.login"))
