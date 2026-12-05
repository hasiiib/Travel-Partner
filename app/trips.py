from datetime import datetime

import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .db import get_db

trips_bp = Blueprint("trips", __name__, url_prefix="/trips")


def load_locations():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("SELECT location_id, city, region, country FROM locations ORDER BY country, region, city")
        return cursor.fetchall()
    finally:
        cursor.close()


def _render_trip_form(locations, status=200):
    return render_template("trips/new.html", locations=locations), status


@trips_bp.get("")
@login_required
def list_trips():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.owner_user_id, owner.full_name AS owner_name,
                   origin.city AS origin_city, destination.city AS destination_city,
                   t.departure_at, t.seats_available, t.trip_status
            FROM trips AS t
            JOIN users AS owner ON owner.user_id = t.owner_user_id
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            WHERE t.trip_status = 'open'
            ORDER BY t.departure_at, t.trip_id
            """
        )
        trips = cursor.fetchall()
    finally:
        cursor.close()
    return render_template("trips/list.html", trips=trips)


@trips_bp.route("/new", methods=["GET", "POST"])
@login_required
def create_trip():
    try:
        locations = load_locations()
    except mysql.connector.Error as exc:
        current_app.logger.warning("Trip location lookup failed: %s", type(exc).__name__)
        flash("Locations are temporarily unavailable.", "error")
        return _render_trip_form([], 503)

    if request.method == "GET":
        return _render_trip_form(locations)

    try:
        origin_id = int(request.form.get("origin_location_id", ""))
        destination_id = int(request.form.get("destination_location_id", ""))
        intermediate_ids = []
        for field in ("stop_1", "stop_2", "stop_3"):
            raw_value = request.form.get(field, "").strip()
            if raw_value:
                intermediate_ids.append(int(raw_value))
        seats_available = int(request.form.get("seats_available", ""))
        departure_at = datetime.strptime(request.form.get("departure_at", "").strip(), "%Y-%m-%dT%H:%M")
    except (TypeError, ValueError):
        flash("Complete the required trip fields using valid values.", "error")
        return _render_trip_form(locations, 400)

    notes = request.form.get("notes", "").strip()
    valid_location_ids = {int(location["location_id"]) for location in locations}
    route_location_ids = [origin_id, *intermediate_ids, destination_id]

    if origin_id == destination_id:
        flash("Starting point and final destination must be different.", "error")
        return _render_trip_form(locations, 400)
    if len(route_location_ids) != len(set(route_location_ids)):
        flash("A location can appear only once in a trip route.", "error")
        return _render_trip_form(locations, 400)
    if any(location_id not in valid_location_ids for location_id in route_location_ids):
        flash("Choose locations from the available list.", "error")
        return _render_trip_form(locations, 400)
    if not 1 <= seats_available <= 20:
        flash("Available seats must be between 1 and 20.", "error")
        return _render_trip_form(locations, 400)
    if departure_at <= datetime.now():
        flash("Departure must be in the future.", "error")
        return _render_trip_form(locations, 400)
    if len(notes) > 500:
        flash("Trip notes cannot exceed 500 characters.", "error")
        return _render_trip_form(locations, 400)

    connection = get_db()
    cursor = connection.cursor()
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            """
            INSERT INTO trips (
                owner_user_id, origin_location_id, destination_location_id,
                departure_at, seats_available, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (current_user.user_id, origin_id, destination_id, departure_at, seats_available, notes or None),
        )
        trip_id = cursor.lastrowid
        ordered_stops = [(origin_id, "origin")]
        ordered_stops.extend((value, "intermediate") for value in intermediate_ids)
        ordered_stops.append((destination_id, "destination"))
        cursor.executemany(
            """
            INSERT INTO trip_stops (trip_id, location_id, stop_order, stop_type)
            VALUES (%s, %s, %s, %s)
            """,
            [
                (trip_id, location_id, stop_order, stop_type)
                for stop_order, (location_id, stop_type) in enumerate(ordered_stops, start=1)
            ],
        )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip creation failed: %s", type(exc).__name__)
        flash("The trip could not be saved. Check the route and try again.", "error")
        return _render_trip_form(locations, 400)
    finally:
        cursor.close()

    flash("Your trip and ordered route have been created.", "success")
    return redirect(url_for("trips.trip_detail", trip_id=trip_id))


@trips_bp.get("/<int:trip_id>")
@login_required
def trip_detail(trip_id):
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.owner_user_id, owner.full_name AS owner_name,
                   origin.city AS origin_city, destination.city AS destination_city,
                   t.departure_at, t.seats_available, t.trip_status, t.notes
            FROM trips AS t
            JOIN users AS owner ON owner.user_id = t.owner_user_id
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            WHERE t.trip_id = %s
            """,
            (trip_id,),
        )
        trip = cursor.fetchone()
        if trip is None:
            abort(404)
        cursor.execute(
            """
            SELECT ts.stop_order, ts.stop_type, ts.estimated_arrival,
                   l.city, l.region, l.country
            FROM trip_stops AS ts
            JOIN locations AS l ON l.location_id = ts.location_id
            WHERE ts.trip_id = %s
            ORDER BY ts.stop_order
            """,
            (trip_id,),
        )
        stops = cursor.fetchall()
    finally:
        cursor.close()
    return render_template("trips/detail.html", trip=trip, stops=stops)


@trips_bp.post("/<int:trip_id>/cancel")
@login_required
def cancel_trip(trip_id):
    connection = get_db()
    cursor = connection.cursor()
    try:
        cursor.execute(
            """
            UPDATE trips
            SET trip_status = 'cancelled', seats_available = 0
            WHERE trip_id = %s
              AND owner_user_id = %s
              AND trip_status IN ('open', 'full')
            """,
            (trip_id, current_user.user_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            abort(404)
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip cancellation failed: %s", type(exc).__name__)
        flash("The trip could not be cancelled. Try again.", "error")
        return redirect(url_for("trips.trip_detail", trip_id=trip_id))
    finally:
        cursor.close()

    flash("Your trip has been cancelled.", "success")
    return redirect(url_for("trips.trip_detail", trip_id=trip_id))
