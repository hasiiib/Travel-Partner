from datetime import datetime
import json

import mysql.connector
from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from .db import get_db
from .mapping_service import MappingProviderError, geocode_address, route_geojson
from .route_matching_service import match_route_geometries

trips_bp = Blueprint("trips", __name__, url_prefix="/trips")


def load_locations():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("SELECT location_id, city, region, country, display_name, latitude, longitude FROM locations ORDER BY country, region, city")
        return cursor.fetchall()
    finally:
        cursor.close()



def _build_route_geometry(route_location_ids, locations):
    """Calculate a road route before opening the trip-creation transaction."""
    provider = current_app.config.get("MAP_PROVIDER", "geoapify")
    if provider == "geoapify" and not current_app.config.get("GEOAPIFY_API_KEY"):
        return None
    if provider not in {"geoapify", "local"}:
        return None

    by_id = {int(item["location_id"]): item for item in locations}
    waypoints = []
    for location_id in route_location_ids:
        location = by_id[location_id]
        if location.get("latitude") is not None and location.get("longitude") is not None:
            waypoints.append({"lat": float(location["latitude"]), "lon": float(location["longitude"])})
            continue
        address = ", ".join(
            part for part in (location["city"], location.get("region"), location["country"]) if part
        )
        results = geocode_address(address, limit=1)
        if not results:
            raise MappingProviderError(f"Could not locate {location['city']} on the map.")
        waypoints.append({"lat": results[0]["lat"], "lon": results[0]["lon"]})

    response = route_geojson(waypoints, mode="drive")
    feature = response["features"][0]
    return {
        "geometry": feature["geometry"],
        "distance_m": response.get("summary", {}).get("distance_m"),
        "duration_s": response.get("summary", {}).get("duration_s"),
    }


def _decode_route_geometry(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, (str, bytes, bytearray)):
        return json.loads(value)
    raise ValueError("stored route geometry is missing or invalid")


def _render_trip_form(locations, status=200):
    return render_template(
        "trips/new.html",
        locations=locations,
        map_tile_url=current_app.config.get("MAP_TILE_URL"),
        map_tile_attribution=current_app.config.get("MAP_TILE_ATTRIBUTION"),
    ), status


@trips_bp.get("")
@login_required
def list_trips():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.owner_user_id, owner.full_name AS owner_name,
                   COALESCE(origin.display_name, origin.city) AS origin_city, COALESCE(destination.display_name, destination.city) AS destination_city,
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

    try:
        route_data = _build_route_geometry(route_location_ids, locations)
    except (MappingProviderError, ValueError) as exc:
        current_app.logger.info("Trip road route could not be calculated: %s", type(exc).__name__)
        flash("A road route could not be calculated for these locations. Check the selected places and try again.", "error")
        return _render_trip_form(locations, 503)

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
        if route_data:
            cursor.execute(
                """
                INSERT INTO trip_route_geometry
                    (trip_id, provider, profile, geometry_json, distance_m, duration_s)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    trip_id, current_app.config.get("MAP_PROVIDER", "geoapify"), "drive", json.dumps(route_data["geometry"]),
                    route_data["distance_m"], route_data["duration_s"],
                ),
            )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip creation failed: %s", type(exc).__name__)
        flash("The trip could not be saved. Check the route and try again.", "error")
        return _render_trip_form(locations, 400)
    finally:
        cursor.close()

    if route_data:
        flash("Your trip and road route have been saved.", "success")
    else:
        flash("Your trip was saved. Add a Geoapify API key to enable road-route matching.", "warning")
    return redirect(url_for("trips.trip_detail", trip_id=trip_id))


@trips_bp.get("/<int:trip_id>")
@login_required
def trip_detail(trip_id):
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.owner_user_id, owner.full_name AS owner_name,
                   COALESCE(origin.display_name, origin.city) AS origin_city, COALESCE(destination.display_name, destination.city) AS destination_city,
                   t.departure_at, t.seats_available, t.trip_status, t.notes,
                   route.geometry_json AS route_geometry,
                   route.provider AS route_provider,
                   route.distance_m AS route_distance_m,
                   route.duration_s AS route_duration_s
            FROM trips AS t
            JOIN users AS owner ON owner.user_id = t.owner_user_id
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            LEFT JOIN trip_route_geometry AS route ON route.trip_id = t.trip_id
            WHERE t.trip_id = %s
            """,
            (trip_id,),
        )
        trip = cursor.fetchone()
        if trip is None:
            abort(404)
        try:
            trip["route_geometry_data"] = (
                _decode_route_geometry(trip["route_geometry"]) if trip["route_geometry"] else None
            )
        except (TypeError, ValueError, json.JSONDecodeError):
            trip["route_geometry_data"] = None
        cursor.execute(
            """
            SELECT ts.stop_order, ts.stop_type, ts.estimated_arrival,
                   COALESCE(l.display_name, l.city) AS city, l.region, l.country
            FROM trip_stops AS ts
            JOIN locations AS l ON l.location_id = ts.location_id
            WHERE ts.trip_id = %s
            ORDER BY ts.stop_order
            """,
            (trip_id,),
        )
        stops = cursor.fetchall()
        i_blocked = False
        blocked_by_owner = False
        cursor.execute(
            "SELECT EXISTS(SELECT 1 FROM connection_requests WHERE trip_id = %s AND request_status = 'accepted') AS has_accepted",
            (trip_id,),
        )
        has_accepted = bool(cursor.fetchone()["has_accepted"])
        if trip["owner_user_id"] != current_user.user_id:
            cursor.execute(
                """
                SELECT
                    EXISTS(SELECT 1 FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s) AS i_blocked,
                    EXISTS(SELECT 1 FROM user_blocks WHERE blocker_user_id = %s AND blocked_user_id = %s) AS blocked_by_owner
                """,
                (current_user.user_id, trip["owner_user_id"], trip["owner_user_id"], current_user.user_id),
            )
            block_state = cursor.fetchone()
            i_blocked = bool(block_state["i_blocked"])
            blocked_by_owner = bool(block_state["blocked_by_owner"])
    finally:
        cursor.close()
    return render_template(
        "trips/detail.html", trip=trip, stops=stops,
        i_blocked=i_blocked, blocked_by_owner=blocked_by_owner,
        has_accepted=has_accepted,
    )


