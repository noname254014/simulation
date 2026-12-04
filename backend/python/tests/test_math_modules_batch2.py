"""Unit tests for the second batch of math/physics modules (§3.7-§15)."""

import math
import unittest

import airquality
import bandit
import cascade
import conformal
import demand
import games
import invariants
import metro
import microscopic
import mpc
import montecarlo
import powergrid
import signals
import waterquality


class TestIDM(unittest.TestCase):
    def test_free_road_accel(self):
        # v=0 free road -> a = a_max
        self.assertAlmostEqual(microscopic.idm_acceleration(0.0, 0.0, math.inf), 1.2, places=6)

    def test_spec_example(self):
        # v=10, dv=0, s=30 -> s*=14, a=+0.6172
        a = microscopic.idm_acceleration(10.0, 10.0, 30.0)
        self.assertAlmostEqual(a, 0.6172, places=3)

    def test_equilibrium(self):
        s_e = microscopic.idm_equilibrium_spacing(10.0)
        a = microscopic.idm_acceleration(10.0, 10.0, s_e)
        self.assertAlmostEqual(a, 0.0, places=6)

    def test_jam_density(self):
        self.assertAlmostEqual(microscopic.idm_jam_density(), 142.857, places=2)

    def test_step(self):
        # spec: v=10, a=0.6172 (gap=30 behind equal-speed leader), x=100
        v, x = microscopic.idm_step(10.0, 100.0, 10.0, 30.0, dt=0.5)
        self.assertAlmostEqual(v, 10.3086, places=3)
        self.assertAlmostEqual(x, 105.1543, places=3)


class TestMOBIL(unittest.TestCase):
    def test_spec_example_changes_lane(self):
        # From spec §3.7.2: incentive 2.1363 > 0.1, safety ok -> change
        r = microscopic.mobil_lane_change(
            v=10.0,
            lead_v=8.0, lead_gap=15.0,
            follower_v=10.0, follower_gap=20.0,
            t_lead_v=11.0, t_lead_gap=40.0,
            t_follower_v=10.0, t_follower_gap=20.0,
        )
        self.assertTrue(r["safety_ok"])
        self.assertGreater(r["incentive"], r["threshold"])
        self.assertTrue(r["change_lane"])


class TestDemand(unittest.TestCase):
    def test_furness_spec_example(self):
        O = [400.0, 600.0]
        D = [500.0, 500.0]
        C = [[5.0, 15.0], [15.0, 5.0]]
        r = demand.furness(O, D, C, kind="exp", beta=0.1, tol=1e-6)
        T = r["trips"]
        self.assertAlmostEqual(T[0][0], 309.7323, places=3)
        self.assertAlmostEqual(T[0][1], 90.2677, places=3)
        self.assertAlmostEqual(T[1][0], 190.2677, places=3)
        self.assertAlmostEqual(T[1][1], 409.7323, places=3)
        self.assertTrue(r["converged"])
        self.assertAlmostEqual(r["mean_cost_minutes"], 7.8054, places=3)

    def test_imbalance_rejected(self):
        with self.assertRaises(ValueError):
            demand.furness([100.0], [200.0], [[1.0]])

    def test_scenario_factors_clip(self):
        out = demand.apply_scenario_factors([[10.0]], zone_factors=[2.0], global_factor=2.0)
        self.assertEqual(out[0][0], 3.0)  # clipped at 3

    def test_time_profile_normalized(self):
        p = demand.default_time_profile()
        self.assertEqual(len(p), 24)
        self.assertAlmostEqual(sum(p), 1.0, places=9)
        self.assertGreater(max(p), min(p))

    def test_profile_at_interpolates(self):
        p = demand.default_time_profile()
        self.assertAlmostEqual(demand.profile_at(p, 7.0), p[7], places=9)
        mid = demand.profile_at(p, 7.5)
        self.assertAlmostEqual(mid, (p[7] + p[8]) / 2, places=9)
        with self.assertRaises(ValueError):
            demand.profile_at(p, 24.0)

    def test_demand_over_time_conserves_daily_total(self):
        r = demand.demand_over_time([[100.0, 50.0], [50.0, 100.0]], pce_bar=1.0)
        self.assertAlmostEqual(sum(r["total_veh_per_hour"]), 300.0, places=6)
        self.assertEqual(len(r["hours"]), 24)
        self.assertTrue(r["internal_trips_excluded_from_vkt"])

    def test_calibrate_beta_recovers_spec_value(self):
        r = demand.calibrate_beta(
            [400.0, 600.0], [500.0, 500.0],
            [[5.0, 15.0], [15.0, 5.0]], target_mean_cost=7.8054,
        )
        self.assertEqual(r["status"], "ok")
        self.assertAlmostEqual(r["beta"], 0.1, places=2)
        self.assertAlmostEqual(r["mean_cost_minutes"], 7.8054, places=3)


