"""Batch-9 tests: micro<->macro fundamental-diagram consistency (micro_macro)."""

import unittest

import analysis
import microscopic


class TestIdmDensitySpeed(unittest.TestCase):
    def test_free_flow_at_low_density(self):
        v = microscopic.idm_equilibrium_speed_at_density(1e-4)
        self.assertIsNotNone(v)
        self.assertAlmostEqual(v, microscopic.DEFAULT_IDM["v0"], places=2)

    def test_jam_returns_none(self):
        # denser than IDM jam: 1/(s0+l_veh) ~ 142.9 veh/km -> k=0.2 veh/m
        self.assertIsNone(microscopic.idm_equilibrium_speed_at_density(0.2))

    def test_monotonic_decreasing(self):
        vs = [
            microscopic.idm_equilibrium_speed_at_density(k)
            for k in (0.01, 0.03, 0.06, 0.09)
        ]
        self.assertTrue(all(v is not None for v in vs))
        self.assertTrue(all(a > b for a, b in zip(vs, vs[1:])))

    def test_ctm_triangular_branch(self):
        # free branch
        self.assertAlmostEqual(
            microscopic.ctm_speed_at_density(0.01, 13.9, 1800.0, 150.0), 13.9
        )
        # congested branch below jam
        v = microscopic.ctm_speed_at_density(0.12, 13.9, 1800.0, 150.0)
        self.assertLess(v, 13.9)
        self.assertGreater(v, 0.0)


class TestCompareFD(unittest.TestCase):
    LINK = {
        "id": "t-01",
        "name": "test link",
        "lanes": 2,
        "free_speed_mps": 13.9,
        "capacity_pcu_per_hour_per_lane": 1800.0,
        "jam_density_pcu_per_km_per_lane": 150.0,
    }

    def test_compare_shape(self):
        r = microscopic.compare_fundamental_diagrams(self.LINK, n_points=7)
        self.assertEqual(r["link_id"], "t-01")
        self.assertEqual(len(r["points"]), 7)
        self.assertIsNotNone(r["max_abs_diff_mps"])
        for pt in r["points"]:
            self.assertIn("v_ctm_mps", pt)
            self.assertIn("v_idm_mps", pt)

    def test_n_points_validation(self):
        with self.assertRaises(ValueError):
            microscopic.compare_fundamental_diagrams(self.LINK, n_points=2)


class TestMicroMacroModule(unittest.TestCase):
    SCENARIO = {
        "seed": 7,
        "duration_minutes": 30,
        "demand_pcu_per_hour": 4800,
        "rainfall_intensity_mm_per_hour": 0,
        "curve_number": 88,
        "rainfall_profile": "uniform",
        "enable_pumps": False,
        "couple_flood_to_traffic": False,
        "demand_reduction_percent": 0,
    }

    def test_module_runs_all_links(self):
        r = analysis.run_analysis(
            {"scenario": self.SCENARIO, "modules": ["micro_macro"]}
        )
        self.assertNotIn("error", r["analyses"]["micro_macro"])
        m = r["analyses"]["micro_macro"]
        self.assertGreater(len(m["links"]), 0)
        self.assertIn("worst_link", m)

    def test_platoon_check_close_to_prediction(self):
        r = analysis.run_analysis(
            {
                "scenario": self.SCENARIO,
                "modules": ["micro_macro"],
                "params": {"micro_macro": {"platoon_check": True}},
            }
        )
        pc = r["analyses"]["micro_macro"]["platoon_check"]
        self.assertIsNotNone(pc)
        self.assertEqual(pc["overlap_steps"], 0)
        # analytic IDM inversion verified by the platoon simulator within 5%
        self.assertAlmostEqual(pc["speed_ratio"], 1.0, delta=0.05)

    def test_link_ids_filter(self):
        r = analysis.run_analysis(
            {
                "scenario": self.SCENARIO,
                "modules": ["micro_macro"],
                "params": {"micro_macro": {"link_ids": ["edge-01"], "platoon_check": False}},
            }
        )
        m = r["analyses"]["micro_macro"]
        self.assertEqual(len(m["links"]), 1)
        self.assertIsNone(m["platoon_check"])

    def test_bad_link_ids(self):
        r = analysis.run_analysis(
            {
                "scenario": self.SCENARIO,
                "modules": ["micro_macro"],
                "params": {"micro_macro": {"link_ids": ["nope"], "platoon_check": False}},
            }
        )
        self.assertIn("error", r["analyses"]["micro_macro"])


if __name__ == "__main__":
    unittest.main()
