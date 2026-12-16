import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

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

from .clock import service_now
from .db import get_db
from .dhaka_scope import is_dhaka_point
from .fare import calculate_fare_shares
from .mapping_service import MappingProviderError, geocode_address, route_geojson
from .route_eligibility import (
    find_compatible_trip_id,
    has_compatible_trip,
    user_is_woman,
    women_only_filter,
)
from .route_matching_service import match_route_geometries
from .trust import co_travellers, rating_summaries

trips_bp = Blueprint("trips", __name__, url_prefix="/trips")


def load_locations():
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("SELECT location_id, city, region, country, display_name, latitude, longitude FROM locations WHERE latitude IS NOT NULL AND longitude IS NOT NULL ORDER BY display_name, city")
        return [row for row in cursor.fetchall() if is_dhaka_point(row["latitude"], row["longitude"])]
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


def _saved_locations_for_user():
    cursor=get_db().cursor(dictionary=True)
    try:
        cursor.execute("""SELECT s.saved_location_id,s.location_id,s.category,s.custom_name,
            COALESCE(s.custom_name,CASE s.category WHEN 'home' THEN 'Home' WHEN 'university' THEN 'University' WHEN 'office' THEN 'Office' END) AS saved_as,
            COALESCE(l.display_name,l.city) AS label,l.latitude,l.longitude
            FROM saved_locations s JOIN locations l ON l.location_id=s.location_id
            WHERE s.user_id=%s ORDER BY FIELD(s.category,'home','university','office','custom'),s.custom_name""",(current_user.user_id,))
        return cursor.fetchall()
    finally:
        cursor.close()


def _render_trip_form(locations, status=200):
    try:
        cursor = get_db().cursor(dictionary=True)
        try:
            can_post_women_only = user_is_woman(cursor, current_user.user_id)
        finally:
            cursor.close()
    except mysql.connector.Error:
        can_post_women_only = False
    return render_template(
        "trips/new.html",
        can_post_women_only=can_post_women_only,
        locations=locations,
        saved_locations=_saved_locations_for_user(),
        map_tile_url=current_app.config.get("MAP_TILE_URL"),
        map_tile_attribution=current_app.config.get("MAP_TILE_ATTRIBUTION"),
    ), status


@trips_bp.get("/mine")
@login_required
def my_trips():
    """Show trips created by the signed-in traveler, including their lifecycle status."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT t.trip_id,t.departure_at,t.trip_status,t.seats_available,t.vehicle_mode,(t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP) AS listing_active,t.active_until,
                   COALESCE(origin.display_name,origin.city) AS origin_city,
                   COALESCE(destination.display_name,destination.city) AS destination_city,
                   (SELECT COUNT(*) FROM connection_requests cr
                    WHERE cr.trip_id=t.trip_id AND cr.request_status='accepted') AS booked_seats,
                   (SELECT COUNT(*) FROM connection_requests cr
                    WHERE cr.trip_id=t.trip_id AND cr.request_status='pending') AS pending_requests
            FROM trips t
            JOIN locations origin ON origin.location_id=t.origin_location_id
            JOIN locations destination ON destination.location_id=t.destination_location_id
            WHERE t.owner_user_id=%s
            ORDER BY CASE WHEN t.trip_status IN ('open','full') AND (t.listing_active=0 OR t.active_until<=CURRENT_TIMESTAMP) THEN 1 ELSE 0 END,
                     CASE t.trip_status WHEN 'open' THEN 0 WHEN 'full' THEN 1
                     WHEN 'cancelled' THEN 2 WHEN 'completed' THEN 3 ELSE 4 END,
                     t.departure_at DESC,t.trip_id DESC
        """, (current_user.user_id,))
        trips = cursor.fetchall()
    finally:
        cursor.close()
    return render_template("trips/mine.html", trips=trips, active_trip=any(t["trip_status"] in ("open", "full") and t["listing_active"] for t in trips))


