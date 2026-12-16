"""Per-user travel history and all-participant trip completion."""
import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .db import get_db

history_bp = Blueprint("history", __name__, url_prefix="/history")


@history_bp.get("")
@login_required
def trip_history():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT h.trip_id,p.participant_role,p.confirmed_at,t.trip_status,t.departure_at,
                   (t.departure_at <= CURRENT_TIMESTAMP) AS departure_reached,
                   t.vehicle_mode,t.fare_type,t.fare_total_paisa,
                   COALESCE(o.display_name,o.city) AS origin_city,
                   COALESCE(d.display_name,d.city) AS destination_city,
                   owner.full_name AS owner_name,
                   (SELECT COUNT(*) FROM trip_participants allp WHERE allp.trip_id=t.trip_id AND allp.participant_status='active') AS participant_count,
                   (SELECT COUNT(*) FROM trip_participants donep WHERE donep.trip_id=t.trip_id AND donep.participant_status='active' AND donep.confirmed_at IS NOT NULL) AS confirmed_count,
                   (SELECT GROUP_CONCAT(pu.full_name ORDER BY pu.full_name SEPARATOR ', ') FROM trip_participants tp JOIN users pu ON pu.user_id=tp.user_id WHERE tp.trip_id=t.trip_id AND tp.participant_status='active') AS participant_names
            FROM user_trip_history h
            JOIN trips t ON t.trip_id=h.trip_id
            JOIN trip_participants p ON p.trip_id=h.trip_id AND p.user_id=h.user_id
            JOIN users owner ON owner.user_id=t.owner_user_id
            JOIN locations o ON o.location_id=t.origin_location_id
            JOIN locations d ON d.location_id=t.destination_location_id
            WHERE h.user_id=%s
            ORDER BY t.departure_at DESC,t.trip_id DESC
        """, (current_user.user_id,))
        trips = cursor.fetchall()
        completed = [trip["trip_id"] for trip in trips if trip["trip_status"] == "completed"]
        people = {}
        if completed:
            marks = ",".join(["%s"] * len(completed))
            # Co-travellers on completed trips, with the star rating I already gave them.
            cursor.execute(f"""
                SELECT p.trip_id, u.user_id, u.full_name, r.stars AS my_stars
                FROM trip_participants p
                JOIN users u ON u.user_id=p.user_id AND u.account_status='active'
                LEFT JOIN trip_ratings r ON r.trip_id=p.trip_id AND r.rater_user_id=%s AND r.rated_user_id=p.user_id
                WHERE p.trip_id IN ({marks}) AND p.participant_status='active' AND p.user_id<>%s
                ORDER BY u.full_name
            """, (current_user.user_id, *completed, current_user.user_id))
            for row in cursor.fetchall():
                people.setdefault(row["trip_id"], []).append(row)
        for trip in trips:
            trip["co_travellers"] = people.get(trip["trip_id"], [])
    finally:
        cursor.close()
    return render_template("history.html", trips=trips)


@history_bp.post("/<int:trip_id>/rate/<int:user_id>")
@login_required
def rate_traveller(trip_id, user_id):
    """Rate a co-traveller 1–5 stars after a completed trip; rating again replaces it."""
    try:
        stars = int(request.form.get("stars", ""))
    except ValueError:
        stars = 0
    if not 1 <= stars <= 5 or user_id == current_user.user_id:
        flash("Choose between 1 and 5 stars.", "error")
        return redirect(url_for("history.trip_history"))
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT COUNT(*) AS both_there
            FROM trips t
            JOIN trip_participants me ON me.trip_id=t.trip_id AND me.user_id=%s AND me.participant_status='active'
            JOIN trip_participants them ON them.trip_id=t.trip_id AND them.user_id=%s AND them.participant_status='active'
            WHERE t.trip_id=%s AND t.trip_status='completed'
        """, (current_user.user_id, user_id, trip_id))
        if not cursor.fetchone()["both_there"]:
            abort(404)
        cursor.execute("""
            INSERT INTO trip_ratings (trip_id, rater_user_id, rated_user_id, stars) VALUES (%s,%s,%s,%s)
            ON DUPLICATE KEY UPDATE stars=VALUES(stars), created_at=CURRENT_TIMESTAMP
        """, (trip_id, current_user.user_id, user_id, stars))
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Rating save failed: %s", type(exc).__name__)
        flash("Your rating could not be saved. Please try again.", "error")
        return redirect(url_for("history.trip_history"))
    finally:
        cursor.close()
    flash("Thanks, your rating was saved.", "success")
    return redirect(url_for("history.trip_history"))


@history_bp.post("/<int:trip_id>/confirm")
@login_required
def confirm_trip(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute("SELECT trip_status,departure_at,(departure_at <= CURRENT_TIMESTAMP) AS departure_reached FROM trips WHERE trip_id=%s FOR UPDATE", (trip_id,))
        trip = cursor.fetchone()
        if not trip:
            connection.rollback()
            abort(404)
        cursor.execute(
            "SELECT participant_role,confirmed_at FROM trip_participants WHERE trip_id=%s AND user_id=%s AND participant_status='active' FOR UPDATE",
            (trip_id, current_user.user_id),
        )
        participant = cursor.fetchone()
        if not participant or trip["trip_status"] in ("cancelled", "completed") or not trip["departure_reached"]:
            connection.rollback()
            abort(404)
        cursor.execute(
            "UPDATE trip_participants SET confirmed_at=COALESCE(confirmed_at,CURRENT_TIMESTAMP) WHERE trip_id=%s AND user_id=%s",
            (trip_id, current_user.user_id),
        )
        cursor.execute(
            "SELECT COUNT(*) AS total, SUM(confirmed_at IS NOT NULL) AS confirmed FROM trip_participants WHERE trip_id=%s AND participant_status='active'",
            (trip_id,),
        )
        counts = cursor.fetchone()
        if counts["total"] and int(counts["confirmed"] or 0) == int(counts["total"]):
            cursor.execute(
                "UPDATE trips SET trip_status='completed' WHERE trip_id=%s AND trip_status IN ('open','full')",
                (trip_id,),
            )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip confirmation failed: %s", type(exc).__name__)
        flash("Your confirmation could not be saved. Please try again.", "error")
        return redirect(url_for("history.trip_history"))
    finally:
        cursor.close()
    flash("Your trip completion confirmation has been saved.", "success")
    return redirect(url_for("history.trip_history"))


@history_bp.post("/delete")
@login_required
def delete_history():
    ids = []
    for value in request.form.getlist("trip_ids"):
        try:
            trip_id = int(value)
            if trip_id > 0 and trip_id not in ids:
                ids.append(trip_id)
        except (TypeError, ValueError):
            continue
    if not ids:
        flash("Select at least one trip to remove from your history.", "warning")
        return redirect(url_for("history.trip_history"))
    marks = ",".join(["%s"] * len(ids))
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(
            f"DELETE FROM user_trip_history WHERE user_id=%s AND trip_id IN ({marks}) AND trip_id IN (SELECT trip_id FROM trips WHERE trip_status IN ('completed','cancelled'))",
            (current_user.user_id, *ids),
        )
        removed = cursor.rowcount
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("History deletion failed: %s", type(exc).__name__)
        flash("Selected history could not be deleted. Please try again.", "error")
        return redirect(url_for("history.trip_history"))
    finally:
        cursor.close()
    flash(f"Removed {removed} trip(s) from your travel history. Other travelers' history is unchanged.", "success")
    return redirect(url_for("history.trip_history"))
