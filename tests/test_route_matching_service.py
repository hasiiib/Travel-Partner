import unittest

from app.route_matching_service import geometry_to_route_coordinates, match_route_geometries


class RouteGeometryAdapterTests(unittest.TestCase):
    def test_linestring_converts_geojson_lon_lat_to_lat_lon(self):
        geometry = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        self.assertEqual(geometry_to_route_coordinates(geometry), ((23.7, 90.4), (23.8, 90.5)))

    def test_contiguous_multilinestring_is_joined_without_duplicate_vertex(self):
        geometry = {
            "type": "MultiLineString",
            "coordinates": [[[90.4, 23.7], [90.5, 23.8]], [[90.5, 23.8], [90.6, 23.9]]],
        }
        self.assertEqual(len(geometry_to_route_coordinates(geometry)), 3)

    def test_disconnected_multilinestring_is_rejected(self):
        geometry = {
            "type": "MultiLineString",
            "coordinates": [[[90.4, 23.7], [90.5, 23.8]], [[90.7, 24.0], [90.8, 24.1]]],
        }
        with self.assertRaises(ValueError):
            geometry_to_route_coordinates(geometry)

    def test_symmetric_destination_on_route_match(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8], [90.6, 23.9]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        overlaps = match_route_geometries(7, route_a, 7, route_b, corridor_m=50)
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0].destination_owner, "B")
        self.assertEqual(overlaps[0].route_owner, "A")

    def test_my_destination_can_lie_on_the_candidate_route(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8], [90.6, 23.9]]}
        overlaps = match_route_geometries(7, route_a, 7, route_b, corridor_m=50)
        self.assertEqual(len(overlaps), 1)
        self.assertEqual(overlaps[0].destination_owner, "A")
        self.assertEqual(overlaps[0].route_owner, "B")

    def test_destination_on_a_bypassed_road_does_not_match(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8], [90.6, 23.9]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.45, 23.65]]}
        self.assertEqual(match_route_geometries(7, route_a, 7, route_b, corridor_m=50), ())

    def test_different_canonical_origins_never_match(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        self.assertEqual(match_route_geometries(7, route_a, 8, route_b), ())


    def test_different_origin_ids_match_inside_configured_pickup_radius(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        overlaps = match_route_geometries(
            7, route_a, 8, route_b, corridor_m=50,
            origin_a=(23.7000, 90.4000),
            origin_b=(23.7005, 90.4000),
            origin_radius_m=100,
        )
        self.assertEqual(len(overlaps), 2)

    def test_different_origin_ids_outside_pickup_radius_do_not_match(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        self.assertEqual(
            match_route_geometries(
                7, route_a, 8, route_b, corridor_m=50,
                origin_a=(23.7000, 90.4000),
                origin_b=(23.7100, 90.4000),
                origin_radius_m=1000,
            ),
            (),
        )

    def test_different_origin_ids_require_coordinates_for_radius_matching(self):
        route_a = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        route_b = {"type": "LineString", "coordinates": [[90.4, 23.7], [90.5, 23.8]]}
        self.assertEqual(match_route_geometries(7, route_a, 8, route_b, origin_radius_m=1000), ())


if __name__ == "__main__":
    unittest.main()
