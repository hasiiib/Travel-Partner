"""Pure geometry helpers for directed, destination-along-route matching.

Coordinates use (latitude, longitude) in decimal degrees. Routes must be
ordered from the shared origin toward each trip's final destination.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

Coordinate = tuple[float, float]
_EARTH_RADIUS_M = 6_371_008.8
_EPSILON_M = 1e-6


@dataclass(frozen=True)
class RouteProjection:
    """Closest valid projection of a destination onto a directed route."""

    distance_m: float
    along_route_m: float
    route_length_m: float
    segment_index: int


@dataclass(frozen=True)
class RouteOverlap:
    """One traveler can leave at their destination along the other's route."""

    destination_owner: str
    route_owner: str
    leave_point: Coordinate
    projection: RouteProjection


def _coordinate(value: Sequence[float], label: str) -> Coordinate:
    if isinstance(value, (str, bytes)) or len(value) != 2:
        raise ValueError(f"{label} must be a (latitude, longitude) pair")
    latitude, longitude = value
    if isinstance(latitude, bool) or isinstance(longitude, bool):
        raise ValueError(f"{label} must contain numeric coordinates")
    try:
        latitude = float(latitude)
        longitude = float(longitude)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must contain numeric coordinates") from exc
    if not math.isfinite(latitude) or not math.isfinite(longitude):
        raise ValueError(f"{label} coordinates must be finite")
    if not -90 <= latitude <= 90 or not -180 <= longitude <= 180:
        raise ValueError(f"{label} coordinates are outside valid ranges")
    return latitude, longitude


def _distance_m(a: Coordinate, b: Coordinate) -> float:
    lat1, lon1 = map(math.radians, a)
    lat2, lon2 = map(math.radians, b)
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    haversine = (
        math.sin(delta_lat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2) ** 2
    )
    return 2 * _EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(haversine)))


def _local_xy(point: Coordinate, origin: Coordinate, reference_latitude: float) -> tuple[float, float]:
    """Project a short Dhaka-area segment into a local metre-based plane."""
    lat, lon = point
    origin_lat, origin_lon = origin
    scale_x = _EARTH_RADIUS_M * math.cos(math.radians(reference_latitude))
    scale_y = _EARTH_RADIUS_M
    return (
        math.radians(lon - origin_lon) * scale_x,
        math.radians(lat - origin_lat) * scale_y,
    )


def project_destination_onto_route(
    destination: Sequence[float],
    route: Sequence[Sequence[float]],
    corridor_m: float = 250.0,
) -> RouteProjection | None:
    """Return a valid on-route projection, or None when outside the corridor.

    The projection is direction-aware: points behind the route origin or beyond
    its final endpoint are rejected even if they are close to an endpoint.
    The local tangent-plane calculation is intended for the initial Dhaka-only
    service area, not continental/global route geometry.
    """
    target = _coordinate(destination, "destination")
    if isinstance(corridor_m, bool):
        raise ValueError("corridor_m must be a positive finite number")
    try:
        corridor = float(corridor_m)
    except (TypeError, ValueError) as exc:
        raise ValueError("corridor_m must be a positive finite number") from exc
    if not math.isfinite(corridor) or corridor < 0:
        raise ValueError("corridor_m must be a positive finite number")
    if not isinstance(route, Sequence) or isinstance(route, (str, bytes)) or len(route) < 2:
        raise ValueError("route must contain at least two ordered coordinates")

    points = tuple(_coordinate(point, f"route[{index}]") for index, point in enumerate(route))
    segment_lengths = tuple(_distance_m(a, b) for a, b in zip(points, points[1:]))
    route_length = sum(segment_lengths)
    if route_length <= _EPSILON_M:
        raise ValueError("route must have a non-zero length")

    best: RouteProjection | None = None
    cumulative = 0.0
    for index, (start, end, segment_length) in enumerate(
        zip(points, points[1:], segment_lengths)
    ):
        if segment_length <= _EPSILON_M:
            continue

        reference_latitude = (target[0] + start[0] + end[0]) / 3
        start_xy = _local_xy(start, start, reference_latitude)
        end_xy = _local_xy(end, start, reference_latitude)
        target_xy = _local_xy(target, start, reference_latitude)
        dx = end_xy[0] - start_xy[0]
        dy = end_xy[1] - start_xy[1]
        length_squared = dx * dx + dy * dy
        if length_squared <= _EPSILON_M:
            cumulative += segment_length
            continue

        raw_fraction = (
            (target_xy[0] - start_xy[0]) * dx
            + (target_xy[1] - start_xy[1]) * dy
        ) / length_squared
        if raw_fraction < 0 or raw_fraction > 1:
            cumulative += segment_length
            continue

        projected_xy = (raw_fraction * dx, raw_fraction * dy)
        distance = math.hypot(
            target_xy[0] - projected_xy[0],
            target_xy[1] - projected_xy[1],
        )
        along = cumulative + raw_fraction * segment_length
        projection = RouteProjection(distance, along, route_length, index)
        if best is None or projection.distance_m < best.distance_m:
            best = projection
        cumulative += segment_length

    if best is None or best.distance_m > corridor:
        return None

    # Reject points that project to the first/last vertex from outside the
    # route's directed extent. Lateral points beside an endpoint remain valid
    # only when their nearest projection is on an actual segment interior.
    first, second = points[0], points[1]
    penultimate, last = points[-2], points[-1]
    ref_lat = (target[0] + first[0] + second[0]) / 3
    first_xy = _local_xy(first, first, ref_lat)
    second_xy = _local_xy(second, first, ref_lat)
    target_from_first = _local_xy(target, first, ref_lat)
    start_tangent = (second_xy[0] - first_xy[0], second_xy[1] - first_xy[1])
    start_dot = (
        target_from_first[0] * start_tangent[0]
        + target_from_first[1] * start_tangent[1]
    )
    if best.along_route_m <= _EPSILON_M and start_dot < -_EPSILON_M:
        return None

    ref_lat = (target[0] + penultimate[0] + last[0]) / 3
    penultimate_xy = _local_xy(penultimate, penultimate, ref_lat)
    last_xy = _local_xy(last, penultimate, ref_lat)
    target_from_last = _local_xy(target, last, ref_lat)
    end_tangent = (
        last_xy[0] - penultimate_xy[0],
        last_xy[1] - penultimate_xy[1],
    )
    end_dot = (
        target_from_last[0] * end_tangent[0]
        + target_from_last[1] * end_tangent[1]
    )
    if route_length - best.along_route_m <= _EPSILON_M and end_dot > _EPSILON_M:
        return None

    return best


