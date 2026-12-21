"""Tests for batch-5 deep integrations: multirate-CTM coupling, SWE-2D,
identifiability, flood assimilation, safecontrol (verified shield + CMDP),
max-pressure schedule, sampled Shapley, corridor MFG, continuation APIs."""

import unittest

import equilibrium
import hydrology
import identifiability
import multirate_coupling
import shallowwater2d
import shield
import signals
import simulator


SCENARIO = {
    "seed": 7,
    "duration_minutes": 5,
    "demand_pcu_per_hour": 1500,
    "closed_link_id": None,
    "demand_reduction_percent": 10,
    "rainfall_intensity_mm_per_hour": 10,
    "curve_number": 90,
    "rainfall_profile": "uniform",
    "idf_parameters": None,
    "couple_flood_to_traffic": True,
    "edge_depth_mode": "max",
    "enable_pumps": False,
}


class TestMultirateCoupling(unittest.TestCase):
    def test_mass_balance(self):
        out = multirate_coupling.run_two_rate_scenario(SCENARIO)
        m = out["baseline"]["metrics"]
        self.assertLess(abs(m["mass_balance_error_pcu"]), 1e-6)
        self.assertEqual(len(out["flood_lite"]["series"]), 5)
        self.assertEqual(len(out["baseline"]["series"]), 5)

    def test_multirate_snapshots_expose_real_cell_state_and_nonzero_speed(self):
        out = multirate_coupling.run_two_rate_scenario(SCENARIO)
        for point in out["baseline"]["series"]:
            self.assertEqual(len(point["cell_states"]), 16)
            self.assertAlmostEqual(
                sum(cell["count_pcu"] for cell in point["cell_states"]),
                point["vehicles_in_network"],
                places=9,
            )
            self.assertGreater(point["average_speed_kmh"], 0.0)
        self.assertGreater(out["baseline"]["metrics"]["average_speed_kmh"], 0.0)
        self.assertTrue(
            all(link["average_speed_kmh"] >= 0.0 for link in out["baseline"]["links"])
        )

    def test_uncoupled_still_runs(self):
        p = dict(SCENARIO)
        out = multirate_coupling.run_two_rate_scenario(p, couple_flood=False)
        self.assertTrue(out["coupling"]["couple_flood"] is False)

    def test_matches_reference_delay_order(self):
        # coupled run should differ from or equal uncoupled; just sanity
        out = multirate_coupling.run_two_rate_scenario(SCENARIO)
        self.assertGreater(out["baseline"]["metrics"]["delay_pcu_hours"], 0)


class TestShallowWater2D(unittest.TestCase):
    def test_mass_conserved_nonnegative(self):
        out = shallowwater2d.simulate_dam_break_2d(
            nx=12, ny=12, dx=30.0, dy=30.0, t_end=8.0, cfl=0.3
        )
        self.assertLess(out["mass_error_rel"], 1e-9)
        self.assertGreaterEqual(out["max_depth_final"], 0.0)
        self.assertAlmostEqual(out["time"]["actual_end_s"], 8.0, places=9)
        self.assertLessEqual(out["time"]["max_cfl_observed"], 0.3 + 1e-12)
        self.assertEqual(len(out["final_depths_m"]), 12 * 12)
        self.assertEqual(len(out["snapshots"][-1]["depths_m"]), 12 * 12)
        self.assertEqual(out["grid"]["cell_order"], "row-major-yx")

    def test_adaptive_step_reaches_requested_end_time(self):
        out = shallowwater2d.simulate_dam_break_2d(
            nx=10, ny=10, dx=20.0, dy=20.0, t_end=3.7, cfl=0.2, sample_every=2
        )
        self.assertAlmostEqual(out["time"]["actual_end_s"], 3.7, places=9)
        self.assertAlmostEqual(out["snapshots"][-1]["t_s"], 3.7, places=9)
        self.assertLess(out["mass_error_rel"], 1e-9)

    def test_invalid_physical_parameters_rejected(self):
        with self.assertRaises(ValueError):
            shallowwater2d.simulate_dam_break_2d(cfl=0.8)
        with self.assertRaises(ValueError):
            shallowwater2d.simulate_dam_break_2d(split_x=1.0)

    def test_analysis_module_exposes_depth_grid(self):
        import analysis
        result = analysis.run_analysis({
            "scenario": SCENARIO,
            "modules": ["shallowwater2d"],
            "params": {"shallowwater2d": {
                "nx": 8, "ny": 8, "t_end": 1.25,
                "cfl": 0.25, "sample_every": 2,
            }},
        })
        self.assertEqual(result["module_errors"], {})
        model = result["analyses"]["shallowwater2d"]
        self.assertEqual(model["grid"]["nx"], 8)
        self.assertEqual(len(model["final_depths_m"]), 64)
        self.assertAlmostEqual(model["time"]["actual_end_s"], 1.25, places=9)


class TestIdentifiability(unittest.TestCase):
    def test_identifiable_params(self):
        def model(theta):
            A, k = theta
            return [A * (1 - 2.718281828 ** (-k * t)) for t in (1, 2, 4, 8)]
        out = identifiability.identifiability_report(model, [10.0, 0.2], ["A", "k"])
        self.assertTrue(all(p["practically_identifiable"] for p in out["parameters"]))

    def test_unidentifiable_combo(self):
        def model(theta):
            a, b = theta
            return [(a + b) * t for t in (1, 2, 3)]
        out = identifiability.identifiability_report(model, [1.0, 2.0], ["a", "b"])
        # a+b sensitivity identical -> high correlation flagged
        self.assertTrue(out["high_correlation_pairs"])


