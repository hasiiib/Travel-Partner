import mysql.connector
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from flask_login import current_user, login_required

from .db import get_db
from .route_eligibility import find_compatible_trip_id, has_compatible_trip
from .trip_replacement import finalize_replacement
from .trust import rating_summaries

requests_bp = Blueprint("connection_requests", __name__, url_prefix="/requests")


def _lock_trip(cursor, trip_id):
    cursor.execute(
        """
        SELECT trip_id, owner_user_id, seats_available, trip_status, origin_location_id, departure_at, vehicle_mode, (listing_active=1 AND active_until>CURRENT_TIMESTAMP) AS listing_active
        FROM trips
        WHERE trip_id = %s
        FOR UPDATE
        """,
        (trip_id,),
    )
    return cursor.fetchone()


def _has_block(cursor, first_user_id, second_user_id):
    cursor.execute(
        """
        SELECT 1
        FROM user_blocks
        WHERE (blocker_user_id = %s AND blocked_user_id = %s)
           OR (blocker_user_id = %s AND blocked_user_id = %s)
        LIMIT 1
        FOR UPDATE
        """,
        (first_user_id, second_user_id, second_user_id, first_user_id),
    )
    return cursor.fetchone() is not None


@requests_bp.get("")
@login_required
def list_requests():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT cr.request_id, cr.trip_id, cr.requester_user_id,
                   cr.request_status, cr.message, cr.created_at, cr.responded_at,
                   requester.full_name AS requester_name,
                   owner.user_id AS owner_user_id, owner.full_name AS owner_name,
                   COALESCE(origin.display_name, origin.city) AS origin_city, COALESCE(destination.display_name, destination.city) AS destination_city,
                   t.departure_at, t.trip_status AS trip_status,
                   CASE WHEN EXISTS (
                       SELECT 1 FROM user_blocks AS b
                       WHERE (b.blocker_user_id = cr.requester_user_id AND b.blocked_user_id = owner.user_id)
                          OR (b.blocker_user_id = owner.user_id AND b.blocked_user_id = cr.requester_user_id)
                   ) THEN 1 ELSE 0 END AS participants_blocked,
                   CASE WHEN cr.requester_user_id = %s THEN 'outgoing' ELSE 'incoming' END AS direction
            FROM connection_requests AS cr
            JOIN trips AS t ON t.trip_id = cr.trip_id
            JOIN users AS requester ON requester.user_id = cr.requester_user_id
            JOIN users AS owner ON owner.user_id = t.owner_user_id
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            WHERE cr.requester_user_id = %s OR t.owner_user_id = %s
            ORDER BY cr.created_at DESC, cr.request_id DESC
            """,
            (current_user.user_id, current_user.user_id, current_user.user_id),
        )
        requests = cursor.fetchall()
        # Owners decide on incoming requests; show who has a track record.
        ratings = rating_summaries(cursor, [item["requester_user_id"] for item in requests])
        for item in requests:
            item["requester_rating"] = ratings.get(int(item["requester_user_id"]))
        cursor.execute(
            """
            SELECT o.offer_id,o.trip_id,o.response_status,o.created_at,
                   t.trip_status,COALESCE(origin.display_name,origin.city) AS origin_city,
                   COALESCE(destination.display_name,destination.city) AS destination_city,
                   passenger.full_name AS passenger_name
            FROM trip_replacement_offers o
            JOIN trips t ON t.trip_id=o.trip_id
            JOIN users passenger ON passenger.user_id=o.passenger_user_id
            JOIN locations origin ON origin.location_id=t.origin_location_id
            JOIN locations destination ON destination.location_id=t.destination_location_id
            WHERE o.passenger_user_id=%s
            ORDER BY o.created_at DESC,o.offer_id DESC
            """,
            (current_user.user_id,),
        )
        replacement_offers = cursor.fetchall()
        cursor.execute(
            """
            SELECT notification_id,trip_id,notification_type,title,message,created_at,read_at
            FROM user_notifications
            WHERE user_id=%s
            ORDER BY created_at DESC,notification_id DESC
            LIMIT 30
            """,
            (current_user.user_id,),
        )
        notifications = cursor.fetchall()
    finally:
        cursor.close()
    return render_template(
        "requests/list.html",requests=requests,
        replacement_offers=replacement_offers,notifications=notifications,
    )


@requests_bp.post("/trips/<int:trip_id>")
@login_required
def create_request(trip_id):
    message = request.form.get("message", "").strip()
    if len(message) > 500:
        flash("A request message cannot exceed 500 characters.", "error")
        return redirect(url_for("trips.trip_detail", trip_id=trip_id))

    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        trip = _lock_trip(cursor, trip_id)
        if (
            trip is None
            or trip["owner_user_id"] == current_user.user_id
            or trip["trip_status"] != "open"
            or not trip["listing_active"]
            or trip["seats_available"] < 1
            or _has_block(cursor, current_user.user_id, trip["owner_user_id"])
        ):
            connection.rollback()
            abort(404)
        if not has_compatible_trip(cursor, trip_id, current_user.user_id):
            connection.rollback()
            flash("You can request only a trip compatible with one of your active Dhaka road routes.", "error")
            return redirect(url_for("trips.trip_detail", trip_id=trip_id))

        cursor.execute(
            """
            SELECT request_id, request_status
            FROM connection_requests
            WHERE trip_id = %s AND requester_user_id = %s
            FOR UPDATE
            """,
            (trip_id, current_user.user_id),
        )
        existing = cursor.fetchone()
        if existing and existing["request_status"] in ("pending", "accepted"):
            connection.rollback()
            abort(409)

        if existing:
            cursor.execute(
                """
                UPDATE connection_requests
                SET request_status = 'pending', message = %s,
                    created_at = CURRENT_TIMESTAMP, responded_at = NULL
                WHERE request_id = %s
                """,
                (message or None, existing["request_id"]),
            )
        else:
            cursor.execute(
                """
                INSERT INTO connection_requests (trip_id, requester_user_id, message)
                VALUES (%s, %s, %s)
                """,
                (trip_id, current_user.user_id, message or None),
            )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Connection request creation failed: %s", type(exc).__name__)
        flash("Your request could not be sent. Please try again.", "error")
        return redirect(url_for("trips.trip_detail", trip_id=trip_id))
    finally:
        cursor.close()

    flash("Your connection request has been sent.", "success")
    return redirect(url_for("connection_requests.list_requests"))


def _change_request_status(request_id, new_status):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            "SELECT trip_id FROM connection_requests WHERE request_id = %s",
            (request_id,),
        )
        reference = cursor.fetchone()
        if reference is None:
            connection.rollback()
            abort(404)

        trip = _lock_trip(cursor, reference["trip_id"])
        cursor.execute(
            """
            SELECT request_id, trip_id, requester_user_id, request_status
            FROM connection_requests
            WHERE request_id = %s
            FOR UPDATE
            """,
            (request_id,),
        )
        item = cursor.fetchone()
        if item is None or item["request_status"] != "pending":
            connection.rollback()
            abort(404)

        if new_status in ("accepted", "declined"):
            if trip is None or trip["owner_user_id"] != current_user.user_id:
                connection.rollback()
                abort(404)
            if new_status == "accepted":
                if trip["trip_status"] != "open" or not trip["listing_active"] or trip["seats_available"] < 1:
                    connection.rollback()
                    abort(409)
                if _has_block(cursor, current_user.user_id, item["requester_user_id"]):
                    connection.rollback()
                    abort(404)
                source_trip_id = find_compatible_trip_id(cursor, item["trip_id"], item["requester_user_id"])
                if source_trip_id is None:
                    connection.rollback()
                    abort(409)
                remaining = trip["seats_available"] - 1
                cursor.execute(
                    "INSERT INTO trip_participants (trip_id,user_id,participant_role,source_trip_id) VALUES (%s,%s,'passenger',%s)",
                    (item["trip_id"],item["requester_user_id"],source_trip_id),
                )
                cursor.execute("INSERT INTO user_trip_history (user_id,trip_id) VALUES (%s,%s)", (item["requester_user_id"],item["trip_id"]))
                cursor.execute(
                    """
                    UPDATE trips
                    SET seats_available = %s,
                        trip_status = %s
                    WHERE trip_id = %s
                    """,
                    (remaining, "full" if remaining == 0 else "open", item["trip_id"]),
                )
        elif new_status == "cancelled":
            if item["requester_user_id"] != current_user.user_id:
                connection.rollback()
                abort(404)
        else:
            connection.rollback()
            abort(400)

        cursor.execute(
            """
            UPDATE connection_requests
            SET request_status = %s, responded_at = CURRENT_TIMESTAMP
            WHERE request_id = %s AND request_status = 'pending'
            """,
            (new_status, request_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            abort(409)
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Connection request update failed: %s", type(exc).__name__)
        flash("The request could not be updated. Please try again.", "error")
        return redirect(url_for("connection_requests.list_requests"))
    finally:
        cursor.close()

    messages = {
        "accepted": "Connection request accepted. One seat has been reserved.",
        "declined": "Connection request declined.",
        "cancelled": "Your pending request has been cancelled.",
    }
    flash(messages[new_status], "success")
    return redirect(url_for("connection_requests.list_requests"))


@requests_bp.post("/<int:request_id>/accept")
@login_required
def accept_request(request_id):
    return _change_request_status(request_id, "accepted")


@requests_bp.post("/<int:request_id>/decline")
@login_required
def decline_request(request_id):
    return _change_request_status(request_id, "declined")


@requests_bp.post("/<int:request_id>/cancel")
@login_required
def cancel_request(request_id):
    return _change_request_status(request_id, "cancelled")


@requests_bp.post("/replacements/<int:offer_id>/<decision>")
@login_required
def respond_to_replacement_offer(offer_id, decision):
    if decision not in {"opt_in","opt_out"}:
        abort(400)
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    outcome = "waiting"
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute("SELECT trip_id FROM trip_replacement_offers WHERE offer_id=%s",(offer_id,))
        offer_stub = cursor.fetchone()
        if not offer_stub:
            connection.rollback()
            abort(404)
        cursor.execute(
            """
            SELECT trip_id,owner_user_id,origin_location_id,departure_at,vehicle_mode,
                   trip_status,offering_own_vehicle
            FROM trips WHERE trip_id=%s FOR UPDATE
            """,
            (offer_stub["trip_id"],),
        )
        trip = cursor.fetchone()
        cursor.execute(
            """
            SELECT offer_id,trip_id,passenger_user_id,response_status
            FROM trip_replacement_offers
            WHERE offer_id=%s
            FOR UPDATE
            """,
            (offer_id,),
        )
        offer = cursor.fetchone()
        if not offer or offer["passenger_user_id"] != current_user.user_id or offer["response_status"] != "pending":
            connection.rollback()
            abort(404)
        if not trip or trip["trip_status"] != "cancelled":
            connection.rollback()
            abort(409)
        cursor.execute(
            """
            UPDATE trip_replacement_offers
            SET response_status=%s,responded_at=CURRENT_TIMESTAMP
            WHERE offer_id=%s AND response_status='pending'
            """,
            (decision,offer_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            abort(409)
        cursor.execute(
            "UPDATE user_notifications SET read_at=COALESCE(read_at,CURRENT_TIMESTAMP) "
            "WHERE user_id=%s AND trip_id=%s AND notification_type='replacement_offer'",
            (current_user.user_id,offer["trip_id"]),
        )
        cursor.execute(
            "SELECT COUNT(*) AS pending_count FROM trip_replacement_offers "
            "WHERE trip_id=%s AND response_status='pending'",
            (offer["trip_id"],),
        )
        if int(cursor.fetchone()["pending_count"]) == 0:
            outcome = finalize_replacement(
                cursor,trip,
                route_corridor_m=current_app.config.get("ROUTE_MATCH_CORRIDOR_M",250),
                origin_radius_m=current_app.config.get("ORIGIN_MATCH_RADIUS_M",1000),
            )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Replacement response failed: %s", type(exc).__name__)
        flash("Your replacement-search response could not be saved. Please try again.", "error")
        return redirect(url_for("connection_requests.list_requests"))
    except Exception:
        connection.rollback()
        raise
    finally:
        cursor.close()

    if outcome == "waiting":
        flash("Your response was saved. The replacement search will continue after every confirmed passenger responds.", "success")
    elif outcome == "selected":
        flash("A compatible replacement owner was selected. Remaining opted-in passengers keep their booked seats.", "success")
    elif outcome == "no_route":
        flash("No volunteer route fits every opted-in passenger, so the trip remains cancelled.", "warning")
    elif outcome == "no_volunteers":
        flash("No passenger opted in. The trip remains cancelled.", "warning")
    return redirect(url_for("connection_requests.list_requests"))
