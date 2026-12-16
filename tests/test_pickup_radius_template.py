import unittest

from flask import render_template_string

from app import create_app


class PickupRadiusTemplateContextTests(unittest.TestCase):
    def test_default_pickup_radius_is_rendered_in_kilometres(self):
        app = create_app({"TESTING": True})
        with app.test_request_context("/"):
            self.assertEqual(
                render_template_string("{{ pickup_radius_label }}"),
                "1 km",
            )

    def test_custom_pickup_radius_is_rendered_in_kilometres(self):
        app = create_app({"TESTING": True, "ORIGIN_MATCH_RADIUS_M": 1500})
        with app.test_request_context("/"):
            self.assertEqual(
                render_template_string("{{ pickup_radius_label }}"),
                "1.5 km",
            )

    def test_sub_kilometre_pickup_radius_is_rendered_in_metres(self):
        app = create_app({"TESTING": True, "ORIGIN_MATCH_RADIUS_M": 750})
        with app.test_request_context("/"):
            self.assertEqual(
                render_template_string("{{ pickup_radius_label }}"),
                "750 m",
            )


if __name__ == "__main__":
    unittest.main()
