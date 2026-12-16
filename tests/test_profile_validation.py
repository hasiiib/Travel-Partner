import unittest
from app.profile import normalize_bd_phone

class ProfileValidationTests(unittest.TestCase):
    def test_local_and_international_mobile_formats_normalize(self):
        expected = "+8801712345678"
        self.assertEqual(normalize_bd_phone("01712345678"), expected)
        self.assertEqual(normalize_bd_phone("+8801712345678"), expected)
        self.assertEqual(normalize_bd_phone("8801712345678"), expected)
        self.assertEqual(normalize_bd_phone(" 01712-345-678 "), expected)

    def test_empty_phone_is_optional(self):
        self.assertIsNone(normalize_bd_phone(" "))

    def test_invalid_phone_is_rejected(self):
        with self.assertRaises(ValueError):
            normalize_bd_phone("01912345")

if __name__ == "__main__":
    unittest.main()
