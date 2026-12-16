"""Transactional public-trip replacement selection and route validation."""
import json
import secrets

from .route_matching_service import geometry_to_route_coordinates
from .route_matching import pickup_points_within_radius, project_destination_onto_route


def _decode(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    return json.loads(value)


def _notify(cursor, user_id, trip_id, notification_type, title, message):
    cursor.execute(
        """
        INSERT INTO user_notifications (user_id,trip_id,notification_type,title,message)
        VALUES (%s,%s,%s,%s,%s)
        """,
        (user_id, trip_id, notification_type, title, message),
    )


def _load_source_trip(cursor, source_trip_id):
    cursor.execute(
        """
        SELECT s.trip_id,s.owner_user_id,s.origin_location_id,s.destination_location_id,
               s.departure_at,s.vehicle_mode,s.seats_available,s.trip_status,
               s.listing_active,s.active_until,s.offering_own_vehicle,s.fare_type,owner.account_status,
               s.fare_total_paisa,s.owner_share_percent,s.notes,
               route.geometry_json,origin.latitude AS origin_lat,origin.longitude AS origin_lon,
               destination.latitude AS destination_lat,destination.longitude AS destination_lon,
               (s.departure_at>CURRENT_TIMESTAMP) AS departure_future,
               (s.listing_active=1 AND s.active_until>CURRENT_TIMESTAMP) AS listing_current
        FROM trips s
        JOIN users owner ON owner.user_id=s.owner_user_id
        JOIN locations origin ON origin.location_id=s.origin_location_id
        JOIN locations destination ON destination.location_id=s.destination_location_id
        LEFT JOIN trip_route_geometry route ON route.trip_id=s.trip_id
        WHERE s.trip_id=%s
        FOR UPDATE
        """,
        (source_trip_id,),
    )
    return cursor.fetchone()


def _blocked(cursor, first_user_id, second_user_id):
    cursor.execute(
        """
        SELECT 1 FROM user_blocks
        WHERE (blocker_user_id=%s AND blocked_user_id=%s)
           OR (blocker_user_id=%s AND blocked_user_id=%s)
        LIMIT 1
        """,
        (first_user_id, second_user_id, second_user_id, first_user_id),
    )
    return cursor.fetchone() is not None


def _trip_origin(cursor, trip):
    cursor.execute(
        "SELECT latitude,longitude FROM locations WHERE location_id=%s",
        (trip["origin_location_id"],),
    )
    row = cursor.fetchone()
    return (row["latitude"], row["longitude"]) if row else None


def _candidate_fits_all(cursor, candidate_offer, opt_in_offers, trip, route_corridor_m, origin_radius_m=0.0):
    candidate = _load_source_trip(cursor, candidate_offer["source_trip_id"])
    if not candidate or not candidate["geometry_json"]:
        return None
    candidate_origin = (candidate["origin_lat"], candidate["origin_lon"])
    if (
        candidate["owner_user_id"] != candidate_offer["passenger_user_id"]
        or candidate["account_status"] != "active"
        or candidate["trip_status"] != "open"
        or not candidate["listing_current"]
        or not candidate["departure_future"]
        or candidate["offering_own_vehicle"]
        or candidate["vehicle_mode"] != trip["vehicle_mode"]
        or candidate["seats_available"] <= len(opt_in_offers) - 1
        or abs((candidate["departure_at"] - trip["departure_at"]).total_seconds()) > 3 * 3600
    ):
        return None

    # Same pickup-area rule as Browse, Matches and request eligibility: a
    # nearby saved place within the configured radius is the same meetup area.
    if candidate["origin_location_id"] != trip["origin_location_id"] and not pickup_points_within_radius(
        candidate_origin, _trip_origin(cursor, trip), origin_radius_m
    ):
        return None

    cursor.execute(
        "SELECT COUNT(*) AS n FROM connection_requests WHERE trip_id=%s AND request_status IN ('accepted','pending')",
        (candidate["trip_id"],),
    )
    if int(cursor.fetchone()["n"]):
        return None

    try:
        candidate_geometry = _decode(candidate["geometry_json"])
        candidate_route = geometry_to_route_coordinates(candidate_geometry)
    except (TypeError, ValueError, json.JSONDecodeError):
        return None

    for passenger_offer in opt_in_offers:
        if passenger_offer["offer_id"] == candidate_offer["offer_id"]:
            continue
        passenger_route = _load_source_trip(cursor, passenger_offer["source_trip_id"])
        if not passenger_route:
            return None
        same_pickup = passenger_route["origin_location_id"] == candidate["origin_location_id"] or (
            pickup_points_within_radius(
                (passenger_route["origin_lat"], passenger_route["origin_lon"]),
                candidate_origin,
                origin_radius_m,
            )
        )
        if (
            not same_pickup
            or passenger_route["vehicle_mode"] != candidate["vehicle_mode"]
            or passenger_route["destination_lat"] is None
            or passenger_route["destination_lon"] is None
        ):
            return None
        try:
            projection = project_destination_onto_route(
                (float(passenger_route["destination_lat"]), float(passenger_route["destination_lon"])),
                candidate_route,
                corridor_m=route_corridor_m,
            )
        except (TypeError, ValueError):
            return None
        if projection is None:
            return None
        if _blocked(cursor, candidate_offer["passenger_user_id"], passenger_offer["passenger_user_id"]):
            return None

    # Prevent a replacement group from silently reuniting travelers who blocked
    # one another, even if both individually fit the selected owner's route.
    for i, first in enumerate(opt_in_offers):
        for second in opt_in_offers[i + 1:]:
            if _blocked(cursor, first["passenger_user_id"], second["passenger_user_id"]):
                return None
    return candidate


def finalize_replacement(cursor, trip, route_corridor_m=250, origin_radius_m=0.0):
    """Finalize after every confirmed passenger has opted in or out.

    No volunteer is selected unless their directed route contains every other
    opted-in passenger's destination. If no route fits everyone, the original
    trip stays cancelled and no passenger is silently dropped.
    """
    trip_id = trip["trip_id"]
    cursor.execute(
        """
        SELECT offer_id,passenger_user_id,source_trip_id,response_status
        FROM trip_replacement_offers
        WHERE trip_id=%s
        ORDER BY offer_id
        FOR UPDATE
        """,
        (trip_id,),
    )
    offers = cursor.fetchall()
    if not offers or any(item["response_status"] == "pending" for item in offers):
        return "waiting"

    opt_in = [item for item in offers if item["response_status"] == "opt_in"]
    if not opt_in:
        cursor.execute("UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP WHERE trip_id=%s AND request_status='accepted'",(trip_id,))
        cursor.execute(
            "UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP "
            "WHERE trip_id=%s AND participant_role='passenger' AND participant_status='active'",
            (trip_id,),
        )
        for item in offers:
            _notify(cursor,item["passenger_user_id"],trip_id,"replacement_unavailable",
                    "Trip remains cancelled","No passenger opted in to search for a replacement trip owner.")
        _notify(cursor,trip["owner_user_id"],trip_id,"replacement_unavailable",
                "Trip remains cancelled","No confirmed passenger opted in to search for a replacement owner.")
        return "no_volunteers"

    eligible = []
    for item in opt_in:
        candidate = _candidate_fits_all(cursor,item,opt_in,trip,route_corridor_m,origin_radius_m)
        if candidate:
            eligible.append((item,candidate))
    if not eligible:
        cursor.execute("UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP WHERE trip_id=%s AND request_status='accepted'",(trip_id,))
        cursor.execute(
            "UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP "
            "WHERE trip_id=%s AND participant_role='passenger' AND participant_status='active'",
            (trip_id,),
        )
        cursor.execute(
            "UPDATE trip_replacement_offers SET response_status='incompatible' "
            "WHERE trip_id=%s AND response_status='opt_in'",
            (trip_id,),
        )
        for item in offers:
            _notify(cursor,item["passenger_user_id"],trip_id,"replacement_unavailable",
                    "No compatible replacement route",
                    "No volunteer route can carry every passenger who opted in. The original trip remains cancelled.")
        _notify(cursor,trip["owner_user_id"],trip_id,"replacement_unavailable",
                "Trip remains cancelled","No compatible replacement owner route could accommodate all opted-in passengers.")
        return "no_route"

    selected_offer, source_trip = secrets.choice(eligible)
    selected_user = selected_offer["passenger_user_id"]
    remaining_offers = [item for item in opt_in if item["passenger_user_id"] != selected_user]
    remaining_count = len(remaining_offers)
    available = int(source_trip["seats_available"]) - remaining_count
    if available < 0:
        raise RuntimeError("replacement owner route has insufficient spare seats")

    cursor.execute(
        """
        SELECT stop_order,location_id,stop_type,estimated_arrival
        FROM trip_stops WHERE trip_id=%s ORDER BY stop_order
        """,
        (source_trip["trip_id"],),
    )
    new_stops = cursor.fetchall()

    cursor.execute(
        "UPDATE trip_replacement_offers SET response_status='selected' WHERE offer_id=%s",
        (selected_offer["offer_id"],),
    )
    cursor.execute(
        """
        UPDATE connection_requests cr
        JOIN trip_replacement_offers o
          ON o.trip_id=cr.trip_id AND o.passenger_user_id=cr.requester_user_id
        SET cr.request_status='cancelled',cr.responded_at=CURRENT_TIMESTAMP
        WHERE cr.trip_id=%s AND o.response_status IN ('opt_out','selected')
        """,
        (trip_id,),
    )

    # The source trip becomes inactive, preserving its own history while the
    # cancelled shared trip adopts the selected volunteer's ordered route.
    cursor.execute(
        """
        UPDATE trips SET trip_status='cancelled',seats_available=0,listing_active=0
        WHERE trip_id=%s AND owner_user_id=%s AND trip_status='open'
        """,
        (source_trip["trip_id"],selected_user),
    )
    if cursor.rowcount != 1:
        raise RuntimeError("replacement source trip changed before ownership transfer")
    cursor.execute(
        "UPDATE connection_requests SET request_status='cancelled',responded_at=CURRENT_TIMESTAMP "
        "WHERE trip_id=%s AND request_status='pending'",
        (source_trip["trip_id"],),
    )
    cursor.execute(
        "UPDATE trip_participants SET participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP "
        "WHERE trip_id=%s AND participant_status='active'",
        (source_trip["trip_id"],),
    )

    # Endpoint-stop deletion and trip endpoint updates are normally blocked by
    # integrity triggers. This transaction-scoped flag is set only around the
    # controlled replacement, then reset before the transaction can commit.
    cursor.execute("SET @allow_trip_route_replacement = 1")
    cursor.execute("DELETE FROM trip_stops WHERE trip_id=%s",(trip_id,))
    cursor.execute(
        """
        UPDATE trips
        SET owner_user_id=%s,origin_location_id=%s,destination_location_id=%s,
            departure_at=%s,vehicle_mode=%s,offering_own_vehicle=0,
            fare_type=%s,fare_total_paisa=%s,owner_share_percent=%s,notes=%s,
            seats_available=%s,trip_status=%s,listing_active=1,
            active_until=DATE_ADD(CURRENT_TIMESTAMP, INTERVAL 1 HOUR)
        WHERE trip_id=%s AND trip_status='cancelled'
        """,
        (
            selected_user,source_trip["origin_location_id"],source_trip["destination_location_id"],
            source_trip["departure_at"],source_trip["vehicle_mode"],source_trip["fare_type"],source_trip["fare_total_paisa"],
            source_trip["owner_share_percent"],source_trip["notes"],available,
            "full" if available == 0 else "open",trip_id,
        ),
    )
    if cursor.rowcount != 1:
        raise RuntimeError("replacement trip could not be activated")
    cursor.executemany(
        "INSERT INTO trip_stops (trip_id,location_id,stop_order,stop_type,estimated_arrival) VALUES (%s,%s,%s,%s,%s)",
        [(trip_id,row["location_id"],row["stop_order"],row["stop_type"],row["estimated_arrival"]) for row in new_stops],
    )
    cursor.execute("SET @allow_trip_route_replacement = 0")
    cursor.execute(
        """
        INSERT INTO trip_route_geometry (trip_id,provider,profile,geometry_json,distance_m,duration_s,calculated_at)
        SELECT %s,provider,profile,geometry_json,distance_m,duration_s,CURRENT_TIMESTAMP
        FROM trip_route_geometry WHERE trip_id=%s
        ON DUPLICATE KEY UPDATE provider=VALUES(provider),profile=VALUES(profile),
          geometry_json=VALUES(geometry_json),distance_m=VALUES(distance_m),
          duration_s=VALUES(duration_s),calculated_at=CURRENT_TIMESTAMP
        """,
        (trip_id,source_trip["trip_id"]),
    )

    cursor.execute(
        """
        UPDATE trip_participants SET participant_role='passenger',participant_status='withdrawn',withdrawn_at=CURRENT_TIMESTAMP
        WHERE trip_id=%s AND participant_role='owner' AND user_id<>%s
        """,
        (trip_id,selected_user),
    )
    cursor.execute(
        """
        UPDATE trip_participants SET participant_role='owner',source_trip_id=NULL
        WHERE trip_id=%s AND user_id=%s AND participant_status='active'
        """,
        (trip_id,selected_user),
    )
    cursor.execute(
        """
        UPDATE trip_participants p
        JOIN trip_replacement_offers o
          ON o.trip_id=p.trip_id AND o.passenger_user_id=p.user_id
        SET p.participant_status='withdrawn',p.withdrawn_at=CURRENT_TIMESTAMP
        WHERE p.trip_id=%s AND o.response_status='opt_out'
        """,
        (trip_id,),
    )
    
    cursor.execute(
        "UPDATE trip_replacement_offers SET response_status='not_selected' "
        "WHERE trip_id=%s AND response_status='opt_in' AND passenger_user_id<>%s",
        (trip_id,selected_user),
    )

    _notify(cursor,selected_user,trip_id,"replacement_selected","You are the new trip owner",
            "Your route now manages the shared trip. The other opted-in passengers are retained as booked seats.")
    for item in remaining_offers:
        _notify(cursor,item["passenger_user_id"],trip_id,"replacement_selected","A new trip owner was selected",
                "Your seat remains booked. The shared trip now follows the new owner's compatible route.")
    for item in offers:
        if item["response_status"] == "opt_out":
            _notify(cursor,item["passenger_user_id"],trip_id,"trip_cancelled","Trip cancelled",
                    "You opted out of the replacement search and are no longer part of the new trip.")
    _notify(cursor,trip["owner_user_id"],trip_id,"replacement_selected","Replacement trip owner selected",
            "A passenger volunteered, and their route accommodates every passenger who opted in.")
    return "selected"
