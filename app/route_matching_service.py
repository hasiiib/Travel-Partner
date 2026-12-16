"""Translate stored GeoJSON road routes into directed matcher inputs."""
from __future__ import annotations

import math
from typing import Any

from .route_matching import RouteOverlap, find_symmetric_route_overlaps


def geometry_to_route_coordinates(geometry: dict[str, Any]) -> tuple[tuple[float, float], ...]:
    """Convert GeoJSON [longitude, latitude] coordinates to (lat, lon).

    MultiLineStrings are accepted only when their component endpoints join
    within five metres; disconnected fragments must not be bridged by a fake
    straight segment during matching.
    """
    if not isinstance(geometry, dict):
        raise ValueError("route geometry must be a GeoJSON object")
    geometry_type = geometry.get("type")
    raw = geometry.get("coordinates")
    if geometry_type == "LineString":
        segments = [raw]
    elif geometry_type == "MultiLineString":
        segments = raw
    else:
        raise ValueError("only LineString and MultiLineString routes are supported")
    if not isinstance(segments, list) or not segments:
        raise ValueError("route geometry contains no coordinates")

    combined: list[tuple[float, float]] = []
    for segment_index, segment in enumerate(segments):
        if not isinstance(segment, list) or len(segment) < 2:
            raise ValueError("each route segment must contain at least two coordinates")
        converted = []
        for pair in segment:
            if not isinstance(pair, (list, tuple)) or len(pair) != 2:
                raise ValueError("GeoJSON coordinates must be [longitude, latitude]")
            lon, lat = pair
            if isinstance(lon, bool) or isinstance(lat, bool):
                raise ValueError("route coordinates must be numeric")
            try:
                lon, lat = float(lon), float(lat)
            except (TypeError, ValueError) as exc:
                raise ValueError("route coordinates must be numeric") from exc
            if not math.isfinite(lon) or not math.isfinite(lat):
                raise ValueError("route coordinates must be finite")
            if not -180 <= lon <= 180 or not -90 <= lat <= 90:
                raise ValueError("route coordinates are outside valid bounds")
            converted.append((lat, lon))
        if combined:
            previous = combined[-1]
            first = converted[0]
            # Local equirectangular distance is sufficient for this 5 m join check.
            dy = math.radians(first[0] - previous[0]) * 6_371_008.8
            dx = math.radians(first[1] - previous[1]) * 6_371_008.8 * math.cos(math.radians((first[0] + previous[0]) / 2))
            if math.hypot(dx, dy) > 5:
                raise ValueError("MultiLineString route contains disconnected segments")
            converted = converted[1:]
        combined.extend(converted)
    if len(combined) < 2:
        raise ValueError("route geometry must contain at least two points")
    return tuple(combined)


def match_route_geometries(
    origin_a_id: int,
    geometry_a: dict[str, Any],
    origin_b_id: int,
    geometry_b: dict[str, Any],
    corridor_m: float = 250.0,
    origin_a: tuple[float, float] | None = None,
    origin_b: tuple[float, float] | None = None,
    origin_radius_m: float = 0.0,
) -> tuple[RouteOverlap, ...]:
    """Find destinations on the other route when pickup origins are close enough."""
    route_a = geometry_to_route_coordinates(geometry_a)
    route_b = geometry_to_route_coordinates(geometry_b)
    return find_symmetric_route_overlaps(
        origin_a_id,
        route_a,
        route_a[-1],
        origin_b_id,
        route_b,
        route_b[-1],
        corridor_m,
        origin_a=origin_a,
        origin_b=origin_b,
        origin_radius_m=origin_radius_m,
    )