class TestMetro(unittest.TestCase):
    def test_dwell_spec(self):
        tau = metro.dwell_time(60.0, 80.0, n_doors=4)
        self.assertAlmostEqual(tau, 28.333, places=2)

    def test_batch_queue_stable(self):
        r = metro.batch_queue(4.0, 180.0, 1200.0, n_trains=6)
        self.assertTrue(r["stable"])
        self.assertTrue(all(q == 0.0 for q in r["queues"]))

    def test_batch_queue_unstable(self):
        r = metro.batch_queue(7.0, 180.0, 1200.0, n_trains=6)
        self.assertFalse(r["stable"])
        self.assertAlmostEqual(r["queues"][-1], 360.0, places=6)

    def test_capacity(self):
        self.assertAlmostEqual(metro.line_capacity_pax_per_hour(1200.0, 180.0), 24000.0)

    def test_erlang_c_spec(self):
        r = metro.erlang_c(1.6, 0.5, 4)
        self.assertAlmostEqual(r["p_wait"], 0.5964, places=3)
        self.assertAlmostEqual(r["w_q_seconds"], 1.491, places=2)
        self.assertAlmostEqual(r["l_q"], 2.386, places=2)

    def test_logit_shares(self):
        r = metro.logit_mode_shares({"metro": 30.0, "mc": 28.0, "car": 40.0}, theta=0.1)
        s = r["shares"]
        self.assertAlmostEqual(s["metro"], 0.3862, places=3)
        self.assertAlmostEqual(sum(s.values()), 1.0, places=9)

    def test_metro_to_road(self):
        base = {"metro": 0.3862, "motorcycle": 0.4717, "car": 0.1421}
        dis = {"metro": 0.0491, "motorcycle": 0.7308, "car": 0.2201}
        occ = {"motorcycle": 1.3, "car": 1.5}
        r = metro.metro_to_road_shift(5000.0, base, dis, occ)
        self.assertAlmostEqual(r["pax_left_metro_per_hour"], 1685.5, places=1)
        self.assertAlmostEqual(r["total_added_vehicles"], 1256.5, places=1)

    def test_cascade(self):
        caps = [14400.0, 14400.0, 9600.0]
        loads = [9000.0, 6000.0, 4000.0]
        r = metro.line_cascade(caps, loads, disrupted=0, phi=0.6)
        self.assertAlmostEqual(r["new_loads"][1], 9240.0, places=3)
        self.assertAlmostEqual(r["new_loads"][2], 6160.0, places=3)
        self.assertAlmostEqual(r["to_road_pax_per_hour"], 3600.0, places=3)

    def test_simulate_metro_line_inv11(self):
        r = metro.simulate_metro_line(
            3, [120.0, 120.0], 300.0, 1200.0,
            [2.0, 2.0, 0.5], [300.0, 300.0, 0.0], n_trains=4,
        )
        self.assertTrue(r["inv11"]["ok"])
        self.assertAlmostEqual(
            r["platform_waiting_pax"] + r["onboard_pax"] + r["exited_pax"],
            r["entered_pax"], places=6,
        )
        self.assertEqual(r["per_station"][0]["visits"], 4)
        self.assertGreater(r["per_station"][0]["queue_max_pax"], 0.0)

    def test_simulate_metro_line_suspension_grows_queue(self):
        base = metro.simulate_metro_line(
            3, [120.0, 120.0], 300.0, 1200.0,
            [2.0, 2.0, 0.5], [300.0, 300.0, 0.0], n_trains=4,
        )
        susp = metro.simulate_metro_line(
            3, [120.0, 120.0], 300.0, 1200.0,
            [2.0, 2.0, 0.5], [300.0, 300.0, 0.0], n_trains=4,
            suspension=(0.0, 1e9, 1, 1),
        )
        self.assertTrue(susp["inv11"]["ok"])
        self.assertGreater(
            susp["per_station"][1]["queue_final_pax"],
            base["per_station"][1]["queue_final_pax"],
        )

    def test_simulate_metro_line_validation(self):
        with self.assertRaises(ValueError):
            metro.simulate_metro_line(3, [120.0], 300.0, 1200.0, [1.0] * 3)
        with self.assertRaises(ValueError):
            metro.simulate_metro_line(3, [120.0, 120.0], 0.0, 1200.0, [1.0] * 3)

    def test_kpi14_delayed_and_overload(self):
        r = metro.station_kpi14(5000.0, 1.0, area_m2=1000.0)
        # delayed = 5000 - 1.0*7200 -> 0; density 5 > 3 -> overload
        self.assertEqual(r["delayed_pax_est"], 0.0)
        self.assertTrue(r["overload"])
        r2 = metro.station_kpi14(20000.0, 2.0, w_threshold_s=3600.0)
        self.assertAlmostEqual(r2["delayed_pax_est"], 12800.0, places=6)

    def test_dispatch_milp_spec_example(self):
        r = metro.dispatch_frequencies(
            [3600.0, 4500.0], [9000.0, 6000.0], 1200.0,
            f_min=1, f_max=20, fleet_total=20,
        )
        self.assertEqual(r["status"], "optimal")
        self.assertEqual(r["frequencies_per_hour"], [10, 10])
        self.assertAlmostEqual(r["expected_wait_objective_pax_s_h"], 2970000.0, places=3)

    def test_dispatch_milp_infeasible(self):
        r = metro.dispatch_frequencies(
            [3600.0], [50000.0], 1200.0,
            f_min=1, f_max=10, fleet_total=10,
        )
        self.assertEqual(r["status"], "infeasible")


