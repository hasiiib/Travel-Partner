"""Authenticated JSON endpoints for map search, place saving and route preview."""
import mysql.connector
from flask import Blueprint, current_app, jsonify, request
from flask_login import login_required

from .db import get_db
from .dhaka_scope import is_dhaka_point
from .extensions import limiter
from .mapping_service import (
    MappingProviderError,
    geocode_address,
    reverse_geocode,
    route_geojson,
)

mapping_bp = Blueprint("mapping", __name__, url_prefix="/api/map")


@mapping_bp.get("/geocode")
@login_required
@limiter.limit("30 per minute")
def geocode():
    try:
        results = geocode_address(request.args.get("q", ""))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MappingProviderError as exc:
        current_app.logger.info("Geocoding unavailable: %s", type(exc).__name__)
        return jsonify({"error": str(exc)}), 503
    return jsonify({"results": results})


@mapping_bp.post("/locations")
@login_required
@limiter.limit("12 per minute")
def create_location():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Send a JSON object describing an address or map point."}), 400
    try:
        query = str(payload.get("query") or "").strip()
        if query:
            # The browser sends the search text it showed suggestions for plus
            # the chosen suggestion's place_id. Re-running the (cached) search
            # server-side means the stored name and point are provider data,
            # never client-supplied text, and exactly what the user picked.
            results = geocode_address(query)
            wanted = str(payload.get("place_id") or "")
            if wanted:
                results = [item for item in results if str(item.get("place_id") or "") == wanted]
            if not results:
                return jsonify({"error": "That place is no longer available. Search again and pick a suggestion."}), 404
            place = results[0]
        else:
            place = reverse_geocode(payload.get("lat"), payload.get("lon"))

        country = place.get("country") or "Bangladesh"
        if country.strip().lower() not in {"bangladesh", "বাংলাদেশ"}:
            return jsonify({"error": "Only Dhaka locations are supported in this release."}), 400

        label = " ".join(str(place.get("label") or "").split())
        if not label:
            return jsonify({"error": "The selected place has no readable address."}), 400
        latitude, longitude = float(place["lat"]), float(place["lon"])
        if not is_dhaka_point(latitude, longitude):
            return jsonify({"error": "Choose a place inside the Dhaka service area."}), 400
        place_id = str(place.get("place_id") or f"coord:{latitude:.6f}:{longitude:.6f}")[:128]
        city = str(place.get("city") or label)[:100]

        connection = get_db()
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO locations
                    (city, region, country, display_name, latitude, longitude, provider, provider_place_id)
                VALUES (%s, NULL, %s, %s, %s, %s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    location_id = LAST_INSERT_ID(location_id),
                    display_name = VALUES(display_name),
                    latitude = VALUES(latitude),
                    longitude = VALUES(longitude),
                    city = VALUES(city),
                    country = VALUES(country)
                """,
                (city, country, label[:255], latitude, longitude, current_app.config.get('MAP_PROVIDER', 'geoapify'), place_id),
            )
            location_id = cursor.lastrowid
            connection.commit()
        finally:
            cursor.close()
        return jsonify({
            "location_id": location_id,
            "label": label,
            "lat": latitude,
            "lon": longitude,
        }), 201
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MappingProviderError as exc:
        current_app.logger.info("Location lookup unavailable: %s", type(exc).__name__)
        return jsonify({"error": str(exc)}), 503
    except mysql.connector.Error as exc:
        current_app.logger.warning("Canonical location save failed: %s", type(exc).__name__)
        return jsonify({"error": "The selected location could not be saved."}), 503


@mapping_bp.post("/route")
@login_required
@limiter.limit("20 per minute")
def route():
    payload = request.get_json(silent=True) or {}
    if not isinstance(payload, dict):
        return jsonify({"error": "Send a JSON object containing route waypoints."}), 400
    waypoints = payload.get("waypoints")
    if not isinstance(waypoints, list) or len(waypoints) < 2:
        return jsonify({"error": "Choose at least two Dhaka route points."}), 400
    try:
        for point in waypoints:
            if not isinstance(point, dict) or not is_dhaka_point(point.get("lat"), point.get("lon")):
                return jsonify({"error": "Every route point must be inside the Dhaka service area."}), 400
        result = route_geojson(waypoints, payload.get("mode", "drive"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MappingProviderError as exc:
        current_app.logger.info("Routing unavailable: %s", type(exc).__name__)
        return jsonify({"error": str(exc)}), 503
    return jsonify(result)
