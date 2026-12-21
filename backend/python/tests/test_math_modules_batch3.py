"""Tests for batch-3 math modules: NSGA-II, MMS, SIR dynamics, Stackelberg,
extra invariant checks."""

import math
import unittest

import assignment
import cascade
import games
import invariants
import mms
import nsga2


class TestNSGA2(unittest.TestCase):
    def test_finds_pareto_front(self):
        # minimize f1=x, f2=1-x on [0,1]; Pareto front = whole segment
        def ev(x):
            return [x[0], 1.0 - x[0]]
        r = nsga2.nsga2(ev, [(0.0, 1.0)], pop_size=20, generations=10, seed=1)
        self.assertGreaterEqual(r["pareto_size"], 3)
        for ind in r["pareto_front"]:
            self.assertTrue(all(0 <= v <= 1 for v in ind["x"]))
            self.assertEqual(len(ind["f"]), 2)

    def test_deterministic(self):
        def ev(x):
            return [x[0] ** 2, (x[0] - 1) ** 2]
        r1 = nsga2.nsga2(ev, [(0.0, 1.0)], pop_size=12, generations=5, seed=42)
        r2 = nsga2.nsga2(ev, [(0.0, 1.0)], pop_size=12, generations=5, seed=42)
        self.assertEqual(r1["pareto_front"], r2["pareto_front"])

    def test_minimizes_convex_tradeoff(self):
        # f1 = x^2, f2 = (x-1)^2 -> Pareto points near x in [0,1]
        def ev(x):
            return [x[0] ** 2, (x[0] - 1.0) ** 2]
        r = nsga2.nsga2(ev, [(-0.5, 1.5)], pop_size=24, generations=30, seed=3)
        best_f1 = min(ind["f"][0] for ind in r["pareto_front"])
        self.assertLess(best_f1, 0.05)


class TestMMS(unittest.TestCase):
    def test_convergence_order(self):
        r = mms.mms_convergence(D=0.01, L=1.0, t_final=0.05, grid_sizes=(20, 40, 80))
        self.assertEqual(len(r["errors"]), 3)
        # errors should decrease with refinement
        errs = [e["l2_error"] for e in r["errors"]]
        self.assertGreater(errs[0], errs[1])
        self.assertGreater(errs[1], errs[2])
        # order should be positive (converging)
        self.assertTrue(all(o > 0 for o in r["observed_orders"]))

    def test_exact_solution_decay(self):
        # at t=0 exact = sin(pi x)
        for i in range(5):
            x = i / 4.0
            self.assertAlmostEqual(
                mms.exact_solution(x, 0.0, 0.01, 1.0), math.sin(math.pi * x), places=9
            )


class TestSIRSimulation(unittest.TestCase):
    def test_dynamics(self):
        r = cascade.simulate_sir(n=1000, beta=0.5, gamma=0.1, i0=10, dt=0.1, steps=200)
        s = r["series"]
        # conservation S+I+R ~ 1
        for p in s[::50]:
            self.assertAlmostEqual(p["S"] + p["I"] + p["R"], 1.0, places=6)
        # epidemic grows then subsides: peak I > initial
        peak_i = max(p["I"] for p in s)
        self.assertGreater(peak_i, 0.01)
        # final R > 0 for supercritical
        self.assertGreater(r["final"]["R"], 0.3)

    def test_subcritical_no_spread(self):
        r = cascade.simulate_sir(n=1000, beta=0.05, gamma=0.1, i0=5, dt=0.1, steps=100)
        self.assertLess(r["final"]["R"], 0.1)


class TestStackelberg(unittest.TestCase):
    def test_brute_force_leader(self):
        # leader picks toll t in {0,1,2}; follower cost = t + 1 (worse with toll);
        # leader objective = toll revenue proxy - system cost
        def follower(action):
            # follower minimizes own cost = action*2 + 1 (leader toll adds)
            return action * 2.0 + 1.0

        def leader_obj(action, fv):
            return fv - 3.0 * action  # leader gains from toll

        r = games.stackelberg_enumerate([0, 1, 2], follower, leader_obj)
        # costs: a0->1, a1->(3-3)=0, a2->(5-6)=-1 -> best action 2
        self.assertEqual(r["best_action"], 2)
        self.assertEqual(len(r["candidates"]), 3)


class TestExtraInvariants(unittest.TestCase):
    def test_speed_bounds(self):
        r = invariants.check_speed_bounds([10.0, 50.0], [13.9, 13.9])
        self.assertFalse(r["ok"])  # 50 > free speed
        r2 = invariants.check_speed_bounds([10.0, 13.0], [13.9, 13.9])
        self.assertTrue(r2["ok"])

    def test_density_bounds(self):
        r = invariants.check_density_bounds([100.0, 200.0], [150.0, 150.0])
        self.assertFalse(r["ok"])

    def test_cfl(self):
        self.assertTrue(invariants.check_cfl(0.5, 0.4)["ok"])
        self.assertFalse(invariants.check_cfl(1.2, 0.4)["ok"])

    def test_demand_conservation(self):
        r = invariants.check_demand_conservation(
            total_demand=1000.0, entered=900.0, exited=900.0,
            remaining=80.0, queue=20.0,
        )
        self.assertTrue(r["ok"])
        r2 = invariants.check_demand_conservation(
            total_demand=1000.0, entered=900.0, exited=800.0,
            remaining=80.0, queue=200.0,
        )
        self.assertFalse(r2["ok"])


class TestAssignmentIntegration(unittest.TestCase):
    def test_two_route_ue(self):
        # simple two-path network sanity via assign_static
        demands = [{"id": "od", "demand_vph": 1500.0}]
        paths = [
            {"od": "od", "path_index": 0, "links": ["a"]},
            {"od": "od", "path_index": 1, "links": ["b"]},
        ]
        links = {
            "a": {"free_flow_s": 60.0, "capacity_vph": 1000.0},
            "b": {"free_flow_s": 90.0, "capacity_vph": 1000.0},
        }
        ue = assignment.assign_static(demands, paths, links, method="ue", iterations=300)
        # congested short route should split flow to the longer route
        self.assertGreater(ue["link_flows_vph"].get("a", 0.0), 0.0)
        self.assertGreater(ue["link_flows_vph"].get("b", 0.0), 0.0)
        self.assertAlmostEqual(
            ue["link_flows_vph"].get("a", 0.0) + ue["link_flows_vph"].get("b", 0.0),
            1500.0, places=3,
        )
        self.assertTrue(ue["converged"] or ue["relative_gap"] < 0.05)


if __name__ == "__main__":
    unittest.main()
