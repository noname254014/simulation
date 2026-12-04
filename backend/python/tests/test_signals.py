import unittest

from signals import evaluate_plan, webster_plan, webster_uniform_delay


class SignalTests(unittest.TestCase):
    def test_webster_plan_splits_proportional_to_y(self):
        approaches = [
            {"id": "N", "flow_vph": 500.0, "saturation_vph": 1800.0},
            {"id": "S", "flow_vph": 900.0, "saturation_vph": 1800.0},
        ]
        plan = webster_plan(approaches, cycle_s=90.0, lost_time_s=10.0)
        greens = {g["id"]: g["green_s"] for g in plan["greens_s"]}
        self.assertAlmostEqual(sum(greens.values()), 80.0, places=6)
        # S has larger y -> larger green.
        self.assertGreater(greens["S"], greens["N"])
        self.assertTrue(plan["feasible"])

    def test_webster_plan_flags_oversaturation(self):
        approaches = [
            {"id": "N", "flow_vph": 2000.0, "saturation_vph": 1800.0},
        ]
        plan = webster_plan(approaches, cycle_s=60.0, lost_time_s=5.0)
        self.assertFalse(plan["feasible"])
        self.assertIsNotNone(plan["warning"])

    def test_uniform_delay_zero_flow_small(self):
        delay = webster_uniform_delay(0.0, 1800.0, 30.0, 90.0)
        self.assertGreaterEqual(delay, 0.0)
        self.assertLess(delay, 30.0)

    def test_uniform_delay_infinite_when_capacity_zero(self):
        delay = webster_uniform_delay(500.0, 1800.0, 0.0, 90.0)
        self.assertEqual(delay, float("inf"))

    def test_evaluate_plan_rows(self):
        approaches = [
            {"id": "N", "flow_vph": 400.0, "saturation_vph": 1800.0},
            {"id": "S", "flow_vph": 600.0, "saturation_vph": 1800.0},
        ]
        plan = webster_plan(approaches, cycle_s=90.0, lost_time_s=10.0)
        rows = evaluate_plan(approaches, plan)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all("uniform_delay_s" in r for r in rows))


if __name__ == "__main__":
    unittest.main()
