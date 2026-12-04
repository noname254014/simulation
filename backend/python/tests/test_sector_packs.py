"""Tests for sector pack lite modules: VUL, ECO, SUP, EMG, TEL, HLT."""

import math
import unittest

import economy
import emergency
import health
import stresspack
import supply
import telecom
import vulnerability


class TestVulnerability(unittest.TestCase):
    def test_fragility_zero_intensity(self):
        self.assertEqual(vulnerability.fragility_exceedance(0.0, 1.0, 0.5), 0.0)

    def test_activity_flag_monotone(self):
        tab = vulnerability.damage_state_table()
        flags = [vulnerability.activity_flag(d / 10, tab)
                 for d in range(11)]
        self.assertTrue(all(a >= b for a, b in zip(flags, flags[1:])))
        self.assertEqual(flags[0], 1.0)
        self.assertEqual(flags[-1], 0.0)

    def test_apply_hazard_monotone_inv18(self):
        r = vulnerability.apply_hazard(0.2, 5.0, 1.0, 0.5)
        self.assertGreaterEqual(r["damage_after"], r["damage_before"])
        self.assertTrue(r["monotone"])

    def test_repair_requires_logged(self):
        r = vulnerability.repair_step(0.6, 0.1, 2.0, logged=False)
        self.assertEqual(r["damage_after"], 0.6)
        r2 = vulnerability.repair_step(0.6, 0.1, 2.0, logged=True)
        self.assertAlmostEqual(r2["damage_after"], 0.4)

    def test_repair_queue(self):
        r = vulnerability.repair_queue(
            [{"id": "a", "damage": 0.5, "repair_hours": 10},
             {"id": "b", "damage": 1.0, "repair_hours": 4}], 2)
        self.assertAlmostEqual(r["total_crew_hours"], 9.0)
        self.assertAlmostEqual(r["shifts_8h"], 9.0 / 16.0)


class TestEconomy(unittest.TestCase):
    def test_io_diim_simple(self):
        # 2-sector: A = [[0.2, 0.1], [0.1, 0.2]], d = [10, 10]
        # (I-A) = [[0.8,-0.1],[-0.1,0.8]], det=0.63; x = inv*[10,10] = 14.2857
        r = economy.io_diim([[0.2, 0.1], [0.1, 0.2]], [10.0, 10.0])
        self.assertTrue(r["stable"])
        self.assertAlmostEqual(r["output"][0], 100.0 / 7.0, places=6)
        self.assertLess(r["spectral_radius"], 1.0)

    def test_io_diim_unstable(self):
        r = economy.io_diim([[1.5, 0.0], [0.0, 0.2]], [1.0, 1.0])
        self.assertFalse(r["stable"])
        self.assertGreaterEqual(r["spectral_radius"], 1.0)

    def test_unoperability(self):
        r = economy.unoperability(["a", "b"], {"a": 0.5, "b": 1.0})
        self.assertAlmostEqual(r["mean_q"], 0.25)
        self.assertAlmostEqual(r["sectors"][0]["service_level"], 0.5)

    def test_shock_propagation(self):
        a = [[0.2, 0.1], [0.1, 0.2]]
        r = economy.shock_propagation(a, [10, 10], [5, 5])
        self.assertTrue(r["stable"])
        self.assertAlmostEqual(r["total_loss"],
                               sum(r["baseline_output"]) - sum(r["shocked_output"]))


class TestSupply(unittest.TestCase):
    def test_inventory_conservation(self):
        r = supply.inventory_step(stock=10, inflow=2, outflow=5,
                                  demand=5, capacity=100, dt_hours=1)
        self.assertAlmostEqual(r["conservation_residual"], 0.0, places=9)
        self.assertAlmostEqual(r["stock_next"], 10 + 2 - 0.1 - 5)

    def test_fill_rate_series(self):
        r = supply.fill_rate_series(stock=0, inflow=10, demand=4,
                                    capacity=100, steps=5)
        self.assertAlmostEqual(r["mean_fill_rate"], 1.0)

    def test_rationing_proportional(self):
        r = supply.rationing_allocate(stock=5, demands=[10, 10])
        self.assertEqual(r["mode"], "proportional")
        self.assertAlmostEqual(sum(r["allocations"]), 5.0)

    def test_rationing_priority(self):
        r = supply.rationing_allocate(stock=10, demands=[8, 8],
                                      priorities=[1.0, 0.5])
        self.assertEqual(r["allocations"][0], 8.0)
        self.assertAlmostEqual(r["allocations"][1], 2.0)

    def test_rationing_full(self):
        r = supply.rationing_allocate(stock=20, demands=[5, 5])
        self.assertEqual(r["mode"], "full")


