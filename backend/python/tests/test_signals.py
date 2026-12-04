import unittest

import signals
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

    def test_round_greens_largest_remainder_spec(self):
        out = signals.round_greens_largest_remainder([26.83, 19.17])
        self.assertEqual([g["green_s"] for g in out], [27, 19])
        self.assertEqual(sum(g["green_s"] for g in out), 46)

    def test_mp60_phase_pressure_spec_example(self):
        # spec 5.5 (C): x_N=12,x_S=8 with downstream queues 3,2 -> Pi_NS=15;
        # x_E=20,x_W=5 with downstream 10,4 -> Pi_EW=11 -> pick NS (phase 0)
        occ = {"N": 12.0, "S": 8.0, "E": 20.0, "W": 5.0,
               "dN": 3.0, "dS": 2.0, "dE": 10.0, "dW": 4.0}
        phases = [
            [{"from": "N", "to": "tNS"}, {"from": "S", "to": "tSN"}],
            [{"from": "E", "to": "tEW"}, {"from": "W", "to": "tWE"}],
        ]
        turning = {
            "tNS": {"dN": 1.0}, "tSN": {"dS": 1.0},
            "tEW": {"dE": 1.0}, "tWE": {"dW": 1.0},
        }
        r = signals.phase_pressures_mp(occ, phases, turning)
        self.assertAlmostEqual(r["phases"][0]["pressure"], 15.0, places=6)
        self.assertAlmostEqual(r["phases"][1]["pressure"], 11.0, places=6)
        self.assertEqual(r["argmax_phase"], 0)

    def test_mp60_decide_deadband(self):
        # keep current unless Pi* > 1.1 * Pi_current and min green met
        r = signals.mp60_decide(0, [15.0, 11.0], min_green_met=True)
        self.assertFalse(r["switch"])
        r2 = signals.mp60_decide(0, [15.0, 20.0], min_green_met=True)
        self.assertTrue(r2["switch"])
        self.assertEqual(r2["phase"], 1)
        r3 = signals.mp60_decide(0, [15.0, 20.0], min_green_met=False)
        self.assertFalse(r3["switch"])

    def test_green_wave_two_way_spec_invariant(self):
        # spec 5.6 (C): d=(400,600), v=13.9 -> total deviation ~28.78 s
        # invariant over C in [57.6, 86.3]; at C=60 devs are (2.44, 26.34)
        r = signals.green_wave_two_way([400.0, 600.0], 13.9, 57.6, 86.3)
        self.assertAlmostEqual(r["weighted_total_deviation_s"], 28.78, places=1)
        # verify deviation formula directly at C=60
        taus = [400 / 13.9, 600 / 13.9]
        devs = [min(abs(2 * t - round(2 * t / 60) * 60) for _ in [0]) for t in taus]
        self.assertAlmostEqual(devs[0], 2.44, places=1)
        self.assertAlmostEqual(devs[1], 26.34, places=1)


if __name__ == "__main__":
    unittest.main()
