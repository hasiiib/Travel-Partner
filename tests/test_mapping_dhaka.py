import unittest
from app import create_app
from app.mapping_service import route_geojson, _normalize_geocode_result, _normalize_nominatim_result

class DhakaMappingGuardTests(unittest.TestCase):
    def test_geocoders_drop_results_outside_dhaka(self):
        geo = {"lat":"23.7806","lon":"90.60","formatted":"Outside Dhaka","country":"Bangladesh"}
        nom = {"lat":"23.7806","lon":"90.60","display_name":"Outside Dhaka","address":{"country":"Bangladesh"}}
        self.assertIsNone(_normalize_geocode_result(geo))
        self.assertIsNone(_normalize_nominatim_result(nom))

    def test_direct_route_service_rejects_outside_dhaka_waypoint(self):
        app = create_app({"TESTING":True,"MAP_PROVIDER":"geoapify","GEOAPIFY_API_KEY":"test"})
        with app.app_context():
            with self.assertRaisesRegex(ValueError,"Dhaka service area"):
                route_geojson([{"lat":23.7806,"lon":90.4250},{"lat":23.7806,"lon":90.60}])

if __name__ == "__main__":
    unittest.main()
