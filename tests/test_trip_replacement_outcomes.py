import json
import unittest
from datetime import datetime
from unittest.mock import patch

from app.trip_replacement import _candidate_fits_all, finalize_replacement


class RecordingCursor:
    def __init__(self, offers):
        self.offers = offers
        self.statements = []

    def execute(self, sql, params=None):
        self.statements.append((" ".join(sql.split()), params))

    def fetchall(self):
        return list(self.offers)


class TripReplacementOutcomeTests(unittest.TestCase):
    def setUp(self):
        self.trip = {"trip_id": 101, "owner_user_id": 7}

    def test_all_passengers_opt_out_keeps_trip_cancelled_and_notifies(self):
        offers = [
            {"offer_id": 1, "passenger_user_id": 11, "source_trip_id": 201, "response_status": "opt_out"},
            {"offer_id": 2, "passenger_user_id": 12, "source_trip_id": 202, "response_status": "opt_out"},
        ]
        cursor = RecordingCursor(offers)

        result = finalize_replacement(cursor, self.trip)

        self.assertEqual(result, "no_volunteers")
        sql = [statement for statement, _ in cursor.statements]
        self.assertTrue(any("request_status='cancelled'" in statement for statement in sql))
        self.assertTrue(any("participant_status='withdrawn'" in statement for statement in sql))
        self.assertEqual(
            sum("INSERT INTO user_notifications" in statement for statement in sql),
            3,
        )
        self.assertFalse(any("UPDATE trips" in statement for statement in sql))

    def test_no_compatible_volunteer_route_keeps_trip_cancelled(self):
        offers = [
            {"offer_id": 1, "passenger_user_id": 11, "source_trip_id": 201, "response_status": "opt_in"},
            {"offer_id": 2, "passenger_user_id": 12, "source_trip_id": 202, "response_status": "opt_in"},
        ]
        cursor = RecordingCursor(offers)

        with patch("app.trip_replacement._candidate_fits_all", return_value=None):
            result = finalize_replacement(cursor, self.trip)

        self.assertEqual(result, "no_route")
        sql = [statement for statement, _ in cursor.statements]
        self.assertTrue(any("response_status='incompatible'" in statement for statement in sql))
        self.assertTrue(any("request_status='cancelled'" in statement for statement in sql))
        self.assertTrue(any("participant_status='withdrawn'" in statement for statement in sql))
        self.assertEqual(
            sum("INSERT INTO user_notifications" in statement for statement in sql),
            3,
        )
        self.assertFalse(any("UPDATE trips" in statement for statement in sql))


DEPARTURE = datetime(2027, 3, 1, 9, 0)
EAST_ROUTE = json.dumps({"type": "LineString", "coordinates": [[90.4100, 23.7800], [90.4300, 23.7800]]})


def _source_trip(trip_id, owner, origin_id, origin, destination):
    return {
        "trip_id": trip_id, "owner_user_id": owner, "origin_location_id": origin_id,
        "destination_location_id": trip_id + 1000, "departure_at": DEPARTURE,
        "vehicle_mode": "car", "seats_available": 3, "trip_status": "open",
        "listing_active": 1, "active_until": None, "offering_own_vehicle": 0,
        "fare_type": "free", "account_status": "active", "fare_total_paisa": 0,
        "owner_share_percent": None, "notes": None, "geometry_json": EAST_ROUTE,
        "origin_lat": origin[0], "origin_lon": origin[1],
        "destination_lat": destination[0], "destination_lon": destination[1],
        "departure_future": 1, "listing_current": 1,
    }


class ScriptedCursor:
    """Answers the replacement-eligibility queries from in-memory fixtures."""

    def __init__(self, source_trips, trip_origin):
        self.source_trips = source_trips
        self.trip_origin = trip_origin
        self._next = None

    def execute(self, sql, params=None):
        if "FROM trips s" in sql:
            self._next = self.source_trips.get(params[0])
        elif "FROM locations WHERE location_id" in sql:
            self._next = {"latitude": self.trip_origin[0], "longitude": self.trip_origin[1]}
        elif "FROM connection_requests" in sql:
            self._next = {"n": 0}
        elif "FROM user_blocks" in sql:
            self._next = None
        else:
            raise AssertionError(f"unexpected query: {sql}")

    def fetchone(self):
        return self._next


class ReplacementPickupRadiusTests(unittest.TestCase):
    """Volunteers and passengers at nearby (not identical) pickup places."""

    def setUp(self):
        # Original trip pickup, the volunteer's pickup ~60 m away and another
        # passenger's pickup ~70 m away, all with different location IDs.
        self.trip = {"trip_id": 101, "owner_user_id": 7, "origin_location_id": 500,
                     "vehicle_mode": "car", "departure_at": DEPARTURE}
        self.cursor = ScriptedCursor(
            {
                201: _source_trip(201, 11, 501, (23.7800, 90.4100), (23.7800, 90.4290)),
                202: _source_trip(202, 12, 502, (23.7795, 90.4098), (23.7800, 90.4250)),
            },
            trip_origin=(23.7805, 90.4102),
        )
        self.offers = [
            {"offer_id": 1, "passenger_user_id": 11, "source_trip_id": 201, "response_status": "opt_in"},
            {"offer_id": 2, "passenger_user_id": 12, "source_trip_id": 202, "response_status": "opt_in"},
        ]

    def test_volunteer_within_pickup_radius_is_eligible(self):
        candidate = _candidate_fits_all(self.cursor, self.offers[0], self.offers, self.trip, 250, origin_radius_m=1000)
        self.assertIsNotNone(candidate)
        self.assertEqual(candidate["trip_id"], 201)

    def test_exact_origin_still_required_without_a_radius(self):
        self.assertIsNone(_candidate_fits_all(self.cursor, self.offers[0], self.offers, self.trip, 250))

    def test_volunteer_outside_pickup_radius_is_rejected(self):
        self.assertIsNone(
            _candidate_fits_all(self.cursor, self.offers[0], self.offers, self.trip, 250, origin_radius_m=30)
        )


if __name__ == "__main__":
    unittest.main()