@trips_bp.get("")
@login_required
def list_trips():
    """Browse trips within the pickup radius that satisfy directed-road-route matching."""
    cursor = get_db().cursor(dictionary=True)
    try:
        cursor.execute("""
            SELECT t.trip_id,t.origin_location_id,t.departure_at,t.vehicle_mode,t.fare_type,
                   t.fare_total_paisa,t.owner_share_percent,t.seats_available,
                   owner.full_name AS owner_name,
                   COALESCE(origin.display_name,origin.city) AS origin_city,
                   COALESCE(destination.display_name,destination.city) AS destination_city,
                   origin.latitude AS origin_lat,origin.longitude AS origin_lon,
                   destination.latitude AS destination_lat,destination.longitude AS destination_lon,
                   own_route.geometry_json AS route_geometry
            FROM trips t
            JOIN users owner ON owner.user_id=t.owner_user_id AND owner.account_status='active'
            JOIN locations origin ON origin.location_id=t.origin_location_id
            JOIN locations destination ON destination.location_id=t.destination_location_id
            JOIN trip_route_geometry own_route ON own_route.trip_id=t.trip_id
            WHERE t.owner_user_id=%s AND t.trip_status='open' AND t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP AND t.seats_available>0 AND t.departure_at>=CURRENT_TIMESTAMP
        """,(current_user.user_id,))
        my_trips=cursor.fetchall()
        candidates=[]
        if my_trips:
            # Candidate origins are intentionally not restricted to the same
            # location_id: different saved places can be within pickup radius.
            origin_filters = " OR ".join(
                ["ST_Distance_Sphere(POINT(origin.longitude,origin.latitude),POINT(%s,%s)) <= %s"]
                * len(my_trips)
            )
            origin_params = tuple(
                value
                for trip in my_trips
                for value in (
                    trip["origin_lon"], trip["origin_lat"],
                    current_app.config.get("ORIGIN_MATCH_RADIUS_M", 1000),
                )
            )
            cursor.execute(f"""
                SELECT c.trip_id,c.owner_user_id,c.origin_location_id,c.departure_at,c.vehicle_mode,c.women_only,
                       c.fare_type,c.fare_total_paisa,c.owner_share_percent,c.seats_available,
                       owner.full_name AS owner_name,
                       COALESCE(origin.display_name,origin.city) AS origin_city,
                       COALESCE(destination.display_name,destination.city) AS destination_city,
                       origin.latitude AS origin_lat,origin.longitude AS origin_lon,
                       destination.latitude AS destination_lat,destination.longitude AS destination_lon,
                       candidate_route.geometry_json AS route_geometry
                FROM trips c
                JOIN users owner ON owner.user_id=c.owner_user_id AND owner.account_status='active'
                JOIN locations origin ON origin.location_id=c.origin_location_id
                JOIN locations destination ON destination.location_id=c.destination_location_id
                JOIN trip_route_geometry candidate_route ON candidate_route.trip_id=c.trip_id
                WHERE ({origin_filters}) AND c.trip_status='open' AND c.listing_active=1 AND c.active_until>CURRENT_TIMESTAMP
                  AND c.seats_available>0 AND c.departure_at>=CURRENT_TIMESTAMP AND c.owner_user_id<>%s
                  AND {women_only_filter("c")}
                  AND NOT EXISTS (SELECT 1 FROM user_blocks b
                    WHERE (b.blocker_user_id=%s AND b.blocked_user_id=c.owner_user_id)
                       OR (b.blocker_user_id=c.owner_user_id AND b.blocked_user_id=%s))
                ORDER BY c.departure_at,c.trip_id
            """,(*origin_params,current_user.user_id,current_user.user_id,current_user.user_id,current_user.user_id))
            candidates=cursor.fetchall()
    finally:
        cursor.close()
    matched={}
    for mine in my_trips:
        try: mine_geometry=_decode_route_geometry(mine["route_geometry"])
        except (TypeError,ValueError,json.JSONDecodeError): continue
        if not is_dhaka_point(mine.get("origin_lat"), mine.get("origin_lon")) or not is_dhaka_point(mine.get("destination_lat"), mine.get("destination_lon")):
            continue
        for candidate in candidates:
            if not is_dhaka_point(candidate.get("origin_lat"), candidate.get("origin_lon")) or not is_dhaka_point(candidate.get("destination_lat"), candidate.get("destination_lon")):
                continue
            if candidate["vehicle_mode"] != mine["vehicle_mode"]: continue
            if abs((candidate["departure_at"]-mine["departure_at"]).total_seconds())>10800: continue
            try:
                candidate_geometry=_decode_route_geometry(candidate["route_geometry"])
                overlaps=match_route_geometries(mine["origin_location_id"],mine_geometry,
                    candidate["origin_location_id"],candidate_geometry,
                    corridor_m=current_app.config.get("ROUTE_MATCH_CORRIDOR_M",250),
                    origin_a=(mine["origin_lat"],mine["origin_lon"]),
                    origin_b=(candidate["origin_lat"],candidate["origin_lon"]),
                    origin_radius_m=current_app.config.get("ORIGIN_MATCH_RADIUS_M",1000))
            except (TypeError,ValueError,json.JSONDecodeError): continue
            if not overlaps: continue
            overlap=min(overlaps,key=lambda item:item.projection.distance_m)
            item=dict(candidate)
            item["route_offset_m"]=round(overlap.projection.distance_m)
            if overlap.destination_owner == "B":
                item["matched_destination"] = candidate["destination_city"]
                item["match_direction"] = "Their destination is along your route"
                item["match_explanation"] = (
                    f"{candidate['destination_city']} lies along your planned directed road route. "
                    f"You can share the journey from {candidate['origin_city']} and separate near that destination "
                    f"(route offset about {item['route_offset_m']} m)."
                )
            else:
                item["matched_destination"] = mine["destination_city"]
                item["match_direction"] = "Your destination is along their route"
                item["match_explanation"] = (
                    f"Your destination, {mine['destination_city']}, lies along their planned directed road route. "
                    f"You can share the journey from {candidate['origin_city']} and separate near your destination "
                    f"(route offset about {item['route_offset_m']} m)."
                )
            previous=matched.get(candidate["trip_id"])
            if previous is None or item["route_offset_m"]<previous["route_offset_m"]:
                matched[candidate["trip_id"]]=item
    trips=sorted(matched.values(),key=lambda item:(item["route_offset_m"],item["departure_at"],item["trip_id"]))
    _attach_ratings(trips, "owner_user_id", "owner_rating")
    return render_template("trips/list.html",trips=trips)


