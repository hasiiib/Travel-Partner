"""Shared hard eligibility check using pickup-radius and directed-route compatibility."""
import json

from flask import current_app

from .dhaka_scope import is_dhaka_point
from .route_matching_service import match_route_geometries


def _decode(value):
    if isinstance(value, dict):
        return value
    if isinstance(value, (bytes, bytearray)):
        value = value.decode("utf-8")
    return json.loads(value)


def women_only_filter(alias):
    """SQL hiding ``alias``'s women-only trips from anyone whose profile gender is not woman.

    Takes one parameter: the viewing user's id.
    """
    return (f"({alias}.women_only=0 OR EXISTS (SELECT 1 FROM user_profiles wp "
            f"WHERE wp.user_id=%s AND wp.gender='woman'))")


def user_is_woman(cursor, user_id):
    cursor.execute("SELECT gender FROM user_profiles WHERE user_id=%s", (user_id,))
    row = cursor.fetchone()
    gender = (row["gender"] if isinstance(row, dict) else row[0]) if row else None
    return gender == "woman"


def find_compatible_trip_id(cursor, candidate_trip_id, traveler_user_id, allow_full_candidate=False):
    """True only when the traveler owns an active same-origin, same-mode trip
    whose directed road route has the candidate destination on/near it, or vice versa.
    """
    candidate_status = (
        "t.trip_status IN ('open','full')"
        if allow_full_candidate else
        "t.trip_status='open' AND t.seats_available>0"
    )
    cursor.execute(f"""
        SELECT t.trip_id,t.owner_user_id,t.origin_location_id,t.departure_at,t.vehicle_mode,
               t.trip_status,t.seats_available,route.geometry_json,
               origin.latitude AS origin_lat,origin.longitude AS origin_lon,
               destination.latitude AS destination_lat,destination.longitude AS destination_lon
        FROM trips t
        JOIN users owner ON owner.user_id=t.owner_user_id AND owner.account_status='active'
        JOIN locations origin ON origin.location_id=t.origin_location_id
        JOIN locations destination ON destination.location_id=t.destination_location_id
        JOIN trip_route_geometry route ON route.trip_id=t.trip_id
        WHERE t.trip_id=%s AND {candidate_status}
          AND t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP
          AND t.departure_at>=CURRENT_TIMESTAMP AND t.owner_user_id<>%s
          AND {women_only_filter("t")}
    """,(candidate_trip_id,traveler_user_id,traveler_user_id))
    candidate=cursor.fetchone()
    if not candidate:
        return None
    if (not is_dhaka_point(candidate["origin_lat"],candidate["origin_lon"])
        or not is_dhaka_point(candidate["destination_lat"],candidate["destination_lon"])):
        return None
    try:
        candidate_geometry=_decode(candidate["geometry_json"])
    except (TypeError,ValueError,json.JSONDecodeError):
        return None

    cursor.execute("""
        SELECT t.trip_id,t.origin_location_id,t.departure_at,t.vehicle_mode,route.geometry_json,
               origin.latitude AS origin_lat,origin.longitude AS origin_lon,
               destination.latitude AS destination_lat,destination.longitude AS destination_lon
        FROM trips t
        JOIN users owner ON owner.user_id=t.owner_user_id AND owner.account_status='active'
        JOIN locations origin ON origin.location_id=t.origin_location_id
        JOIN locations destination ON destination.location_id=t.destination_location_id
        JOIN trip_route_geometry route ON route.trip_id=t.trip_id
        WHERE t.owner_user_id=%s AND t.vehicle_mode=%s
          AND ST_Distance_Sphere(
                POINT(origin.longitude,origin.latitude),
                POINT(%s,%s)
              ) <= %s
          AND t.trip_status='open' AND t.listing_active=1 AND t.active_until>CURRENT_TIMESTAMP AND t.seats_available>0
          AND t.departure_at>=CURRENT_TIMESTAMP
        ORDER BY t.departure_at,t.trip_id
    """,(
        traveler_user_id,candidate["vehicle_mode"],
        candidate["origin_lon"],candidate["origin_lat"],
        current_app.config.get("ORIGIN_MATCH_RADIUS_M",1000),
    ))
    own_trips=cursor.fetchall()
    for own in own_trips:
        if (not is_dhaka_point(own["origin_lat"],own["origin_lon"])
            or not is_dhaka_point(own["destination_lat"],own["destination_lon"])):
            continue
        if abs((own["departure_at"]-candidate["departure_at"]).total_seconds())>3*3600:
            continue
        try:
            own_geometry=_decode(own["geometry_json"])
            matches=match_route_geometries(
                own["origin_location_id"],own_geometry,
                candidate["origin_location_id"],candidate_geometry,
                corridor_m=current_app.config.get("ROUTE_MATCH_CORRIDOR_M",250),
                origin_a=(own["origin_lat"],own["origin_lon"]),
                origin_b=(candidate["origin_lat"],candidate["origin_lon"]),
                origin_radius_m=current_app.config.get("ORIGIN_MATCH_RADIUS_M",1000),
            )
        except (TypeError,ValueError,json.JSONDecodeError):
            continue
        if matches:
            return int(own["trip_id"])
    return None


def has_compatible_trip(cursor, candidate_trip_id, traveler_user_id):
    """Return whether a traveler has a route-compatible active trip."""
    return find_compatible_trip_id(cursor, candidate_trip_id, traveler_user_id) is not None
