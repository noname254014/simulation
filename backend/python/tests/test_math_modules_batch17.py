"""Batch-17 tests: hazard.py HAZ-lite fragility/depth-damage on flood_lite."""

import unittest

import analysis
import hazard
import simulator


def _flood(depths_per_cell):
    """Minimal flood_lite-shaped dict: series of per-cell depths."""
    series = [
        {"minute": float(i + 1), "depths_m": list(depths)}
        for i, depths in enumerate(depths_per_cell)
    ]
    return {"series": series, "peak_depths_by_cell_m": [max(d) for d in zip(*depths_per_cell)] if depths_per_cell else []}


class TestFragility(unittest.TestCase):
    def test_zero_depth_zero_prob(self):
        self.assertEqual(hazard.fragility_exceedance(0.0, 1.0, 0.4), 0.0)

    def test_monotonic_and_bounds(self):
        p1 = hazard.fragility_exceedance(0.5, 1.0, 0.4)
        p2 = hazard.fragility_exceedance(1.0, 1.0, 0.4)
        p3 = hazard.fragility_exceedance(2.0, 1.0, 0.4)
        self.assertTrue(0.0 < p1 < p2 < p3 < 1.0)
        # at theta, lognormal median -> P ≈ 0.5
        self.assertAlmostEqual(p2, 0.5, places=6)

    def test_bad_params(self):
        with self.assertRaises(ValueError):
            hazard.fragility_exceedance(1.0, 0.0, 0.4)
        with self.assertRaises(ValueError):
            hazard.fragility_exceedance(1.0, 1.0, -0.1)


class TestDepthDamage(unittest.TestCase):
    def test_interpolation_and_clamp(self):
        table = [(0.0, 0.0), (1.0, 0.5), (2.0, 1.0)]
        self.assertEqual(hazard.depth_damage_fraction(0.0, table), 0.0)
        self.assertAlmostEqual(hazard.depth_damage_fraction(0.5, table), 0.25)
        self.assertAlmostEqual(hazard.depth_damage_fraction(1.5, table), 0.75)
        self.assertEqual(hazard.depth_damage_fraction(5.0, table), 1.0)
        self.assertEqual(hazard.depth_damage_fraction(-1.0, table), 0.0)

    def test_default_table_monotonic(self):
        prev = -1.0
        for d in [i * 0.1 for i in range(0, 50)]:
            r = hazard.depth_damage_fraction(d)
            self.assertGreaterEqual(r, prev)
            self.assertTrue(0.0 <= r <= 1.0)
            prev = r


class TestEventDamage(unittest.TestCase):
    def test_peak_depth_and_table_damage(self):
        # cell 0 depths over 3 minutes: 0.0 -> 0.2 -> 0.1 (peak 0.2)
        flood = _flood([[0.0, 0.0], [0.2, 0.0], [0.1, 0.0]])
        assets = [
            {"id": "a1", "cell_index": 0, "replacement_value": 100.0,
             "depth_damage_table": [(0.0, 0.0), (0.2, 1.0)]}
        ]
        out = hazard.event_damage(flood, assets)
        self.assertAlmostEqual(out["assets"][0]["peak_depth_m"], 0.2)
        self.assertAlmostEqual(out["assets"][0]["damage_ratio"], 1.0)
        self.assertAlmostEqual(out["total_expected_loss"], 100.0)

    def test_fragility_method(self):
        flood = _flood([[1.0]])
        assets = [
            {"id": "a1", "cell_index": 0, "replacement_value": 100.0,
             "fragility": {"theta_m": 1.0, "beta": 0.4}}
        ]
        out = hazard.event_damage(flood, assets)
        self.assertEqual(out["assets"][0]["method"], "fragility_lognormal")
        self.assertAlmostEqual(out["assets"][0]["damage_ratio"], 0.5, places=6)

    def test_unknown_cell_rejected(self):
        flood = _flood([[0.1]])
        assets = [{"id": "a1", "cell_index": 5, "replacement_value": 1.0}]
        with self.assertRaises(ValueError):
            hazard.event_damage(flood, assets)


class TestHazardModule(unittest.TestCase):
    def test_runs_on_real_flood_output(self):
        r = simulator.run_scenario(
            {
                "seed": 7,
                "duration_minutes": 15,
                "demand_pcu_per_hour": 1200,
                "rainfall_intensity_mm_per_hour": 60,
                "curve_number": 88,
                "rainfall_profile": "uniform",
                "enable_pumps": True,
                "couple_flood_to_traffic": False,
                "demand_reduction_percent": 0,
            }
        )
        out = analysis.run_analysis(
            {
                "scenario": r["scenario"],
                "modules": ["hazard"],
                "params": {},
            }
        )
        self.assertEqual(out["module_errors"], {})
        res = out["analyses"]["hazard"]
        self.assertIn("damage", res)
        self.assertEqual(res["damage"]["n_assets"], 5)
        self.assertGreaterEqual(res["max_depth_m"], 0.0)
        # heavy uniform rain -> some asset should be damaged
        self.assertGreater(res["damage"]["total_expected_loss"], 0.0)


if __name__ == "__main__":
    unittest.main()