def _attach_ratings(items, user_key, target_key):
    """Add each item's rating summary for ``item[user_key]`` (None when unrated)."""
    if not items:
        return
    cursor = get_db().cursor(dictionary=True)
    try:
        ratings = rating_summaries(cursor, [item[user_key] for item in items])
    finally:
        cursor.close()
    for item in items:
        item[target_key] = ratings.get(int(item[user_key]))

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
        cursor = get_db().cursor()
        try:
            cursor.execute(
                "SELECT trip_id FROM trips WHERE owner_user_id=%s AND trip_status IN ('open','full') AND listing_active=1 AND active_until>CURRENT_TIMESTAMP ORDER BY trip_id DESC LIMIT 1",
                (current_user.user_id,),
            )
            active_trip = cursor.fetchone()
        finally:
            cursor.close()
        if active_trip:
            flash("You already have one active trip. Edit or cancel it before creating another.", "warning")
            return redirect(url_for("trips.trip_detail", trip_id=active_trip[0]))
        return _render_trip_form(locations)

    try:
        origin_id = int(request.form.get("origin_location_id", ""))
        destination_id = int(request.form.get("destination_location_id", ""))
        raw_stops = request.form.getlist("stop_ids")
        if raw_stops:
            intermediate_ids = [int(value) for value in raw_stops if value.strip()]
        else:
            # Backward compatibility with older open forms during deployment.
            intermediate_ids = [
                int(request.form[field]) for field in ("stop_1", "stop_2", "stop_3")
                if request.form.get(field, "").strip()
            ]
        seats_available = int(request.form.get("seats_available", ""))
        departure_at = datetime.strptime(request.form.get("departure_at", "").strip(), "%Y-%m-%dT%H:%M")
        vehicle_mode = request.form.get("vehicle_mode", "car").strip()
        offering_own_vehicle = request.form.get("offering_own_vehicle") == "yes"
        women_only = request.form.get("women_only") == "yes"
        fare_type = request.form.get("fare_type", "free").strip()
        fare_taka_raw = request.form.get("fare_taka", "0").strip()
        owner_share_raw = request.form.get("owner_share_percent", "").strip()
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
    if vehicle_mode not in {"rickshaw","car","bus","bike"}:
        flash("Choose a supported vehicle mode.","error")
        return _render_trip_form(locations,400)
    if vehicle_mode in {"rickshaw","bus"} and offering_own_vehicle:
        flash("Rickshaw and bus trips are passenger trips, not your own vehicle.","error")
        return _render_trip_form(locations,400)
    if fare_type not in {"free","paid"}:
        flash("Choose free or paid fare.","error")
        return _render_trip_form(locations,400)
    if women_only:
        check_cursor = get_db().cursor(dictionary=True)
        try:
            allowed = user_is_woman(check_cursor, current_user.user_id)
        finally:
            check_cursor.close()
        if not allowed:
            flash("Women-only trips can be created by travellers whose profile gender is Woman.","error")
            return _render_trip_form(locations,400)
    try:
        fare_decimal=Decimal(fare_taka_raw or "0")
        if not fare_decimal.is_finite() or fare_decimal<0 or fare_decimal>Decimal("1000000"):
            raise InvalidOperation
        if fare_decimal.as_tuple().exponent < -2:
            raise InvalidOperation
        fare_paisa=int(fare_decimal*100)
        owner_share=Decimal(owner_share_raw) if owner_share_raw else None
        if owner_share is not None and (not owner_share.is_finite() or owner_share.as_tuple().exponent < -2):
            raise InvalidOperation
    except (InvalidOperation,ValueError):
        flash("Enter a valid BDT fare and owner share.","error")
        return _render_trip_form(locations,400)
    if fare_type=="free":
        fare_paisa,owner_share=0,None
    elif fare_paisa<=0 or owner_share is None or not owner_share.is_finite() or not Decimal("0")<=owner_share<=Decimal("100"):
        flash("Paid rides need a positive BDT fare and an owner share from 0 to 100%.","error")
        return _render_trip_form(locations,400)
    if not 1 <= seats_available <= 20:
        flash("Available seats must be between 1 and 20.", "error")
        return _render_trip_form(locations, 400)
    if departure_at <= service_now():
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
        # Serialize trip creation per account so concurrent submissions cannot
        # create two active trips for the same traveler.
        cursor.execute("SELECT user_id FROM users WHERE user_id=%s FOR UPDATE", (current_user.user_id,))
        cursor.fetchone()
        cursor.execute(
            "SELECT trip_id FROM trips WHERE owner_user_id=%s AND trip_status IN ('open','full') AND listing_active=1 AND active_until>CURRENT_TIMESTAMP LIMIT 1 FOR UPDATE",
            (current_user.user_id,),
        )
        existing_active_trip = cursor.fetchone()
        if existing_active_trip:
            connection.rollback()
            flash("You already have one active trip. Edit or cancel it before creating another.", "warning")
            return redirect(url_for("trips.trip_detail", trip_id=existing_active_trip[0]))
        cursor.execute(
            """
            INSERT INTO trips (
                owner_user_id, origin_location_id, destination_location_id,
                departure_at, seats_available, notes, vehicle_mode, offering_own_vehicle,
                fare_type, fare_total_paisa, owner_share_percent, women_only, listing_active, active_until
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,1,DATE_ADD(CURRENT_TIMESTAMP, INTERVAL 1 HOUR))
            """,
            (current_user.user_id,origin_id,destination_id,departure_at,seats_available,notes or None,
             vehicle_mode,offering_own_vehicle,fare_type,fare_paisa,owner_share,women_only),
        )
        trip_id = cursor.lastrowid
        cursor.execute("INSERT INTO trip_participants (trip_id,user_id,participant_role) VALUES (%s,%s,'owner')", (trip_id,current_user.user_id))
        cursor.execute("INSERT INTO user_trip_history (user_id,trip_id) VALUES (%s,%s)", (current_user.user_id,trip_id))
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
                   t.departure_at, t.seats_available, t.trip_status, t.notes,(t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP) AS listing_active,t.active_until,
                   t.vehicle_mode,t.offering_own_vehicle,t.fare_type,t.fare_total_paisa,t.owner_share_percent,
                   t.women_only,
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
        route_compatible = False
        cursor.execute(
            "SELECT COUNT(*) AS accepted_count FROM connection_requests WHERE trip_id=%s AND request_status='accepted'",
            (trip_id,),
        )
        accepted_count = int(cursor.fetchone()["accepted_count"])
        has_accepted = accepted_count > 0
        trip["fare_shares"] = None
        if trip["fare_type"] == "paid" and accepted_count:
            shares = calculate_fare_shares(int(trip["fare_total_paisa"]), trip["owner_share_percent"], accepted_count)
            trip["fare_shares"] = {
                "owner_taka": shares["owner_paisa"] / 100,
                "passenger_taka": [amount / 100 for amount in shares["passenger_paisa"]],
            }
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
            if trip["trip_status"] == "open" and trip["seats_available"] > 0 and not i_blocked and not blocked_by_owner:
                route_compatible = has_compatible_trip(cursor, trip_id, current_user.user_id)
        owner_rating = rating_summaries(cursor, [trip["owner_user_id"]]).get(int(trip["owner_user_id"]))
        travellers = co_travellers(cursor, trip_id, current_user.user_id)
    finally:
        cursor.close()
    return render_template(
        "trips/detail.html", trip=trip, stops=stops,
        i_blocked=i_blocked, blocked_by_owner=blocked_by_owner,
        route_compatible=route_compatible, has_accepted=has_accepted,
        owner_rating=owner_rating, co_travellers=travellers,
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
                WHERE trip_id = %s AND owner_user_id = %s AND trip_status IN ('open', 'full') AND listing_active=1 AND active_until>CURRENT_TIMESTAMP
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
        if departure_at <= service_now() or not 0 <= seats_available <= 20 or len(notes) > 500:
            flash("Departure must be in the future, seats must be 0–20, and notes must be at most 500 characters.", "error")
            return redirect(url_for("trips.trip_detail", trip_id=trip_id))

        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            """
            SELECT departure_at, trip_status, listing_active,
                   (active_until > CURRENT_TIMESTAMP) AS listing_not_expired
            FROM trips
            WHERE trip_id = %s AND owner_user_id = %s
            FOR UPDATE
            """,
            (trip_id, current_user.user_id),
        )
        current_trip = cursor.fetchone()
        if current_trip is None or current_trip["trip_status"] not in ("open", "full") or not current_trip.get("listing_active") or not current_trip.get("listing_not_expired"):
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