class TestEmergency(unittest.TestCase):
    def test_response_coverage(self):
        reqs = [{"id": "a", "travel_min": 5}, {"id": "b", "travel_min": 50}]
        r = emergency.response_coverage(reqs, responders=1,
                                        service_time_min=10,
                                        threshold_min=60)
        self.assertEqual(r["served_within"], 1)
        self.assertAlmostEqual(r["coverage"], 0.5)

    def test_evacuation_capacity(self):
        r = emergency.evacuation_capacity(
            [{"id": "e1", "width_m": 2.0}, {"id": "e2", "width_m": 1.0}],
            population=780)  # cap = 3*1.3 = 3.9 p/s -> 200 s = 3.33 min
        self.assertAlmostEqual(r["clearance_min"], 200.0 / 60.0, places=6)

    def test_shelter_allocation_overflow(self):
        r = emergency.shelter_allocation(
            [{"id": "d1", "count": 100, "priority": 1}],
            [{"id": "s1", "capacity": 40, "distance_km": 1},
             {"id": "s2", "capacity": 30, "distance_km": 2}])
        self.assertEqual(r["unassigned"], 30.0)


class TestTelecom(unittest.TestCase):
    def test_erlang_b_bounds(self):
        self.assertAlmostEqual(telecom.erlang_b(0.0, 4), 0.0, places=9)
        b = telecom.erlang_b(10.0, 4)
        self.assertTrue(0.0 < b < 1.0)

    def test_coverage_service(self):
        r = telecom.coverage_service(0.9, offered_erlangs=2.0, channels=4)
        self.assertLessEqual(r["service_level"], 0.9)
        self.assertGreater(r["service_level"], 0.0)

    def test_battery_backup_doc_example(self):
        # 3h autonomy at load_w -> phi 1 until ~144min (80% usable), 0 after
        cap_wh = 300.0  # e.g. 100W for 3h
        r = telecom.battery_backup(cap_wh, load_w=100.0,
                                   elapsed_min=179.0, damage_flag=1.0)
        # usable = 240Wh -> autonomy = 144 min; at 179 depleted
        self.assertTrue(r["depleted"])
        self.assertEqual(r["phi"], 0.0)

    def test_site_service_level(self):
        r = telecom.site_service_level(0.95, 1.0, 8, damage_flag=0.5)
        self.assertLessEqual(r["site_service_level"], 0.5)


class TestHealth(unittest.TestCase):
    def test_admission_full_capacity(self):
        r = health.admission_rate(arrivals_per_hour=10, beds=20,
                                  service_hours_per_case=2.0)
        self.assertAlmostEqual(r["service_fraction"], 1.0)

    def test_admission_overload(self):
        r = health.admission_rate(arrivals_per_hour=30, beds=5,
                                  service_hours_per_case=1.0)
        self.assertLess(r["service_fraction"], 1.0)
        self.assertGreater(r["queue_growth_per_hour"], 0.0)

    def test_epidemic_conservation(self):
        r = health.epidemic_step(0.9, 0.1, 0.0, beta=0.5, gamma=0.1,
                                 dt_days=1.0)
        self.assertAlmostEqual(r["s"] + r["i"] + r["r"], 1.0, places=9)

    def test_epidemic_peak(self):
        r = health.epidemic_trajectory(0.99, 0.01, 0.0, beta=0.4,
                                       gamma=0.1, days=60)
        self.assertGreater(r["peak_prevalence"], 0.01)
        self.assertGreater(r["basic_repro"], 1.0)


