"""Tests for the analysis endpoint module (analysis.py)."""

import unittest

import analysis


SCENARIO = {
    "seed": 7,
    "duration_minutes": 15,
    "demand_pcu_per_hour": 1500,
    "closed_link_id": None,
    "demand_reduction_percent": 10,
    "rainfall_intensity_mm_per_hour": 10,
    "curve_number": 90,
    "rainfall_profile": "uniform",
    "idf_parameters": None,
    "couple_flood_to_traffic": False,
    "edge_depth_mode": "max",
    "enable_pumps": False,
}


class TestValidateAnalysisRequest(unittest.TestCase):
    def test_valid(self):
        req = analysis.validate_analysis_request(
            {"scenario": SCENARIO, "modules": ["demand"], "params": {}}
        )
        self.assertEqual(req["modules"], ["demand"])

    def test_missing_scenario(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request({"modules": ["demand"]})

    def test_bad_module(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request(
                {"scenario": SCENARIO, "modules": ["bogus"]}
            )

    def test_empty_modules(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request(
                {"scenario": SCENARIO, "modules": []}
            )

    def test_duplicate_modules(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request(
                {"scenario": SCENARIO, "modules": ["demand", "demand"]}
            )

    def test_unknown_field(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request(
                {"scenario": SCENARIO, "modules": ["demand"], "extra": 1}
            )

    def test_params_too_large(self):
        with self.assertRaises(ValueError):
            analysis.validate_analysis_request(
                {
                    "scenario": SCENARIO,
                    "modules": ["demand"],
                    "params": {"blob": "x" * (analysis.MAX_PARAMS_BYTES + 1)},
                }
            )


class TestRunAnalysis(unittest.TestCase):
    def test_all_modules_run(self):
        payload = {
            "scenario": SCENARIO,
            "modules": list(analysis.VALID_MODULES),
            "params": {
                "monte_carlo": {"n_runs": 2},
                "nsga2": {"pop_size": 12, "generations": 8},
                "metrics": {"observed": [1, 2], "simulated": [1.1, 1.9]},
            },
        }
        result = analysis.run_analysis(payload)
        self.assertEqual(result["module_errors"], {})
        for module in analysis.VALID_MODULES:
            self.assertIn(module, result["analyses"])
        self.assertIn("price_of_anarchy", result["analyses"]["assignment"])
        self.assertIn("resilience_triangle", result["analyses"]["resilience"])
        self.assertEqual(
            result["analyses"]["monte_carlo"]["n_runs"], 2
        )

    def test_module_error_isolated(self):
        # metrics module with bad params should error but not kill others
        payload = {
            "scenario": SCENARIO,
            "modules": ["metrics", "demand"],
            "params": {
                "metrics": {"observed": ["x"], "simulated": [1]},
            },
        }
        result = analysis.run_analysis(payload)
        self.assertIn("metrics", result["module_errors"])
        self.assertIn("demand", result["analyses"])

    def test_invalid_scenario_rejected(self):
        bad = dict(SCENARIO, duration_minutes=999)
        with self.assertRaises(ValueError):
            analysis.run_analysis({"scenario": bad, "modules": ["demand"]})

    def test_coupled_demand_module(self):
        payload = {
            "scenario": SCENARIO,
            "modules": ["coupled_demand"],
            "params": {
                "coupled_demand": {
                    "pax_demand_per_hour": 5000,
                    "metro_minutes": 20,
                }
            },
        }
        result = analysis.run_analysis(payload)
        self.assertEqual(result["module_errors"], {})
        out = result["analyses"]["coupled_demand"]
        self.assertIn("added_demand_pcu_per_hour", out)
        self.assertIn("baseline_metrics", out)
        self.assertIn("coupled_metrics", out)
        self.assertIn("delta_delay_pcu_hours", out)
        self.assertGreaterEqual(out["added_demand_pcu_per_hour"], 0)


if __name__ == "__main__":
    unittest.main()