@trips_bp.post("/<int:trip_id>/delete")
@login_required
def delete_trip(trip_id):
    """Hard-delete an unjoined trip; preserve shared history once passengers joined."""
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            "SELECT trip_id,owner_user_id FROM trips WHERE trip_id=%s FOR UPDATE",
            (trip_id,),
        )
        trip = cursor.fetchone()
        if not trip or trip["owner_user_id"] != current_user.user_id:
            connection.rollback()
            abort(404)
        cursor.execute(
            "SELECT COUNT(*) AS passenger_count FROM trip_participants "
            "WHERE trip_id=%s AND participant_role='passenger' AND participant_status='active'",
            (trip_id,),
        )
        passenger_count = int(cursor.fetchone()["passenger_count"])
        if passenger_count:
            connection.rollback()
            flash("This trip has confirmed passengers. Cancel it instead so their travel history can be preserved.", "warning")
            return redirect(url_for("trips.trip_detail", trip_id=trip_id))
        cursor.execute(
            "UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP "
            "WHERE trip_id=%s AND request_status='pending'",
            (trip_id,),
        )
        cursor.execute("DELETE FROM trips WHERE trip_id=%s AND owner_user_id=%s", (trip_id,current_user.user_id))
        if cursor.rowcount != 1:
            connection.rollback()
            abort(409)
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip deletion failed: %s", type(exc).__name__)
        flash("The trip could not be deleted. Please try again.", "error")
        return redirect(url_for("trips.my_trips"))
    finally:
        cursor.close()
    flash("Your trip was deleted.", "success")
    return redirect(url_for("trips.my_trips"))