class TestWaterQuality(unittest.TestCase):
    def test_deficit_positive(self):
        d = waterquality.streeter_phelps(1.0, L0=20.0, K1=0.5, K2=1.0)
        self.assertGreater(d, 0)

    def test_critical_time(self):
        tc = waterquality.critical_time(20.0, 0.5, 1.0)
        self.assertIsNotNone(tc)
        # deficit at tc should exceed deficit at t=0 and t=large
        d_tc = waterquality.streeter_phelps(tc, 20.0, 0.5, 1.0)
        self.assertGreater(d_tc, waterquality.streeter_phelps(0.1, 20.0, 0.5, 1.0))

    def test_profile(self):
        prof = waterquality.do_profile([0.0, 1.0, 5.0], 20.0, 0.5, 1.0)
        self.assertEqual(len(prof), 3)
        self.assertAlmostEqual(prof[0]["deficit_mg_L"], 0.0, places=6)


class TestCascade(unittest.TestCase):
    def test_small_cascade(self):
        # two-node network, high alpha should cascade
        edges = [(0, 1, 1.0), (1, 2, 1.0), (2, 3, 1.0)]
        r = cascade.motter_lai_cascade(4, edges, alpha=0.9)
        self.assertIn("total_failed", r)
        self.assertGreaterEqual(r["cascade_size"], 0.0)

    def test_k_core(self):
        # triangle + tail
        edges = [(0, 1, 1.0), (1, 2, 1.0), (2, 0, 1.0), (2, 3, 1.0)]
        core = cascade.k_core(4, edges, 2)
        self.assertEqual(sorted(core), [0, 1, 2])

    def test_percolation(self):
        self.assertAlmostEqual(cascade.percolation_threshold_er(4.0), 0.25)
        self.assertIsNone(cascade.percolation_threshold_er(1.0))

    def test_resilience_rc_index(self):
        # 3-bus ring, symmetric injections -> symmetric flows
        branches = [(0, 1, 1.0), (1, 2, 1.0), (2, 0, 1.0)]
        from powergrid import dc_power_flow
        pf = dc_power_flow(3, branches, {0: 1.0, 1: -0.5, 2: -0.5})
        flows = pf["branch_flows"]
        # tight ratings -> every outage overloads a neighbor -> R_c > 1
        tight = [abs(f) * 0.55 + 1e-6 for f in flows]
        r_tight = cascade.resilience_rc_index(3, branches, flows, tight)
        self.assertGreater(r_tight["R_c"], 0.0)
        self.assertTrue(all(r_tight["M"][i][i] == 0.0
                            for i in range(3)))
        # loose ratings -> no post-outage overload -> R_c = 0
        loose = [abs(f) * 3.0 + 1e-3 for f in flows]
        r_loose = cascade.resilience_rc_index(3, branches, flows, loose)
        self.assertEqual(r_loose["R_c"], 0.0)
        # zero-flow branch outage cannot propagate (LODF*0 = 0)
        zf = [0.0, flows[1], flows[2]]
        r_z = cascade.resilience_rc_index(3, branches, zf, tight)
        self.assertEqual(r_z["children_per_branch"][0], 0)
        self.assertEqual(r_z["M"][0][0] + sum(r_z["M"][l][0]
                                             for l in range(3)), 0)

    def test_sir(self):
        r = cascade.sir_final_size(avg_degree=4.0, beta=0.5, gamma=0.1)
        self.assertGreater(r["R0"], 1)
        self.assertGreater(r["final_fraction"], 0)
        self.assertLessEqual(r["final_fraction"], 1.0)

    def test_viability(self):
        # x' = -u (can push toward safe set); safe_set = [0,1]
        r = cascade.viability_1d_interval(
            0.0, 1.0, lambda x, u: -u * 0.01,
            safe_set=lambda x: 0.0 <= x <= 1.0,
            dt=1.0, steps=10, n_grid=50,
        )
        self.assertTrue(r["viable"])
        self.assertIsNotNone(r["interval"])