@trips_bp.route("/<int:trip_id>/edit", methods=["GET", "POST"])
@login_required
def edit_trip(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        if request.method == "GET":
            cursor.execute(
                """
                SELECT trip_id, owner_user_id, departure_at, seats_available, notes, trip_status
                FROM trips
                WHERE trip_id = %s AND owner_user_id = %s AND trip_status IN ('open', 'full')
                """,
                (trip_id, current_user.user_id),
            )
            trip = cursor.fetchone()
            if trip is None:
                abort(404)
            cursor.execute(
                "SELECT EXISTS(SELECT 1 FROM connection_requests WHERE trip_id = %s AND request_status = 'accepted') AS has_accepted",
                (trip_id,),
            )
            if cursor.fetchone()["has_accepted"]:
                abort(409)
            return render_template("trips/edit.html", trip=trip)

        try:
            departure_at = datetime.strptime(request.form.get("departure_at", "").strip(), "%Y-%m-%dT%H:%M")
            seats_available = int(request.form.get("seats_available", ""))
        except (TypeError, ValueError):
            flash("Enter a valid departure date/time and available-seat count.", "error")
            return redirect(url_for("trips.trip_detail", trip_id=trip_id))

        notes = request.form.get("notes", "").strip()
        if departure_at <= datetime.now() or not 0 <= seats_available <= 20 or len(notes) > 500:
            flash("Departure must be in the future, seats must be 0–20, and notes must be at most 500 characters.", "error")
            return redirect(url_for("trips.trip_detail", trip_id=trip_id))

        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            """
            SELECT departure_at, trip_status
            FROM trips
            WHERE trip_id = %s AND owner_user_id = %s
            FOR UPDATE
            """,
            (trip_id, current_user.user_id),
        )
        current_trip = cursor.fetchone()
        if current_trip is None or current_trip["trip_status"] not in ("open", "full"):
            connection.rollback()
            abort(404)

        cursor.execute(
            "SELECT 1 FROM connection_requests WHERE trip_id = %s AND request_status = 'accepted' LIMIT 1 FOR UPDATE",
            (trip_id,),
        )
        if cursor.fetchone():
            connection.rollback()
            abort(409)

        departure_changed = departure_at != current_trip["departure_at"]
        cursor.execute(
            """
            UPDATE trips
            SET departure_at = %s,
                seats_available = %s,
                trip_status = %s,
                notes = %s
            WHERE trip_id = %s AND owner_user_id = %s
            """,
            (
                departure_at,
                seats_available,
                "full" if seats_available == 0 else "open",
                notes or None,
                trip_id,
                current_user.user_id,
            ),
        )
        cancelled_pending = 0
        if departure_changed or seats_available == 0:
            cursor.execute(
                """
                UPDATE connection_requests
                SET request_status = 'cancelled', responded_at = CURRENT_TIMESTAMP
                WHERE trip_id = %s AND request_status = 'pending'
                """,
                (trip_id,),
            )
            cancelled_pending = cursor.rowcount
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip update failed: %s", type(exc).__name__)
        flash("The trip could not be updated. Check the values and try again.", "error")
        return redirect(url_for("trips.trip_detail", trip_id=trip_id))
    finally:
        cursor.close()

    if cancelled_pending:
        flash("Trip updated. Pending requests were cancelled because the departure or availability changed.", "success")
    elif seats_available == 0:
        flash("Trip marked as full.", "success")
    else:
        flash("Trip details updated.", "success")
    return redirect(url_for("trips.trip_detail", trip_id=trip_id))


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
        cursor.execute(
            """
            UPDATE connection_requests
            SET request_status = 'cancelled', responded_at = CURRENT_TIMESTAMP
            WHERE trip_id = %s AND request_status IN ('pending', 'accepted')
            """,
            (trip_id,),
        )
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