@trips_bp.post("/<int:trip_id>/reactivate")
@login_required
def reactivate_trip(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute("SELECT user_id FROM users WHERE user_id=%s FOR UPDATE", (current_user.user_id,))
        cursor.fetchone()
        cursor.execute(
            "SELECT trip_id,trip_status,seats_available,(departure_at>CURRENT_TIMESTAMP) AS departure_future,(listing_active=1 AND active_until>CURRENT_TIMESTAMP) AS currently_active FROM trips "
            "WHERE trip_id=%s AND owner_user_id=%s FOR UPDATE",
            (trip_id,current_user.user_id),
        )
        trip = cursor.fetchone()
        if not trip or trip["trip_status"] != "open" or trip["seats_available"] < 1 or not trip["departure_future"] or trip["currently_active"]:
            connection.rollback()
            abort(409)
        cursor.execute(
            "SELECT trip_id FROM trips WHERE owner_user_id=%s AND trip_id<>%s "
            "AND trip_status IN ('open','full') AND listing_active=1 AND active_until>CURRENT_TIMESTAMP "
            "LIMIT 1 FOR UPDATE",
            (current_user.user_id,trip_id),
        )
        if cursor.fetchone():
            connection.rollback()
            flash("You already have another active trip. Let it expire or cancel it first.", "warning")
            return redirect(url_for("trips.my_trips"))
        cursor.execute(
            "UPDATE trips SET listing_active=1,active_until=DATE_ADD(CURRENT_TIMESTAMP, INTERVAL 1 HOUR) "
            "WHERE trip_id=%s AND owner_user_id=%s AND trip_status='open' AND seats_available>0",
            (trip_id,current_user.user_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            abort(409)
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip reactivation failed: %s", type(exc).__name__)
        flash("The trip could not be reactivated. Please try again.", "error")
        return redirect(url_for("trips.my_trips"))
    finally:
        cursor.close()
    flash("Your trip is active again for one hour.", "success")
    return redirect(url_for("trips.my_trips"))


@trips_bp.post("/<int:trip_id>/cancel")
@login_required
def cancel_trip(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        connection.rollback()
        connection.start_transaction()
        cursor.execute(
            "SELECT trip_id,owner_user_id,trip_status,offering_own_vehicle "
            "FROM trips WHERE trip_id=%s FOR UPDATE",
            (trip_id,),
        )
        trip = cursor.fetchone()
        if not trip or trip["owner_user_id"] != current_user.user_id or trip["trip_status"] not in ("open","full"):
            connection.rollback()
            abort(404)

        cursor.execute(
            """
            SELECT p.user_id,p.source_trip_id
            FROM trip_participants p
            JOIN connection_requests cr
              ON cr.trip_id=p.trip_id AND cr.requester_user_id=p.user_id
             AND cr.request_status='accepted'
            WHERE p.trip_id=%s AND p.participant_role='passenger'
              AND p.participant_status='active'
            FOR UPDATE
            """,
            (trip_id,),
        )
        passengers = cursor.fetchall()
        public_vehicle = not bool(trip["offering_own_vehicle"]) and bool(passengers)
        if public_vehicle:
            # Backfill source routes for passengers accepted before this
            # migration introduced trip_participants.source_trip_id.
            for passenger in passengers:
                if passenger["source_trip_id"] is None:
                    source_trip_id = find_compatible_trip_id(
                        cursor,trip_id,passenger["user_id"],allow_full_candidate=True
                    )
                    if source_trip_id is not None:
                        passenger["source_trip_id"] = source_trip_id
                        cursor.execute(
                            "UPDATE trip_participants SET source_trip_id=%s "
                            "WHERE trip_id=%s AND user_id=%s",
                            (source_trip_id,trip_id,passenger["user_id"]),
                        )

        cursor.execute(
            """
            UPDATE trips SET trip_status='cancelled',seats_available=0,listing_active=0
            WHERE trip_id=%s AND owner_user_id=%s AND trip_status IN ('open','full')
            """,
            (trip_id,current_user.user_id),
        )
        if cursor.rowcount != 1:
            connection.rollback()
            abort(409)

        cursor.execute(
            """
            UPDATE connection_requests
            SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP
            WHERE trip_id=%s AND request_status='pending'
            """,
            (trip_id,),
        )

        if public_vehicle:
            for passenger in passengers:
                cursor.execute(
                    """
                    INSERT INTO trip_replacement_offers
                        (trip_id,passenger_user_id,source_trip_id,response_status)
                    VALUES (%s,%s,%s,'pending')
                    ON DUPLICATE KEY UPDATE source_trip_id=VALUES(source_trip_id),
                        response_status='pending',responded_at=NULL,created_at=CURRENT_TIMESTAMP
                    """,
                    (trip_id,passenger["user_id"],passenger["source_trip_id"]),
                )
                cursor.execute(
                    """
                    INSERT INTO user_notifications
                        (user_id,trip_id,notification_type,title,message)
                    VALUES (%s,%s,'replacement_offer','Trip owner cancelled',
                            'The public trip owner cancelled. Choose whether you want to help find a compatible replacement owner.')
                    """,
                    (passenger["user_id"],trip_id),
                )
        else:
            cursor.execute(
                """
                UPDATE connection_requests
                SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP
                WHERE trip_id=%s AND request_status='accepted'
                """,
                (trip_id,),
            )
            cursor.execute(
                "UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP "
                "WHERE trip_id=%s AND participant_role='passenger' AND participant_status='active'",
                (trip_id,),
            )
            for passenger in passengers:
                cursor.execute(
                    """
                    INSERT INTO user_notifications
                        (user_id,trip_id,notification_type,title,message)
                    VALUES (%s,%s,'trip_cancelled','Trip cancelled',
                            'The trip owner cancelled this private-vehicle trip. No replacement owner search is available.')
                    """,
                    (passenger["user_id"],trip_id),
                )
        connection.commit()
    except mysql.connector.Error as exc:
        connection.rollback()
        current_app.logger.warning("Trip cancellation failed: %s", type(exc).__name__)
        flash("The trip could not be cancelled. Try again.", "error")
        return redirect(url_for("trips.trip_detail", trip_id=trip_id))
    finally:
        cursor.close()

    if public_vehicle:
        flash("Trip cancelled. Confirmed passengers have been notified to opt in or out of a replacement-owner search.", "success")
    else:
        flash("Your trip has been cancelled. Confirmed passengers have been notified; private trips do not get a replacement owner.", "success")
    return redirect(url_for("trips.trip_detail", trip_id=trip_id))


@trips_bp.get("/<int:trip_id>/matches")
@login_required
def trip_matches(trip_id):
    connection = get_db()
    cursor = connection.cursor(dictionary=True)
    try:
        cursor.execute(
            """
            SELECT t.trip_id, t.origin_location_id, t.destination_location_id, t.vehicle_mode,
                   t.departure_at, COALESCE(origin.display_name, origin.city) AS origin_city,
                   COALESCE(destination.display_name, destination.city) AS destination_city,
                   origin.latitude AS origin_lat,origin.longitude AS origin_lon,
                   destination.latitude AS destination_lat,destination.longitude AS destination_lon,
                   route.geometry_json AS route_geometry
            FROM trips AS t
            JOIN locations AS origin ON origin.location_id = t.origin_location_id
            JOIN locations AS destination ON destination.location_id = t.destination_location_id
            LEFT JOIN trip_route_geometry AS route ON route.trip_id = t.trip_id
            WHERE t.trip_id = %s
              AND t.owner_user_id = %s
              AND t.trip_status = 'open'
              AND t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP
              AND t.seats_available > 0
              AND t.departure_at >= CURRENT_TIMESTAMP
            """,
            (trip_id, current_user.user_id),
        )
        my_trip = cursor.fetchone()
        if my_trip is None:
            abort(404)

        candidates = []
        if (my_trip["route_geometry"]
            and is_dhaka_point(my_trip["origin_lat"], my_trip["origin_lon"])
            and is_dhaka_point(my_trip["destination_lat"], my_trip["destination_lon"])):
            cursor.execute(
                """
                SELECT candidate.trip_id,
                       candidate.owner_user_id,
                       candidate_owner.full_name AS candidate_name,
                       candidate.origin_location_id,
                       candidate.destination_location_id,candidate.vehicle_mode,
                       COALESCE(matched_location.display_name, matched_location.city) AS destination_city,
                       candidate_origin.latitude AS origin_lat,candidate_origin.longitude AS origin_lon,
                       matched_location.latitude AS destination_lat,matched_location.longitude AS destination_lon,
                       candidate.departure_at,
                       candidate.seats_available,
                       candidate.women_only,
                       candidate_route.geometry_json AS route_geometry
                FROM trips AS candidate
                JOIN users AS candidate_owner
                  ON candidate_owner.user_id = candidate.owner_user_id
                 AND candidate_owner.account_status = 'active'
                JOIN locations AS matched_location
                  ON matched_location.location_id = candidate.destination_location_id
                JOIN locations AS candidate_origin
                  ON candidate_origin.location_id = candidate.origin_location_id
                JOIN trip_route_geometry AS candidate_route
                  ON candidate_route.trip_id = candidate.trip_id
                WHERE candidate.vehicle_mode = %s
                  AND ST_Distance_Sphere(
                        POINT(candidate_origin.longitude,candidate_origin.latitude),
                        POINT(%s,%s)
                      ) <= %s
                  AND candidate.trip_status = 'open'
                  AND candidate.listing_active=1 AND candidate.active_until>CURRENT_TIMESTAMP
                  AND candidate.seats_available > 0
                  AND candidate.departure_at >= CURRENT_TIMESTAMP
                  AND candidate.owner_user_id <> %s
                  AND ABS(TIMESTAMPDIFF(MINUTE, %s, candidate.departure_at)) <= 180
                  AND (candidate.women_only = 0 OR EXISTS (
                      SELECT 1 FROM user_profiles AS wp WHERE wp.user_id = %s AND wp.gender = 'woman'))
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
                    my_trip["vehicle_mode"],
                    my_trip["origin_lon"],
                    my_trip["origin_lat"],
                    current_app.config.get("ORIGIN_MATCH_RADIUS_M", 1000),
                    current_user.user_id,
                    my_trip["departure_at"],
                    current_user.user_id,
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
                if (not is_dhaka_point(candidate["origin_lat"], candidate["origin_lon"])
                    or not is_dhaka_point(candidate["destination_lat"], candidate["destination_lon"])):
                    continue
                try:
                    candidate_geometry = _decode_route_geometry(candidate["route_geometry"])
                    overlaps = match_route_geometries(
                        my_trip["origin_location_id"],
                        my_geometry,
                        candidate["origin_location_id"],
                        candidate_geometry,
                        corridor_m=current_app.config.get("ROUTE_MATCH_CORRIDOR_M", 250),
                        origin_a=(my_trip["origin_lat"], my_trip["origin_lon"]),
                        origin_b=(candidate["origin_lat"], candidate["origin_lon"]),
                        origin_radius_m=current_app.config.get("ORIGIN_MATCH_RADIUS_M", 1000),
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
    _attach_ratings(matches, "owner_user_id", "owner_rating")
    return render_template(
        "trips/matches.html",
        trip=my_trip,
        matches=matches,
        route_ready=bool(my_geometry),
        own_route_geometry=my_geometry,
        map_tile_url=current_app.config.get("MAP_TILE_URL"),
        map_tile_attribution=current_app.config.get("MAP_TILE_ATTRIBUTION"),
    )