class TestPowerGrid(unittest.TestCase):
    def test_ptdf_shape(self):
        branches = [(0, 1, 0.1), (1, 2, 0.1), (0, 2, 0.2)]
        r = powergrid.ptdf(3, branches, ref=0)
        self.assertEqual(len(r["matrix"]), 3)
        self.assertEqual(len(r["matrix"][0]), 2)  # non-ref buses

    def test_dc_flow(self):
        branches = [(0, 1, 0.1), (1, 2, 0.1)]
        r = powergrid.dc_power_flow(3, branches, {0: 100.0, 2: -100.0}, ref=0)
        self.assertEqual(len(r["branch_flows"]), 2)
        self.assertTrue(all(math.isfinite(f) for f in r["branch_flows"]))


class TestAirQuality(unittest.TestCase):
    def test_plume_downwind_only(self):
        c = airquality.gaussian_plume(Q=1.0, u=3.0, x=1000.0, y=0.0, z=0.0, H=10.0, stability="D")
        self.assertGreater(c, 0)
        c_up = airquality.gaussian_plume(Q=1.0, u=3.0, x=-100.0, y=0.0, z=0.0, H=10.0, stability="D")
        self.assertEqual(c_up, 0.0)

    def test_aqi(self):
        r = airquality.aqi_pm25(12.0)
        self.assertEqual(r["aqi"], 50)
        r2 = airquality.aqi_pm25(35.0)
        self.assertEqual(r2["category"], "Moderate")


class TestGames(unittest.TestCase):
    def test_poa_bound(self):
        self.assertAlmostEqual(games.poa_bound(1), 1.3333, places=3)
        self.assertAlmostEqual(games.poa_bound(4), 2.1505, places=3)

    def test_pigou(self):
        r = games.pigou_example()
        self.assertAlmostEqual(r["poa"], 4.0 / 3.0, places=6)

    def test_braess(self):
        r = games.braess_example(4000.0)
        self.assertAlmostEqual(r["pre_shortcut_ue_minutes"], 65.0)
        self.assertAlmostEqual(r["post_shortcut_ue_minutes"], 80.0)
        self.assertAlmostEqual(r["poa_after"], 80.0 / 64.6875, places=3)