class TestStressPack(unittest.TestCase):
    def test_norm_ppf_known_values(self):
        self.assertAlmostEqual(stresspack._norm_ppf(0.5), 0.0, places=7)
        self.assertAlmostEqual(stresspack._norm_ppf(0.975), 1.959964,
                               places=5)
        self.assertAlmostEqual(stresspack._norm_ppf(0.001), -3.090232,
                               places=5)

    def test_extreme_quantile_100yr(self):
        # mean=100, sigma=20, T=100yr, 1 exceed/yr -> ~100+20*2.326=146.5
        q = stresspack.extreme_quantile(100.0, 20.0, 100.0)
        self.assertAlmostEqual(q, 146.5, delta=0.1)
        q50 = stresspack.extreme_quantile(100.0, 20.0, 50.0)
        self.assertGreater(q, q50)  # longer return period -> higher level

    def test_compound_event_bounds(self):
        r = stresspack.compound_event(2.0, 1.0, rho=0.5)
        self.assertGreater(r["severity"], 0.0)
        self.assertGreater(r["correlation_bonus"], 0.0)
        with self.assertRaises(ValueError):
            stresspack.compound_event(1.0, 1.0, rho=1.5)

    def test_reverse_stress_exceed(self):
        # f(x) = 2x on [0,10]; threshold 12 -> x*=6
        r = stresspack.reverse_stress(lambda x: 2.0 * x, 12.0, 0.0, 10.0)
        self.assertTrue(r["found"])
        self.assertAlmostEqual(r["x"], 6.0, places=4)

    def test_reverse_stress_unreachable(self):
        r = stresspack.reverse_stress(lambda x: x, 100.0, 0.0, 10.0)
        self.assertFalse(r["found"])

    def test_stress_scenario_tagged(self):
        s = stresspack.stress_scenario("compounding", {"rain": 1.0},
                                       seed=42)
        self.assertEqual(s["kind"], "stress")
        # deterministic jitter with seed
        s2 = stresspack.stress_scenario("compounding", {"rain": 1.0},
                                        seed=42)
        self.assertEqual(s["intensities"], s2["intensities"])


if __name__ == "__main__":
    unittest.main()


class TestSectorInvariants(unittest.TestCase):
    def test_inv16_inventory(self):
        import invariants
        ok_node = supply.inventory_step(10, 2, 5, 5, 100, 1.0)
        ok_node["id"] = "a"
        r = invariants.check_inv16_inventory([ok_node])
        self.assertTrue(r["ok"])
        bad = dict(ok_node); bad["conservation_residual"] = 0.5
        self.assertFalse(invariants.check_inv16_inventory([bad])["ok"])

    def test_inv18_damage_monotone(self):
        import invariants
        hist = [
            {"t": 0, "damage": {"a": 0.1}},
            {"t": 1, "damage": {"a": 0.4}},
            {"t": 2, "damage": {"a": 0.2}},  # decrease w/o repair -> violation
        ]
        self.assertFalse(invariants.check_inv18_damage_monotone(hist)["ok"])
        hist2 = hist[:2] + [{"t": 2, "damage": {"a": 0.2},
                             "repairs": [{"asset": "a", "logged": True}]}]
        self.assertTrue(invariants.check_inv18_damage_monotone(hist2)["ok"])

    def test_inv19_io_stability(self):
        import invariants
        self.assertTrue(invariants.check_inv19_io_stability(
            [[0.2, 0.1], [0.1, 0.2]])["ok"])
        self.assertFalse(invariants.check_inv19_io_stability(
            [[1.5, 0.0], [0.0, 0.2]])["ok"])


class TestACI(unittest.TestCase):
    def test_aci_update_direction(self):
        import conformal
        # miss -> alpha decreases (wider intervals next step);
        # hit -> alpha increases (ACI, Gibbs & Candes 2021)
        a_miss = conformal.aci_update(0.1, True, 0.1, 0.01)
        a_hit = conformal.aci_update(0.1, False, 0.1, 0.01)
        self.assertLess(a_miss, 0.1)
        self.assertGreater(a_hit, 0.1)
        self.assertTrue(0.0 < a_miss < 0.5)

    def test_aci_trajectory(self):
        import conformal
        yhat = [0.0] * 50
        truths = [0.0] * 50
        r = conformal.aci_trajectory(yhat, [1.0] * 50, truths,
                                     alpha0=0.1, gamma=0.05)
        self.assertEqual(len(r["alpha_path"]), 50)
        self.assertAlmostEqual(r["empirical_miscoverage"], 0.0)


