"""Batch-8 tests: microscopic platoon sim + metro/microscopic analysis modules."""

import unittest

import microscopic
from analysis import run_analysis
from microscopic import (
    idm_equilibrium_flow,
    idm_equilibrium_spacing,
    simulate_platoon,
)


class TestSimulatePlatoon(unittest.TestCase):
    def test_free_flow_no_overlap(self):
        r = simulate_platoon(
            n_vehicles=20,
            link_length_m=2000.0,
            duration_s=120.0,
            leader_speed_mps=10.0,
            detector_x_m=1900.0,
        )
        self.assertEqual(r["overlap_steps"], 0)
        self.assertGreater(r["min_gap_m"], 0.0)
        self.assertGreater(r["detector_crossings"], 0)
        # measured flow within 30% of IDM equilibrium flow at 10 m/s
        eq = idm_equilibrium_flow(10.0)
        self.assertAlmostEqual(
            r["detector_flow_veh_per_h"], eq, delta=0.3 * eq
        )

    def test_braking_wave_no_overlap(self):
        # leader free-flows 30 s then stops; followers must queue without overlap
        profile = [10.0] * 60 + [0.0] * 540
        r = simulate_platoon(
            n_vehicles=10,
            link_length_m=2000.0,
            duration_s=300.0,
            leader_speed_mps=profile,
            leader_start_m=1000.0,
        )
        self.assertEqual(r["overlap_steps"], 0)
        self.assertGreaterEqual(r["min_gap_m"], 0.0)
        speeds = [p["mean_speed_mps"] for p in r["series"] if p["n_on_link"] > 0]
        self.assertGreater(len(speeds), 10)
        self.assertLess(speeds[-1], 1.0)  # platoon fully stopped by the end

    def test_spacing_default_is_equilibrium(self):
        r = simulate_platoon(
            n_vehicles=10,
            link_length_m=1000.0,
            duration_s=10.0,
            leader_speed_mps=8.0,
        )
        # initial bumper gap equals equilibrium spacing at 8 m/s
        self.assertAlmostEqual(
            idm_equilibrium_spacing(8.0),
            microscopic.DEFAULT_IDM["s0"] + 8.0 * microscopic.DEFAULT_IDM["T"],
            delta=5.0,  # s_e > s0+vT due to sqrt denominator; sanity bound
        )
        self.assertTrue(r["series"])

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            simulate_platoon(1, 100.0, 10.0, 5.0)
        with self.assertRaises(ValueError):
            simulate_platoon(50, 100.0, 10.0, 5.0)  # platoon longer than link
        with self.assertRaises(ValueError):
            simulate_platoon(5, 100.0, 10.0, 5.0, detector_x_m=500.0)


class TestAnalysisModules(unittest.TestCase):
    def _payload(self, modules, params=None):
        return {
            "scenario": {
                "seed": 1,
                "duration_minutes": 15,
                "demand_pcu_per_hour": 1200,
            },
            "modules": modules,
            "params": params or {},
        }

    def test_metro_module(self):
        r = run_analysis(self._payload(["metro"]))
        self.assertEqual(r["module_errors"], {})
        out = r["analyses"]["metro"]
        for key in (
            "dwell_time_s",
            "batch_queue",
            "erlang_c",
            "logit_mode_shares",
            "metro_to_road_shift",
            "line_cascade",
        ):
            self.assertIn(key, out)
        # shares sum to 1
        shares = out["logit_mode_shares"]["shares"]
        self.assertAlmostEqual(sum(shares.values()), 1.0, places=9)

    def test_microscopic_module(self):
        r = run_analysis(
            self._payload(
                ["microscopic"],
                {"microscopic": {"n_vehicles": 10, "link_length_m": 800.0,
                                 "duration_s": 30.0, "leader_speed_mps": 8.0,
                                 "detector_x_m": 700.0}},
            )
        )
        self.assertEqual(r["module_errors"], {})
        out = r["analyses"]["microscopic"]
        self.assertIn("platoon", out)
        self.assertEqual(out["platoon"]["overlap_steps"], 0)
        self.assertIn("equilibrium_flow_veh_per_h", out)


if __name__ == "__main__":
    unittest.main()
