import unittest
from app.dhaka_scope import is_dhaka_point, BOUNDARY_VERSION

class DhakaScopeTests(unittest.TestCase):
    def test_known_dhaka_points_are_in_scope(self):
        self.assertTrue(is_dhaka_point(23.7806, 90.4250))
        self.assertTrue(is_dhaka_point(23.8103, 90.4125))

    def test_points_outside_dhaka_envelope_are_rejected(self):
        self.assertFalse(is_dhaka_point(23.8103, 90.60))
        self.assertFalse(is_dhaka_point(23.95, 90.40))
        self.assertFalse(is_dhaka_point(24.0, 91.0))
        self.assertFalse(is_dhaka_point("not-a-latitude", 90.4))

    def test_boundary_is_versioned(self):
        self.assertEqual(BOUNDARY_VERSION, "dhaka-city-corporation-envelope-v1")

if __name__ == "__main__":
    unittest.main()
