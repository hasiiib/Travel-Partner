import unittest

from app.recovery import (
    code_matches,
    hash_code,
    new_code,
    normalize_code,
    password_problem,
)


class RecoveryCodeTests(unittest.TestCase):
    def test_code_shape_and_uniqueness(self):
        code = new_code()
        self.assertRegex(code, r"^[2-9A-HJKMNP-TV-Z]{4}(-[2-9A-HJKMNP-TV-Z]{4}){3}$")
        self.assertNotEqual(code, new_code())

    def test_typed_variants_match_and_wrong_codes_do_not(self):
        code = new_code()
        stored = hash_code(code)
        self.assertTrue(code_matches(stored, code.lower().replace("-", " ")))
        self.assertTrue(code_matches(stored, normalize_code(code)))
        self.assertFalse(code_matches(stored, new_code()))
        self.assertFalse(code_matches(None, code))

    def test_password_rules(self):
        self.assertIsNone(password_problem("eightchr", "eightchr"))
        self.assertIn("between 8", password_problem("seven77", "seven77"))
        self.assertIn("do not match", password_problem("long-enough-1", "long-enough-2"))


if __name__ == "__main__":
    unittest.main()
