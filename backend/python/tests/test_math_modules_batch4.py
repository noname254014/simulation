"""Tests for batch-4 advanced modules: multirate, equilibrium, chemistry,
assimilation, shallowwater, shield, max-pressure, powergrid dispatch,
viability-2d, invariant extras."""

import math
import unittest

import assimilation
import chemistry
import equilibrium
import invariants
import multirate
import powergrid
import shallowwater
import shield
import signals
from cascade import viability_2d_kernel


class TestMultirate(unittest.TestCase):
    def test_euler_runs(self):
        out = multirate.multirate_euler(
            lambda yf, ys, t: [-0.1 * yf[0]],
            lambda yf, ys, t: [0.5],
            [10.0],
            [0.0],
            t_span=2.0,
            h_slow=0.5,
            substeps=4,
        )
        self.assertEqual(len(out["series"]), 4)
        # fast decays, slow grows
        self.assertLess(out["series"][-1]["fast"][0], out["series"][0]["fast"][0])
        self.assertGreater(out["series"][-1]["slow"][0], 0.0)

    def test_queue_ctm_example_conserves_signs(self):
        out = multirate.queue_to_ctm_example(
            demand_per_step=5.0,
            capacity_per_step=8.0,
            queue0=20.0,
            t_span=10.0,
            h_slow=1.0,
            substeps=10,
        )
        self.assertEqual(out["scheme"], "multirate_rk2")
        q_final = out["final"]["slow"][0]
        self.assertGreaterEqual(q_final, -1e-9)

    def test_bad_params(self):
        with self.assertRaises(ValueError):
            multirate.multirate_euler(lambda a, b, t: a, lambda a, b, t: a, [1], [1], 1, 0, 1)


class TestEquilibrium(unittest.TestCase):
    def test_shapley_efficiency(self):
        out = equilibrium.shapley_cost_sharing_example()
        self.assertLess(out["efficiency_error"], 1e-9)
        self.assertAlmostEqual(out["sum_check"], out["characteristic_total"])

    def test_shapley_symmetric(self):
        # symmetric players get equal shares
        phi = equilibrium.shapley_value(["A", "B"], lambda S: 10.0 * len(S))
        self.assertAlmostEqual(phi["A"], phi["B"])

    def test_bayesian_finds_known_bne(self):
        # trivial game: row always wants T vs B regardless; col wants L vs R
        payoffs_row = {
            "low": {("T", "L"): (3, 0), ("T", "R"): (3, 0), ("B", "L"): (0, 0), ("B", "R"): (0, 0)},
            "high": {("T", "L"): (3, 0), ("T", "R"): (3, 0), ("B", "L"): (0, 0), ("B", "R"): (0, 0)},
        }
        payoffs_col = {
            ("T", "L"): (0, 2), ("T", "R"): (0, 1),
            ("B", "L"): (0, 2), ("B", "R"): (0, 1),
        }
        out = equilibrium.bayesian_nash_2x2(payoffs_row, payoffs_col, 0.5, 1.0, 1.0)
        self.assertTrue(any(b["row_low"] == "T" and b["column"] == "L" for b in out["bne"]))

    def test_mfg_converges(self):
        out = equilibrium.lq_mean_field_game(rho=0.5, theta=2.0, target=0.0, t_span=30.0)
        self.assertTrue(out["converged"])
        self.assertAlmostEqual(out["steady_state"]["x"], 0.0, places=1)


class TestChemistry(unittest.TestCase):
    def test_pss_ratio(self):
        out = chemistry.pss_steady_state(0.0, k1=0.05, k2=0.02, o3_background=40.0)
        self.assertAlmostEqual(out["NO2_to_NO_ratio"], 0.05 * 40.0 / 0.02)
        self.assertAlmostEqual(out["NO_ppb"] + out["NO2_ppb"], 1.0)

    def test_simulation_nonnegative_and_bounded(self):
        out = chemistry.simulate_no_no2_o3(t_end_min=60.0, dt_min=1.0)
        self.assertTrue(all(v >= 0 for v in out["min_values"].values()))
        self.assertGreater(out["final_ppb"]["O3"], -1e-9)


class TestAssimilation(unittest.TestCase):
    def test_enkf_tracks_constant(self):
        # scalar random walk observed near truth; filter should stay close
        F = [[1.0]]
        H = [[1.0]]
        Q = [[0.01]]
        R = [[0.1]]
        obs = [[5.0 + 0.05 * i] for i in range(20)]
        out = assimilation.enkf_run(
            F, H, Q, R,
            x0_mean=[0.0], x0_cov_diag=[10.0],
            observations=obs, n_ensemble=100, seed=1,
        )
        last = out["filtered_means"][-1][0]
        self.assertAlmostEqual(last, obs[-1][0], delta=0.5)