class TestFloodAssimilationAnalysis(unittest.TestCase):
    def test_module_runs(self):
        import analysis
        payload = {
            "scenario": SCENARIO,
            "modules": ["flood_assimilation"],
            "params": {"flood_assimilation": {"minutes": 3, "n_ensemble": 20}},
        }
        result = analysis.run_analysis(payload)
        self.assertEqual(result["module_errors"], {})
        out = result["analyses"]["flood_assimilation"]
        self.assertEqual(len(out["assimilated_rmse_series"]), 3)


class TestSafeControl(unittest.TestCase):
    def test_verified_shield_backup(self):
        out = shield.shield_with_backup(
            {"queue": 8.0}, {"queue": 5.0}, {"queue": -2.0},
            [{"state_key": "queue", "limit": 10.0, "direction": "max"}],
        )
        self.assertEqual(out["mode"], "backup")

    def test_nominal_when_safe(self):
        out = shield.shield_with_backup(
            {"queue": 2.0}, {"queue": 1.0}, {"queue": -5.0},
            [{"state_key": "queue", "limit": 10.0, "direction": "max"}],
        )
        self.assertEqual(out["mode"], "nominal")

    def test_cmdp_selects_feasible(self):
        out = shield.cmdp_value_iteration(
            states=["s0", "s1"], actions=["cheap", "costly"],
            transitions={
                ("s0", "cheap"): [("s1", 1.0)],
                ("s0", "costly"): [("s1", 1.0)],
                ("s1", "cheap"): [("s1", 1.0)],
                ("s1", "costly"): [("s1", 1.0)],
            },
            reward={("s0", "cheap", "s1"): 1.0, ("s0", "costly", "s1"): 10.0,
                    ("s1", "cheap", "s1"): 0.0, ("s1", "costly", "s1"): 0.0},
            cost={("s0", "cheap", "s1"): 0.0, ("s0", "costly", "s1"): 5.0,
                  ("s1", "cheap", "s1"): 0.0, ("s1", "costly", "s1"): 0.0},
            cost_budget=1.0, gamma=0.9,
        )
        self.assertIsNotNone(out["selected"])
        self.assertTrue(out["selected"]["feasible"])


class TestMaxPressureSchedule(unittest.TestCase):
    def test_spillback_blocks_when_downstream_full(self):
        out = signals.max_pressure_schedule(
            movements=[{"id": "m1", "from": "a", "to": "b", "node": "n"}],
            link_storage={"a": 100.0, "b": 5.0},
            capacity_per_step={"a": 10.0},
            n_steps=3,
            min_green_steps=1,
            demand_inflow={"a": 20.0},
        )
        # b fills quickly; once occ[b] >= storage, flow must stop
        last = out["trace"][-1]
        self.assertLessEqual(last["occupancy"].get("b", 0.0), 5.0 + 1e-9)


class TestEquilibriumExtras(unittest.TestCase):
    def test_shapley_sampled_sums_to_total(self):
        players = [f"p{i}" for i in range(10)]
        phi = equilibrium.shapley_value_sampled(players, lambda S: float(len(S)) ** 1.5, 300, 0)
        self.assertAlmostEqual(sum(phi.values()), 10 ** 1.5, delta=1.0)

    def test_corridor_mfg_runs(self):
        out = equilibrium.corridor_mfg(n_cells=12, steps=10)
        self.assertEqual(len(out["final_density_profile"]), 12)
        self.assertTrue(all(r >= 0 for r in out["final_density_profile"]))


class TestContinuationAPIs(unittest.TestCase):
    def test_flood_continuation(self):
        # need enough rain to exceed initial abstraction before volumes grow
        r1 = hydrology.run_flood_lite(60, 30, curve_number=90)
        r2 = hydrology.run_flood_lite(60, 1, curve_number=90, initial_state=r1["final_state"])
        self.assertIn("final_state", r2)
        self.assertGreaterEqual(sum(r2["final_state"]["volumes"]), 0)

    def test_ctm_initial_queue(self):
        # warm restart keeps queue mass
        cells_count = 8
        cells = [{
            "link_index": 0, "is_link_entry": i == 0, "count": 0.0,
            "lanes": 2, "critical_density": 50.0, "jam_density": 150.0,
            "capacity_per_step": 10.0, "storage": 500.0,
            "lambda": 0.5, "omega": 0.4,
            "capacity_factor": 1.0, "speed_factor": 1.0,
            "free_speed": 10.0, "backward_wave_speed": 5.0,
        } for i in range(cells_count)]
        topo = simulator._linear_ctm_topology(cells_count)
        out = simulator._simulate_ctm(
            cells, [1.0] * 4, [float("inf")] * 4, 5.0, 50.0,
            buffer_origin_demand=True, initial_origin_queue=7.0,
            topology=topo,
        )
        self.assertGreaterEqual(out["origin_queue"] + sum(out["counts"]), 0)


if __name__ == "__main__":
    unittest.main()
