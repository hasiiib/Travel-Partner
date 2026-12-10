import unittest
from unittest.mock import patch

from app.trip_replacement import finalize_replacement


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


if __name__ == "__main__":
    unittest.main()