class TestShallowWater(unittest.TestCase):
    def test_dam_break_mass_conserved(self):
        out = shallowwater.simulate_dam_break(
            length_m=200.0, nx=40, h_left=1.0, h_right=0.2, t_end=5.0
        )
        self.assertLess(out["mass_error_rel"], 0.02)
        self.assertGreater(out["max_depth_final"], out["min_depth_final"])
        self.assertGreaterEqual(out["min_depth_final"], 0.0)


class TestShield(unittest.TestCase):
    def test_shield_clamps_violation(self):
        out = shield.shield_filter(
            state={"queue": 8.0},
            proposed_action={"queue": 5.0},  # would push to 13 > limit 10
            constraints=[{"state_key": "queue", "limit": 10.0, "direction": "max"}],
        )
        self.assertTrue(out["was_modified"])
        self.assertLessEqual(8.0 + out["safe_action"]["queue"], 10.0 + 1e-9)

    def test_ood_score(self):
        in_dist = shield.ood_score([0.1, -0.2], [0.0, 0.0], [1.0, 1.0])
        out_dist = shield.ood_score([10.0, 10.0], [0.0, 0.0], [1.0, 1.0])
        self.assertFalse(in_dist["is_ood"])
        self.assertTrue(out_dist["is_ood"])


class TestMaxPressure(unittest.TestCase):
    def test_pressure_direction(self):
        out = signals.max_pressure_step(
            node_occupancy={},
            link_occupancy={"in": 10.0, "out": 3.0},
            movements=[{"id": "m1", "from": "in", "to": "out", "node": "n1"}],
        )
        self.assertEqual(len(out["chosen"]), 1)
        self.assertAlmostEqual(out["chosen"][0]["pressure"], 7.0)

    def test_no_positive_pressure_no_flow(self):
        out = signals.max_pressure_step(
            node_occupancy={},
            link_occupancy={"in": 2.0, "out": 9.0},
            movements=[{"id": "m1", "from": "in", "to": "out", "node": "n1"}],
        )
        self.assertEqual(out["chosen"], [])


class TestPowerGridExtras(unittest.TestCase):
    def test_dispatch_merit_order(self):
        gens = [
            {"id": "cheap", "pmin_mw": 0, "pmax_mw": 50, "cost_per_mwh": 20},
            {"id": "exp", "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 60},
        ]
        out = powergrid.economic_dispatch(80, gens)
        self.assertTrue(out["feasible"])
        by_id = {d["id"]: d["p_mw"] for d in out["dispatch"]}
        self.assertEqual(by_id["cheap"], 50)
        self.assertAlmostEqual(by_id["exp"], 30)

    def test_dispatch_unserved(self):
        out = powergrid.economic_dispatch(
            500, [{"id": "g", "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 10}]
        )
        self.assertFalse(out["feasible"])
        self.assertAlmostEqual(out["unserved_mw"], 400)

    def test_battery_arbitrage_shape(self):
        prices = [10, 10, 50, 50, 10, 10]
        out = powergrid.battery_arbitrage(prices, 10.0, 5.0)
        self.assertEqual(len(out["actions"]), 6)
        acts = {a["action"] for a in out["actions"]}
        self.assertIn("charge", acts)
        self.assertIn("discharge", acts)


class TestViability2D(unittest.TestCase):
    def test_stable_point_viable(self):
        # x' = -x keeps origin viable inside unit box
        out = viability_2d_kernel(
            (-1, 1), (-1, 1),
            f=lambda x, y, ux, uy: (-x + ux, -y + uy),
            safe_set=lambda x, y: x * x + y * y <= 0.81,
            controls=[(0.0, 0.0)],
            dt=0.5, steps=10, grid=9,
        )
        self.assertTrue(out["viable"])
        self.assertGreater(out["n_viable"], 0)


class TestInvariantExtras(unittest.TestCase):
    def test_clean_run_passes(self):
        run = {
            "baseline": {
                "series": [
                    {"minute": 0, "vehicles_in_network": 1, "origin_queue_pcu": 0},
                    {"minute": 1, "vehicles_in_network": 2, "origin_queue_pcu": 0},
                ],
                "metrics": {"entered_pcu": 2, "exited_pcu": 1, "remaining_pcu": 1},
                "links": [{"congestion_ratio": 0.5}],
            },
            "flood_lite": {"series": [{"minute": 0, "max_depth_m": 0.1, "storage_volume_m3": 5, "runoff_volume_m3": 3}]},
        }
        out = invariants.check_run_extras(run)
        self.assertTrue(out["ok"], out["checks"])

    def test_negative_vehicles_fails(self):
        run = {
            "baseline": {
                "series": [{"minute": 0, "vehicles_in_network": -1, "origin_queue_pcu": 0}],
                "metrics": {"entered_pcu": 0, "exited_pcu": 0, "remaining_pcu": 0},
            },
            "flood_lite": {"series": []},
        }
        out = invariants.check_run_extras(run)
        self.assertFalse(out["ok"])
        self.assertFalse(out["checks"]["traffic_nonnegative"]["ok"])


if __name__ == "__main__":
    unittest.main()
