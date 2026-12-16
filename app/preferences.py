import mysql.connector
from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .db import get_db

preferences_bp = Blueprint("preferences", __name__, url_prefix="/preferences")
TRAVEL_STYLES = {"quiet", "social", "flexible"}
LUGGAGE_SIZES = {"small", "medium", "large"}
CONTACT_METHODS = {"in_app", "email"}


def _render_preferences(values, status=200):
    return render_template("preferences/edit.html", preferences=values), status


@preferences_bp.route("", methods=["GET", "POST"])
@login_required
def edit_preferences():
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        if request.method == "POST":
            values = {
                "travel_style": request.form.get("travel_style", ""),
                "luggage_size": request.form.get("luggage_size", ""),
                "preferred_contact": request.form.get("preferred_contact", ""),
            }
            if values["travel_style"] not in TRAVEL_STYLES or values["luggage_size"] not in LUGGAGE_SIZES or values["preferred_contact"] not in CONTACT_METHODS:
                flash("Choose valid values for all travel preferences.", "error")
                return _render_preferences(values, 400)
            cursor.execute(
                """
                INSERT INTO travel_preferences
                    (user_id, travel_style, luggage_size, preferred_contact)
                VALUES (%s, %s, %s, %s) AS incoming
                ON DUPLICATE KEY UPDATE
                    travel_style = incoming.travel_style,
                    luggage_size = incoming.luggage_size,
                    preferred_contact = incoming.preferred_contact
                """,
                (current_user.user_id, values["travel_style"], values["luggage_size"], values["preferred_contact"]),
            )
            connection.commit()
            flash("Your travel preferences have been saved.", "success")
            return redirect(url_for("preferences.edit_preferences"))

        cursor.execute("INSERT IGNORE INTO travel_preferences (user_id) VALUES (%s)", (current_user.user_id,))
        connection.commit()
        cursor.execute(
            """
            SELECT travel_style, luggage_size, preferred_contact, updated_at
            FROM travel_preferences WHERE user_id = %s
            """,
            (current_user.user_id,),
        )
        values = cursor.fetchone()
        if values is None:
            flash("Your preferences are temporarily unavailable.", "error")
            return _render_preferences({}, 503)
        return _render_preferences(values)
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Travel preference operation failed: %s", type(exc).__name__)
        flash("Your preferences are temporarily unavailable. Please try again.", "error")
        return _render_preferences({}, 503)
    finally:
        cursor.close()
