import unittest
from datetime import datetime, timedelta, timezone

from app.clock import SERVICE_UTC_OFFSET, service_now


class ServiceClockTests(unittest.TestCase):
    def test_service_now_is_naive_dhaka_wall_clock(self):
        now = service_now()
        self.assertIsNone(now.tzinfo)
        expected = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(hours=6)
        self.assertLess(abs((now - expected).total_seconds()), 5)

    def test_mysql_offset_matches_python_offset(self):
        self.assertEqual(SERVICE_UTC_OFFSET, "+06:00")


if __name__ == "__main__":
    unittest.main()
