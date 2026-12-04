"""Batch-16 tests: waternet WTR sector-pack lite (Hazen-Williams Newton solver)."""

import unittest

import analysis
import waternet


def _single_pipe_network():
    nodes = [
        {"id": "res", "elevation_m": 10.0, "fixed_head_m": 30.0},
        {"id": "j1", "elevation_m": 5.0, "demand_m3s": 0.010},
    ]
    links = [
        {"id": "p1", "from": "res", "to": "j1", "diameter_mm": 200, "length_m": 500.0, "c_hw": 130.0}
    ]
    return nodes, links


class TestWaternetValidation(unittest.TestCase):
    def test_no_reservoir_rejected(self):
        nodes = [{"id": "a", "elevation_m": 0.0, "demand_m3s": 0.01}]
        with self.assertRaises(ValueError):
            waternet.solve_network(nodes, [])

    def test_duplicate_node_rejected(self):
        nodes = [
            {"id": "r", "elevation_m": 0.0, "fixed_head_m": 10.0},
            {"id": "r", "elevation_m": 0.0, "fixed_head_m": 10.0},
        ]
        with self.assertRaises(ValueError):
            waternet.solve_network(nodes, [])

    def test_unknown_node_rejected(self):
        nodes, links = _single_pipe_network()
        links[0]["to"] = "ghost"
        with self.assertRaises(ValueError):
            waternet.solve_network(nodes, links)

    def test_bad_pipe_params_rejected(self):
        with self.assertRaises(ValueError):
            waternet._hw_conductance(0.1, 100.0, 0.0)
        with self.assertRaises(ValueError):
            waternet._hw_conductance(-0.1, 100.0, 130.0)
        with self.assertRaises(ValueError):
            waternet._hw_conductance(0.1, -100.0, 130.0)


class TestWaternetSolver(unittest.TestCase):
    def test_single_pipe_analytic_flow(self):
        nodes, links = _single_pipe_network()
        r = waternet.solve_network(nodes, links)
        self.assertTrue(r["converged"])
        # Q must equal demand (only sink)
        self.assertAlmostEqual(r["links"][0]["flow_m3s"], 0.010, places=7)
        # headloss = reservoir head - junction head; junction head > elevation
        j1 = next(n for n in r["nodes"] if n["id"] == "j1")
        self.assertGreater(j1["pressure_head_m"], 0.0)
        self.assertAlmostEqual(
            r["links"][0]["headloss_m"],
            30.0 - j1["head_m"],
            places=4,
        )

    def test_series_pipes_same_flow_additive_loss(self):
        nodes = [
            {"id": "res", "elevation_m": 0.0, "fixed_head_m": 40.0},
            {"id": "j1", "elevation_m": 0.0, "demand_m3s": 0.0},
            {"id": "j2", "elevation_m": 0.0, "demand_m3s": 0.02},
        ]
        links = [
            {"id": "p1", "from": "res", "to": "j1", "diameter_mm": 200, "length_m": 500.0, "c_hw": 130.0},
            {"id": "p2", "from": "j1", "to": "j2", "diameter_mm": 200, "length_m": 500.0, "c_hw": 130.0},
        ]
        r = waternet.solve_network(nodes, links)
        self.assertTrue(r["converged"])
        q1 = r["links"][0]["flow_m3s"]
        q2 = r["links"][1]["flow_m3s"]
        self.assertAlmostEqual(q1, q2, places=9)
        self.assertAlmostEqual(q1, 0.02, places=7)
        # identical pipes -> equal headloss
        self.assertAlmostEqual(
            r["links"][0]["headloss_m"], r["links"][1]["headloss_m"], places=5
        )

    def test_parallel_pipes_split_by_conductance(self):
        nodes = [
            {"id": "res", "elevation_m": 0.0, "fixed_head_m": 30.0},
            {"id": "j1", "elevation_m": 0.0, "demand_m3s": 0.02},
        ]
        # two identical parallel pipes -> equal split
        links = [
            {"id": "p1", "from": "res", "to": "j1", "diameter_mm": 150, "length_m": 400.0, "c_hw": 130.0},
            {"id": "p2", "from": "res", "to": "j1", "diameter_mm": 150, "length_m": 400.0, "c_hw": 130.0},
        ]
        r = waternet.solve_network(nodes, links)
        self.assertTrue(r["converged"])
        self.assertAlmostEqual(
            r["links"][0]["flow_m3s"], r["links"][1]["flow_m3s"], places=9
        )
        self.assertAlmostEqual(
            r["links"][0]["flow_m3s"] + r["links"][1]["flow_m3s"],
            0.02,
            places=7,
        )

    def test_default_network_mass_balance(self):
        nodes, links = waternet.default_hanoi_lite_network()
        r = waternet.solve_network(nodes, links)
        self.assertTrue(r["converged"])
        self.assertLess(r["continuity_max_error_m3s"], 1e-6)
        total_demand = sum(n["demand_m3s"] for n in nodes if n.get("demand_m3s"))
        # reservoir outflow equals total demand
        res_link = next(l for l in r["links"] if l["from"] == "res-01")
        self.assertAlmostEqual(res_link["flow_m3s"], total_demand, places=6)
        self.assertEqual(r["low_pressure_nodes"], [])
        self.assertGreater(r["min_pressure_head_m"], waternet.MIN_PRESSURE_HEAD_M)

    def test_low_pressure_flagged(self):
        nodes = [
            {"id": "res", "elevation_m": 0.0, "fixed_head_m": 12.0},
            {"id": "j1", "elevation_m": 10.0, "demand_m3s": 0.05},
        ]
        links = [
            {"id": "p1", "from": "res", "to": "j1", "diameter_mm": 50, "length_m": 2000.0, "c_hw": 100.0}
        ]
        r = waternet.solve_network(nodes, links)
        self.assertIn("j1", r["low_pressure_nodes"])


class TestWaternetAnalysisModule(unittest.TestCase):
    def test_module_runs_via_run_analysis(self):
        out = analysis.run_analysis(
            {
                "scenario": {
                    "seed": 7,
                    "duration_minutes": 10,
                    "demand_pcu_per_hour": 1200,
                    "rainfall_intensity_mm_per_hour": 0,
                    "curve_number": 88,
                    "rainfall_profile": "uniform",
                    "enable_pumps": False,
                    "couple_flood_to_traffic": False,
                    "demand_reduction_percent": 0,
                },
                "modules": ["waternet"],
                "params": {},
            }
        )
        self.assertEqual(out["module_errors"], {})
        res = out["analyses"]["waternet"]
        self.assertTrue(res["converged"])
        self.assertIn("links", res)
        self.assertIn("note", res)


if __name__ == "__main__":
    unittest.main()