class TestMonitoring(unittest.TestCase):
    def test_mahalanobis_inlier_outlier(self):
        import monitoring, random
        rng = random.Random(0)
        ref = [[rng.gauss(0, 1) for _ in range(3)] for _ in range(80)]
        inside = monitoring.mahalanobis_ood(ref, [0.1, -0.2, 0.3])
        self.assertFalse(inside["is_ood"])
        far = monitoring.mahalanobis_ood(ref, [30.0, -25.0, 20.0])
        self.assertTrue(far["is_ood"])
        self.assertGreater(far["mahalanobis_sq"], inside["mahalanobis_sq"])

    def test_nis_score(self):
        import monitoring
        nis = monitoring.nis_score([1.0, 0.0], [[1.0, 0.0], [0.0, 1.0]])
        self.assertAlmostEqual(nis, 1.0)

    def test_cusum_detects_shift(self):
        import monitoring
        series = [5.0] * 30 + [8.0] * 30
        r = monitoring.cusum(series, reference_mean=5.0, slack=0.0,
                             threshold=5.0)
        self.assertIsNotNone(r["alarm_index"])
        self.assertGreaterEqual(r["alarm_index"], 30)
        r_stable = monitoring.cusum([5.0] * 60, 5.0, threshold=5.0)
        self.assertIsNone(r_stable["alarm_index"])

    def test_early_warning(self):
        import monitoring, random
        rng = random.Random(1)
        stable = [rng.gauss(0, 1) for _ in range(100)]
        slowing = [0.0]
        x = 0.0
        for _ in range(99):
            x = 0.9 * x + rng.gauss(0, 0.3)
            slowing.append(x)
        r_stable = monitoring.early_warning(stable, window=20)
        r_slow = monitoring.early_warning(slowing, window=20)
        self.assertGreater(r_slow["autocorr_tail"],
                           r_stable["autocorr_tail"])


class TestDynamicASG(unittest.TestCase):
    def _net(self):
        demands = [{"id": "od1", "demand_vph": 1000.0}]
        paths = [
            {"od": "od1", "path_index": 0, "links": ["a", "b"]},
            {"od": "od1", "path_index": 1, "links": ["c"]},
        ]
        return demands, paths

    def test_epoch_converges_to_cheaper_path(self):
        import assignment
        demands, paths = self._net()
        state = {}
        # path 1 cheaper throughout
        costs = {"a": 100.0, "b": 100.0, "c": 50.0}
        for _ in range(10):
            out = assignment.dynamic_asg_epoch(demands, paths, costs, state)
            state = out["state"]
        shares = state["shares"]["od1"]
        self.assertGreater(shares[1], shares[0])
        self.assertLess(out["excess_cost_gap"], 1.0)

    def test_epoch_closed_path_inf(self):
        import assignment
        demands, paths = self._net()
        state = {}
        costs = {"a": 10.0, "b": 10.0, "c": float("inf")}
        out = assignment.dynamic_asg_epoch(demands, paths, costs, state)
        self.assertEqual(out["state"]["shares"]["od1"][1], 0.0)

    def test_turning_ratios(self):
        import assignment
        shares = {"od1": {0: 1.0, 1: 0.0}}
        path_links = {("od1", 0): ["a", "b"], ("od1", 1): ["c"]}
        beta = assignment.turning_ratios(
            shares, {"od1": 500.0},
            node_out_edges={"a": ["b"], "b": ["end"]},
            node_end_edges={"b": ["sink"]},
            path_links=path_links)
        self.assertAlmostEqual(beta["a"]["b"], 1.0)
        self.assertAlmostEqual(beta["b"]["sink"], 1.0)