def pickup_points_within_radius(
    origin_a: Sequence[float] | None,
    origin_b: Sequence[float] | None,
    radius_m: float,
) -> bool:
    """True when two pickup coordinates are within ``radius_m`` of each other.

    Missing or invalid coordinates never match: different saved places are
    only treated as one meetup area when both positions are actually known.
    """
    if origin_a is None or origin_b is None or isinstance(radius_m, bool):
        return False
    try:
        radius = float(radius_m)
        a = _coordinate(origin_a, "origin_a")
        b = _coordinate(origin_b, "origin_b")
    except (TypeError, ValueError):
        return False
    if not math.isfinite(radius) or radius < 0:
        return False
    return _distance_m(a, b) <= radius


def find_symmetric_route_overlaps(
    origin_a_id: int,
    route_a: Sequence[Sequence[float]],
    destination_a: Sequence[float],
    origin_b_id: int,
    route_b: Sequence[Sequence[float]],
    destination_b: Sequence[float],
    corridor_m: float = 250.0,
    origin_a: Sequence[float] | None = None,
    origin_b: Sequence[float] | None = None,
    origin_radius_m: float = 0.0,
) -> tuple[RouteOverlap, ...]:
    """Check both destinations against the other directed route.

    Different saved place IDs may match only when both origin coordinates are
    supplied and their distance is within the configured pickup radius.
    """
    if origin_a_id != origin_b_id:
        if origin_a is None or origin_b is None:
            return ()
        if isinstance(origin_radius_m, bool):
            raise ValueError("origin_radius_m must be a non-negative finite number")
        try:
            radius = float(origin_radius_m)
        except (TypeError, ValueError) as exc:
            raise ValueError("origin_radius_m must be a non-negative finite number") from exc
        if not math.isfinite(radius) or radius < 0:
            raise ValueError("origin_radius_m must be a non-negative finite number")
        if _distance_m(_coordinate(origin_a, "origin_a"), _coordinate(origin_b, "origin_b")) > radius:
            return ()

    destination_a_point = _coordinate(destination_a, "destination_a")
    destination_b_point = _coordinate(destination_b, "destination_b")
    overlaps: list[RouteOverlap] = []

    a_on_b = project_destination_onto_route(destination_a_point, route_b, corridor_m)
    if a_on_b is not None:
        overlaps.append(
            RouteOverlap("A", "B", destination_a_point, a_on_b)
        )

    b_on_a = project_destination_onto_route(destination_b_point, route_a, corridor_m)
    if b_on_a is not None:
        overlaps.append(
            RouteOverlap("B", "A", destination_b_point, b_on_a)
        )

    return tuple(overlaps)
