import unittest

from resilience import bruneau_dimensions, resilience_triangle


class ResilienceTests(unittest.TestCase):
    def test_perfect_service_gives_r_near_one(self):
        result = resilience_triangle([100.0] * 10, q0=100.0, dt=60.0)
        self.assertAlmostEqual(result["resilience_r"], 1.0)

    def test_half_service_gives_r_half(self):
        result = resilience_triangle([50.0] * 10, q0=100.0, dt=60.0)
        self.assertAlmostEqual(result["resilience_r"], 0.5)

    def test_bruneau_dimensions_bounds(self):
        result = bruneau_dimensions(1.0, 1.0, 1.0, 1.0)
        self.assertAlmostEqual(result["bruneau_score"], 1.0)
        result = bruneau_dimensions(0.0, 1.0, 1.0, 1.0)
        self.assertEqual(result["bruneau_score"], 0.0)
        with self.assertRaises(ValueError):
            bruneau_dimensions(1.5, 1.0, 1.0, 1.0)


if __name__ == "__main__":
    unittest.main()
