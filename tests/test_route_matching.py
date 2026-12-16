import unittest

from app.route_matching import (
    find_symmetric_route_overlaps,
    pickup_points_within_radius,
    project_destination_onto_route,
)


# Short synthetic Dhaka-like routes. Coordinates are (latitude, longitude).
ROUTE_EAST = ((23.7800, 90.4100), (23.7800, 90.4200), (23.7800, 90.4300))
DESTINATION_ON_ROUTE = (23.7800, 90.4250)


class RouteProjectionTests(unittest.TestCase):
    def test_destination_on_route_segment_matches(self):
        result = project_destination_onto_route(DESTINATION_ON_ROUTE, ROUTE_EAST)
        self.assertIsNotNone(result)
        self.assertLess(result.distance_m, 1)
        self.assertGreater(result.along_route_m, 0)
        self.assertLess(result.along_route_m, result.route_length_m)

    def test_destination_within_configured_corridor_matches(self):
        result = project_destination_onto_route((23.7810, 90.4250), ROUTE_EAST, 150)
        self.assertIsNotNone(result)
        self.assertGreater(result.distance_m, 50)
        self.assertLess(result.distance_m, 150)

    def test_destination_outside_corridor_does_not_match(self):
        result = project_destination_onto_route((23.7840, 90.4250), ROUTE_EAST, 100)
        self.assertIsNone(result)

    def test_destination_beyond_final_endpoint_does_not_match(self):
        result = project_destination_onto_route((23.7800, 90.4320), ROUTE_EAST, 500)
        self.assertIsNone(result)

    def test_destination_behind_origin_does_not_match(self):
        result = project_destination_onto_route((23.7800, 90.4080), ROUTE_EAST, 500)
        self.assertIsNone(result)

    def test_destination_at_final_endpoint_matches(self):
        result = project_destination_onto_route(ROUTE_EAST[-1], ROUTE_EAST)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result.along_route_m, result.route_length_m, delta=0.01)

    def test_degenerate_route_is_rejected(self):
        with self.assertRaises(ValueError):
            project_destination_onto_route((23.78, 90.42), ((23.78, 90.41), (23.78, 90.41)))

    def test_invalid_coordinates_are_rejected(self):
        with self.assertRaises(ValueError):
            project_destination_onto_route((91, 90), ROUTE_EAST)

    def test_invalid_corridor_is_rejected(self):
        with self.assertRaises(ValueError):
            project_destination_onto_route(DESTINATION_ON_ROUTE, ROUTE_EAST, -1)


class SymmetricRouteMatchingTests(unittest.TestCase):
    def test_same_origin_and_a_destination_on_b_route_matches_a_with_b(self):
        route_a = ((23.7800, 90.4100), (23.7800, 90.4200))
        route_b = ROUTE_EAST
        overlaps = find_symmetric_route_overlaps(
            7, route_a, DESTINATION_ON_ROUTE,
            7, route_b, (23.7800, 90.4290),
        )
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0].destination_owner, "A")
        self.assertEqual(overlaps[0].route_owner, "B")

    def test_different_origin_records_never_match(self):
        overlaps = find_symmetric_route_overlaps(
            7, ROUTE_EAST, DESTINATION_ON_ROUTE,
            8, ROUTE_EAST, DESTINATION_ON_ROUTE,
        )
        self.assertEqual(overlaps, ())

    def test_both_destinations_can_lie_on_the_other_route(self):
        route_a = ((23.7800, 90.4100), (23.7800, 90.4300))
        route_b = ((23.7800, 90.4100), (23.7800, 90.4400))
        overlaps = find_symmetric_route_overlaps(
            7, route_a, (23.7800, 90.4250),
            7, route_b, (23.7800, 90.4200),
        )
        self.assertEqual(len(overlaps), 2)
        self.assertEqual({item.destination_owner for item in overlaps}, {"A", "B"})



class PickupRadiusTests(unittest.TestCase):
    def test_points_within_radius_match(self):
        self.assertTrue(pickup_points_within_radius((23.7800, 90.4100), (23.7805, 90.4102), 100))

    def test_points_outside_radius_do_not_match(self):
        self.assertFalse(pickup_points_within_radius((23.7800, 90.4100), (23.7900, 90.4100), 500))

    def test_missing_or_invalid_inputs_never_match(self):
        self.assertFalse(pickup_points_within_radius(None, (23.78, 90.41), 1000))
        self.assertFalse(pickup_points_within_radius((None, None), (23.78, 90.41), 1000))
        self.assertFalse(pickup_points_within_radius((23.78, 90.41), (23.78, 90.41), -1))
        self.assertFalse(pickup_points_within_radius((23.78, 90.41), (23.78, 90.41), True))


if __name__ == "__main__":
    unittest.main()