class TestMPC(unittest.TestCase):
    def test_pump_on_when_flooded(self):
        depths = [0.5]
        inflows = [1.0]
        areas = [100.0]
        r = mpc.mpc_control(depths, inflows, areas, pump_capacity=2.0, dt=60.0, horizon=3)
        self.assertEqual(r["actions"][0], 2.0)  # pump full

    def test_no_pump_when_dry(self):
        depths = [0.0]
        inflows = [0.0]
        areas = [1000.0]
        r = mpc.mpc_control(depths, inflows, areas, pump_capacity=2.0, dt=60.0, horizon=3, max_depth=5.0)
        self.assertEqual(r["actions"][0], 0.0)

    def test_receding_horizon_applies_first_action(self):
        depths = [0.5, 0.5, 0.5]
        sched = [[1.0] * 3] * 10
        r = mpc.mpc_receding_horizon(
            depths, sched, [10.0] * 3, pump_capacity=2.0, dt=1.0,
            horizon=3, n_controlled=1,
        )
        self.assertEqual(len(r["actions_per_step"]), 10)
        self.assertEqual(len(r["depth_trajectory"]), 11)
        # controlled cell drains to 0, uncontrolled cells grow by 0.1/step
        self.assertAlmostEqual(r["final_depths"][0], 0.0, places=6)
        self.assertAlmostEqual(r["final_depths"][1], 1.5, places=6)


class TestNelderMead(unittest.TestCase):
    def test_converges_to_minimum(self):
        import optimize
        r = optimize.nelder_mead(
            lambda x: (x[0] - 1.3) ** 2 + (x[1] + 0.7) ** 2,
            [0.0, 0.0], max_iter=200,
        )
        self.assertAlmostEqual(r["x_best"][0], 1.3, places=2)
        self.assertAlmostEqual(r["x_best"][1], -0.7, places=2)
        self.assertLess(r["f_best"], 1e-6)


class TestMonteCarlo(unittest.TestCase):
    def test_gci(self):
        r = montecarlo.grid_convergence_index(1.0, 0.9, 0.85, r=2.0)
        self.assertIn("gci_fine", r)

    def test_summary(self):
        r = montecarlo.monte_carlo_summary([1.0, 2.0, 3.0, 4.0])
        self.assertAlmostEqual(r["mean"], 2.5)
        self.assertAlmostEqual(r["p50"], 2.5)


class TestInvariants(unittest.TestCase):
    def test_finite(self):
        r = invariants.check_finite_nonneg({"a": [1.0, 2.0], "b": math.nan})
        self.assertFalse(r["ok"])

    def test_metro_conservation(self):
        r = invariants.check_metro_conservation(
            {"platform_waiting": 10, "onboard": 50, "exited": 40, "entered": 100}
        )
        # 10+50+40=100 = entered -> ok
        self.assertTrue(r["ok"])

    def test_event_order(self):
        events = [(1.0, 0, 0), (1.0, 1, 0), (2.0, 0, 1)]
        self.assertTrue(invariants.check_event_order(events)["ok"])
        bad = [(2.0, 0, 0), (1.0, 0, 1)]
        self.assertFalse(invariants.check_event_order(bad)["ok"])


class TestBandit(unittest.TestCase):
    def test_linucb_learns(self):
        b = bandit.LinUCB(n_arms=2, dim=2, alpha=1.0)
        # arm1 reward = x0, arm0 reward = 0
        def ctx(t):
            return [1.0, 0.5]
        def rew(arm, x):
            return x[0] if arm == 1 else 0.0
        r = bandit.run_bandit_episode(b, ctx, rew, n_steps=50, seed=1)
        self.assertGreater(r["arm_counts"][1], r["arm_counts"][0])


class TestConformal(unittest.TestCase):
    def test_coverage(self):
        scores = [0.1, 0.2, 0.15, 0.3, 0.25]
        fit = conformal.fit_conformal(scores, alpha=0.2)
        lo, hi = conformal.predict_interval(1.0, fit["q_hat"])
        ev = conformal.evaluate_coverage([(lo, hi)], [1.05])
        self.assertTrue(ev["coverage"] == 1.0)


class TestGreenWave(unittest.TestCase):
    def test_offsets(self):
        r = signals.green_wave_offsets([400.0, 600.0], speed_mps=13.9, cycle_s=60.0)
        self.assertEqual(len(r["offsets_s"]), 2)
        self.assertAlmostEqual(r["link_travel_times_s"][0], 400.0 / 13.9, places=6)


if __name__ == "__main__":
    unittest.main()