@trips_bp.get("/<int:trip_id>/matches")
@login_required
def trip_matches(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.origin_location_id, t.destination_location_id,
                   t.departure_at, COALESCE(origin.display_name, origin.city) AS origin_city,
                   COALESCE(destination.display_name, destination.city) AS destination_city,
                   route.geometry_json AS route_geometry
            FROM trips AS t
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            LEFT JOIN trip_route_geometry AS route ON route.trip_id = t.trip_id
            WHERE t.trip_id = %s
              AND t.owner_user_id = %s
              AND t.trip_status = 'open'
              AND t.seats_available > 0
            """,
            (trip_id, current_user.user_id),
        )
        my_trip = cursor.fetchone()
        if my_trip is None:
            abort(404)

        candidates = []
        if my_trip["route_geometry"]:
            cursor.execute(
                """
                SELECT candidate.trip_id,
                       candidate.owner_user_id,
                       candidate_owner.full_name AS candidate_name,
                       candidate.origin_location_id,
                       candidate.destination_location_id,
                       COALESCE(matched_location.display_name, matched_location.city) AS destination_city,
                       candidate.departure_at,
                       candidate.seats_available,
                       candidate_route.geometry_json AS route_geometry
                FROM trips AS candidate
                JOIN users AS candidate_owner
                  ON candidate_owner.user_id = candidate.owner_user_id
                 AND candidate_owner.account_status = 'active'
                JOIN locations AS matched_location
                  ON matched_location.location_id = candidate.destination_location_id
                JOIN trip_route_geometry AS candidate_route
                  ON candidate_route.trip_id = candidate.trip_id
                WHERE candidate.origin_location_id = %s
                  AND candidate.trip_status = 'open'
                  AND candidate.seats_available > 0
                  AND candidate.owner_user_id <> %s
                  AND ABS(TIMESTAMPDIFF(MINUTE, %s, candidate.departure_at)) <= 180
                  AND NOT EXISTS (
                      SELECT 1
                      FROM user_blocks AS b
                      WHERE (b.blocker_user_id = %s AND b.blocked_user_id = candidate.owner_user_id)
                         OR (b.blocker_user_id = candidate.owner_user_id AND b.blocked_user_id = %s)
                  )
                ORDER BY ABS(TIMESTAMPDIFF(MINUTE, %s, candidate.departure_at)),
                         candidate.trip_id
                """,
                (
                    my_trip["origin_location_id"],
                    current_user.user_id,
                    my_trip["departure_at"],
                    current_user.user_id,
                    current_user.user_id,
                    my_trip["departure_at"],
                ),
            )
            candidates = cursor.fetchall()
    finally:
        cursor.close()

    matches = []
    my_geometry = None
    if my_trip["route_geometry"]:
        try:
            my_geometry = _decode_route_geometry(my_trip["route_geometry"])
        except (TypeError, ValueError, json.JSONDecodeError):
            my_geometry = None

        if my_geometry:
            for candidate in candidates:
                try:
                    candidate_geometry = _decode_route_geometry(candidate["route_geometry"])
                    overlaps = match_route_geometries(
                        my_trip["origin_location_id"],
                        my_geometry,
                        candidate["origin_location_id"],
                        candidate_geometry,
                        corridor_m=current_app.config.get("ROUTE_MATCH_CORRIDOR_M", 250),
                    )
                except (TypeError, ValueError, json.JSONDecodeError):
                    continue
                if not overlaps:
                    continue

                overlap = min(overlaps, key=lambda item: item.projection.distance_m)
                distance = round(overlap.projection.distance_m)
                progress = (
                    round(100 * overlap.projection.along_route_m / overlap.projection.route_length_m)
                    if overlap.projection.route_length_m else 0
                )
                match = dict(candidate)
                match.pop("destination_location_id", None)
                match["route_geometry_data"] = candidate_geometry
                match["match_point"] = list(overlap.leave_point)
                match["route_offset_m"] = distance
                match["route_progress_percent"] = progress
                if overlap.destination_owner == "B":
                    match["matched_destination"] = candidate["destination_city"]
                    match["match_direction"] = "Their destination is along your route"
                    match["match_explanation"] = (
                        f"{candidate['destination_city']} is about {distance} m from your planned road route. "
                        "You can share the journey from the common starting point and separate near their destination."
                    )
                    match["route_owner_label"] = "Your route"
                else:
                    match["matched_destination"] = my_trip["destination_city"]
                    match["match_direction"] = "Your destination is along their route"
                    match["match_explanation"] = (
                        f"Your destination, {my_trip['destination_city']}, is about {distance} m from their planned road route. "
                        "You can travel together from the common starting point and separate near your destination."
                    )
                    match["route_owner_label"] = "Their route"
                matches.append(match)

    matches.sort(
        key=lambda item: (
            abs((item["departure_at"] - my_trip["departure_at"]).total_seconds()),
            item["route_offset_m"],
            item["trip_id"],
        )
    )
    return render_template(
        "trips/matches.html",
        trip=my_trip,
        matches=matches,
        route_ready=bool(my_geometry),
        own_route_geometry=my_geometry,
        map_tile_url=current_app.config.get("MAP_TILE_URL"),
        map_tile_attribution=current_app.config.get("MAP_TILE_ATTRIBUTION"),
    )
