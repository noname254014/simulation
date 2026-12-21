"""Batch-6 tests: spec section 9/10/11/14/15 additions + SPF framework."""

import unittest

import airquality
import optimize
import powergrid
import rgcn
import sectorpack
import shield
import si


class TestPowerGridExtras(unittest.TestCase):
    def test_wind_power_curve_golden(self):
        # spec 9.4 golden: v=8 -> 0.2851, v=12 -> 1, v=25 -> 0
        self.assertAlmostEqual(powergrid.wind_power_fraction(8.0)["fraction"], 0.2851, places=3)
        self.assertAlmostEqual(powergrid.wind_power_fraction(12.0)["fraction"], 1.0)
        self.assertEqual(powergrid.wind_power_fraction(25.0)["fraction"], 0.0)
        self.assertEqual(powergrid.wind_power_fraction(2.0)["fraction"], 0.0)

    def test_pv_power(self):
        r = powergrid.pv_power_kw(800.0, 1000.0, eta=0.2, temp_c=25.0)
        self.assertAlmostEqual(r["power_kw"], 160.0)
        # temperature derate: gamma=-0.004, Tc=45 -> factor 1-(-0.004*20)=1.08
        r2 = powergrid.pv_power_kw(800.0, 1000.0, eta=0.2, temp_c=45.0)
        self.assertAlmostEqual(r2["power_kw"], 160.0 * 1.08, places=3)

    def test_n1_security(self):
        # spec 9.2 example network; generous ratings -> secure
        branches = [(0, 1, 0.1), (1, 2, 0.1), (2, 3, 0.1), (3, 0, 0.1), (0, 2, 0.2)]
        inj = {1: -0.8, 2: 0.5, 3: 0.3}
        r = powergrid.n1_security(4, branches, inj, [10.0] * 5, ref=0)
        self.assertTrue(r["n1_secure"])
        self.assertEqual(r["n_violations"], 0)
        # tight rating on branch (1,2) whose base flow is ~0.48 -> outage of (0,2) overloads
        r2 = powergrid.n1_security(4, branches, inj, [10.0, 0.3, 10.0, 10.0, 10.0], ref=0)
        self.assertFalse(r2["n1_secure"])
        self.assertGreater(r2["n_violations"], 0)

    def test_dc_opf_lp(self):
        branches = [(0, 1, 0.1), (1, 2, 0.1), (2, 3, 0.1), (3, 0, 0.1), (0, 2, 0.2)]
        gens = [
            {"id": "g1", "bus": 1, "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 30},
            {"id": "g2", "bus": 2, "pmin_mw": 0, "pmax_mw": 100, "cost_per_mwh": 55},
        ]
        r = powergrid.dc_opf_lp(4, branches, gens, {3: 80.0}, [100.0] * 5, ref=0)
        self.assertEqual(r["status"], "optimal")
        total = sum(r["dispatch_mw"].values())
        self.assertAlmostEqual(total, 80.0)
        # cheaper gen g1 should carry most output
        self.assertGreater(r["dispatch_mw"]["g1"], r["dispatch_mw"]["g2"])


class TestAirQualityExtras(unittest.TestCase):
    def test_briggs_urban_sigma_golden(self):
        # spec 10.3 golden: class C at x=100 -> sy=21.57, sz=20.0
        self.assertAlmostEqual(airquality.brigg_urban_sigma(100, "C", "y"), 21.57, places=1)
        self.assertAlmostEqual(airquality.brigg_urban_sigma(100, "C", "z"), 20.0, places=1)
        self.assertAlmostEqual(airquality.brigg_urban_sigma(1000, "D", "y"), 135.22, places=0)

    def test_gauss_ground_conc_golden(self):
        # Q=1 g/s, u=3, x=200, H=0: C=62.7 (class C), 126.7 (class D)
        self.assertAlmostEqual(airquality.gauss_ground_conc(1, 3, 200, 0, 0, "C"), 62.7, delta=0.5)
        self.assertAlmostEqual(airquality.gauss_ground_conc(1, 3, 200, 0, 0, "D"), 126.7, delta=0.5)
        # H=20 class D -> ~96.7
        self.assertAlmostEqual(
            airquality.gauss_ground_conc(1, 3, 200, 0, 20, "D"), 96.7, delta=1.0
        )

    def test_line_source_golden(self):
        # q_l=1e-3 g/(m s), u=3, class D: x=100/200/500 -> 19.28/9.78/4.07
        self.assertAlmostEqual(airquality.line_source_conc(1e-3, 3, 100, 0, "D"), 19.28, places=1)
        self.assertAlmostEqual(airquality.line_source_conc(1e-3, 3, 200, 0, "D"), 9.78, places=1)
        self.assertAlmostEqual(airquality.line_source_conc(1e-3, 3, 500, 0, "D"), 4.07, places=1)

    def test_leighton_golden(self):
        r = airquality.leighton_no_no2_o3(40, 60)
        self.assertAlmostEqual(r["K_ppb"], 16.59, places=1)
        self.assertAlmostEqual(r["no2_ppb"], 26.70, places=1)
        self.assertAlmostEqual(r["no_ppb"], 13.30, places=1)
        self.assertAlmostEqual(r["o3_ppb"], 33.30, places=1)

    def test_aqi_vn_golden(self):
        # spec 10.6: 60->117, 200->250, 12->24
        self.assertEqual(airquality.aqi_vn("PM2.5", 60)["aqi"], 117)
        self.assertEqual(airquality.aqi_vn("PM2.5", 200)["aqi"], 250)
        self.assertEqual(airquality.aqi_vn("PM2.5", 12)["aqi"], 24)
        self.assertEqual(airquality.aqi_vn("PM2.5", 40)["aqi"], 80)

    def test_nowcast_golden(self):
        r = airquality.nowcast_pm25([48, 52, 60, 75, 90, 85, 70, 66, 60, 58, 55, 50])
        self.assertAlmostEqual(r["nowcast_ugm3"], 55.234, places=2)
        rising = airquality.nowcast_pm25([120, 90, 60, 40, 30, 25, 22, 20, 20, 18, 18, 15])
        self.assertAlmostEqual(rising["nowcast_ugm3"], 94.17, places=1)
        self.assertLess(rising["flat_mean_ugm3"], 45.0)


class TestPumpLP(unittest.TestCase):
    def test_spec_golden(self):
        # spec 11.4 golden: cost 31700, peak 11600 < Vmax 12000
        r = optimize.pump_ahead_lp(
            [0, 0, 0, 2, 8, 9, 4, 0],
            [1, 1, 1, 3, 3, 3, 1, 1],
            dt_s=900, v0_m3=8000, vmax_m3=12000, vtarget_m3=8000, qmax_m3s=4,
        )
        self.assertEqual(r["status"], "optimal")
        self.assertAlmostEqual(r["objective"], 31700.0, places=0)
        self.assertAlmostEqual(r["peak_volume_m3"], 11600.0)
        self.assertAlmostEqual(r["volumes_m3"][0], 7200.0)
        self.assertAlmostEqual(r["volumes_m3"][-1], 8000.0)

    def test_naive_violates(self):
        n = optimize.naive_threshold_pump(
            [0, 0, 0, 2, 8, 9, 4, 0], 900, 8000, 0.8, 12000, 4
        )
        self.assertTrue(n["violates_vmax"])
        self.assertAlmostEqual(n["peak_volume_m3"], 17900.0, places=0)


class TestShieldInvariantSet(unittest.TestCase):
    def test_fixpoint(self):
        # s2 is unsafe; from s1 only 'safe' keeps inside {s0,s1}
        states = ["s0", "s1", "s2"]
        actions = ["safe", "risky"]
        transitions = {
            ("s0", "safe"): ["s0"],
            ("s0", "risky"): ["s1", "s2"],
            ("s1", "safe"): ["s0"],
            ("s1", "risky"): ["s2"],
            ("s2", "safe"): ["s0"],
            ("s2", "risky"): ["s2"],
        }
        r = shield.maximal_invariant_set(states, actions, transitions, {"s0", "s1"})
        self.assertTrue(r["converged"])
        self.assertEqual(set(r["invariant_states"]), {"s0", "s1"})
        self.assertEqual(r["safe_actions"]["s1"], "safe")

    def test_empty_when_uncontrollable(self):
        states = ["a", "b"]
        actions = ["x"]
        transitions = {("a", "x"): ["b"], ("b", "x"): ["a"]}
        # safe = {a}: from a -> b unsafe, b not in S -> a removed -> empty
        r = shield.maximal_invariant_set(states, actions, transitions, {"a"})
        self.assertEqual(r["n_invariant"], 0)


class TestSI(unittest.TestCase):
    def test_lie_simple(self):
        # dx/dt = -k x, output x: k identifiable (decay rate observable)
        r = si.structural_identifiability_check(
            output_exprs=["x"],
            state_names=["x"],
            rhs_exprs=["-k*x"],
            param_names=["k"],
            order=2,
        )
        self.assertIn("parameter_flags", r)
        self.assertTrue(r["parameter_flags"]["k"])

    def test_lie_unidentifiable_sum(self):
        # output y = a + b only sees sum -> neither separately identifiable
        r = si.structural_identifiability_check(
            output_exprs=["a+b"],
            state_names=["x"],
            rhs_exprs=["0"],
            param_names=["a", "b"],
            order=1,
        )
        # rank 1 < 2 params
        self.assertLess(r["rank"], r["n_parameters"])


class TestRGCN(unittest.TestCase):
    def test_forward_shape_and_determinism(self):
        import numpy as np

        X = np.array([[1.0, 0.0], [0.0, 1.0], [1.0, 1.0]])
        rel = {"r": [(0, 1), (1, 2)]}
        Ws = np.eye(2)
        Wr = {"r": np.full((2, 2), 0.5)}
        r1 = rgcn.rgcn_forward(X, rel, Ws, Wr, "relu")
        r2 = rgcn.rgcn_forward(X, rel, Ws, Wr, "relu")
        self.assertEqual(r1["output"], r2["output"])
        self.assertEqual(len(r1["output"]), 3)
        # node 1 receives message from node 0: W_self*[0,1] + 0.5*mean([1,0])@W
        # manual check node0 (no incoming): out = X0 @ I = [1,0] -> relu [1,0]
        self.assertEqual(r1["output"][0], [1.0, 0.0])


class TestSectorPack(unittest.TestCase):
    def test_cascade_requires(self):
        phi = {"A": 1.0, "B": 0.4, "C": 1.0}
        edges = [
            {"from": "A", "to": "B", "type": "requires"},
            {"from": "B", "to": "C", "type": "requires"},
        ]
        r = sectorpack.cascade_to_fixpoint(phi, edges)
        # B stays 0.4 (min(0.4,1.0)); C = min(1.0, 0.4) = 0.4
        self.assertAlmostEqual(r["phi"]["C"], 0.4)
        self.assertEqual(r["bands"]["C"], "critical")

    def test_service_level_bands(self):
        self.assertEqual(sectorpack.service_level(1.0)["band"], "nominal")
        self.assertEqual(sectorpack.service_level(0.85)["band"], "degraded_minor")
        self.assertEqual(sectorpack.service_level(0.6)["band"], "degraded_major")
        self.assertEqual(sectorpack.service_level(0.2)["band"], "critical")
        self.assertEqual(sectorpack.service_level(0.0)["band"], "failed")

    def test_degrade_ladder(self):
        r = sectorpack.degrade_ladder_step(0, 7.0, 6.0, 8.0)
        self.assertEqual(r["level"], 1)
        r2 = sectorpack.degrade_ladder_step(0, 5.0, 6.0, 7.0)
        self.assertEqual(r2["level"], 0)


class TestInvariantExtras(unittest.TestCase):
    def test_flood_balance_ok(self):
        import invariants

        flood = {
            "final_storage_volume_m3": 500.0,
            "cumulative_runoff_volume_m3": 1000.0,
            "cumulative_drainage_volume_m3": 200.0,
            "cumulative_pumped_volume_m3": 100.0,
            "cumulative_boundary_outflow_m3": 200.0,
        }
        r = invariants.check_flood_volume_balance(flood)
        self.assertTrue(r["ok"])

    def test_flood_balance_fail(self):
        import invariants

        flood = {
            "final_storage_volume_m3": 999.0,
            "cumulative_runoff_volume_m3": 1000.0,
            "cumulative_drainage_volume_m3": 0.0,
            "cumulative_pumped_volume_m3": 0.0,
            "cumulative_boundary_outflow_m3": 0.0,
        }
        r = invariants.check_flood_volume_balance(flood)
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
