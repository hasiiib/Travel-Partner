import unittest
from app.fare import calculate_fare_shares

class FareShareTests(unittest.TestCase):
    def test_sixty_percent_owner_and_two_passengers(self):
        shares = calculate_fare_shares(10000, 60, 2)
        self.assertEqual(shares, {"owner_paisa": 6000, "passenger_paisa": [2000, 2000]})

    def test_remainder_paisa_are_distributed_and_total_is_exact(self):
        shares = calculate_fare_shares(10001, 60, 3)
        self.assertEqual(shares["owner_paisa"] + sum(shares["passenger_paisa"]), 10001)
        self.assertEqual(shares["passenger_paisa"], [1333, 1333, 1334])

    def test_rejects_invalid_inputs(self):
        for args in [(0, 60, 2), (100, 101, 2), (100, -1, 2), (100, 60, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                calculate_fare_shares(*args)

if __name__ == "__main__":
    unittest.main()
