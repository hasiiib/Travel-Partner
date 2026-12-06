"""Authenticated JSON endpoints for map search and route preview."""
from flask import Blueprint, current_app, jsonify, request
from flask_login import login_required

from .extensions import limiter
from .mapping_service import MappingProviderError, geocode_address, route_geojson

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
        current_app.logger.info("Geocoding unavailable: %s", str(exc))
        return jsonify({"error": str(exc)}), 503
    return jsonify({"results": results})


@mapping_bp.post("/route")
@login_required
@limiter.limit("20 per minute")
def route():
    payload = request.get_json(silent=True) or {}
    try:
        result = route_geojson(payload.get("waypoints"), payload.get("mode", "drive"))
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400
    except MappingProviderError as exc:
        current_app.logger.info("Routing unavailable: %s", str(exc))
        return jsonify({"error": str(exc)}), 503
    return jsonify(result)
