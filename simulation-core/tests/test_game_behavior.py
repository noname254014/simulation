"""DOC-02 section 4.5.1-4.5.3 and 4.5.6: replicator dynamics, Stackelberg screening, information diffusion,
two-class equilibrium, chicken game and logit QRE (``game_behavior.py``)."""

from __future__ import annotations

import math

import pytest

import game_behavior as g
import traffic_equilibrium as te


# --- 4.5.1 replicator dynamics ----------------------------------------------------------------------------
def _two_route_costs():
    links, demands = te.two_route_bpr_network()

    def costs(f):
        return [te.link_time(links["r1"], f[0]), te.link_time(links["r2"], f[1])]

    return links, demands, costs


def test_replicator_converges_to_the_user_equilibrium():
    links, demands, costs = _two_route_costs()
    ue = te.solve_equilibrium(links, demands, rg_tol=1e-10, max_iterations=500)
    out = g.replicator_dynamics(costs, [2000.0, 2000.0], 1e-3, 1.0, 4000.0)
    assert out["flows"][0] == pytest.approx(ue["link_flows"]["r1"], rel=1e-6)
    assert out["flows"][1] == pytest.approx(ue["link_flows"]["r2"], rel=1e-6)
    assert out["relative_gap"] < 1e-10
    assert out["relative_gap"] >= 0.0


def test_replicator_conserves_demand_over_long_horizons():
    """With the fixed demand in the denominator the sum direction grows like exp(kappa*Cbar t); the current total fixes it."""
    _, _, costs = _two_route_costs()
    out = g.replicator_dynamics(costs, [2000.0, 2000.0], 1e-3, 1.0, 20000.0)
    assert out["conservation_error"] < 1e-8
    assert sum(out["flows"]) == pytest.approx(4000.0, abs=1e-8)


def test_replicator_gap_decreases_monotonically_along_the_trajectory():
    _, _, costs = _two_route_costs()
    gaps = [g.replicator_dynamics(costs, [2000.0, 2000.0], 1e-3, 1.0, t)["relative_gap"] for t in (50, 100, 200, 400, 800)]
    assert all(b < a for a, b in zip(gaps, gaps[1:]))


def test_replicator_keeps_an_empty_path_empty_and_a_full_path_full():
    _, _, costs = _two_route_costs()
    out = g.replicator_dynamics(costs, [4000.0, 0.0], 1e-3, 1.0, 2000.0)
    assert out["flows"] == [4000.0, 0.0]          # f_p = 0 is an invariant set: no path is created from nothing
    assert out["relative_gap"] > 0.0              # ... which is why such a state is not a UE here (r2 is cheaper)


def test_replicator_negative_flow_raises_instead_of_clipping():
    _, _, costs = _two_route_costs()
    with pytest.raises(RuntimeError, match="negative flow"):
        g.replicator_dynamics(costs, [2000.0, 2000.0], 1.0, 1000.0, 1000.0)


@pytest.mark.parametrize(
    "f0,kappa,dt,t_end",
    [([], 1e-3, 1, 10), ([-1.0, 5.0], 1e-3, 1, 10), ([0.0, 0.0], 1e-3, 1, 10), ([1, 1], 0.0, 1, 10),
     ([1, 1], 1e-3, 0.0, 10), ([1, 1], 1e-3, 1, -5), ([1, float("nan")], 1e-3, 1, 10)],
)
def test_replicator_input_validation(f0, kappa, dt, t_end):
    with pytest.raises(ValueError):
        g.replicator_dynamics(lambda f: [1.0] * len(f), f0, kappa, dt, t_end)


def test_replicator_rejects_malformed_cost_function():
    with pytest.raises(ValueError):
        g.replicator_dynamics(lambda f: [1.0], [1.0, 1.0], 1e-3, 1.0, 5.0)
    with pytest.raises(ValueError):
        g.replicator_dynamics(lambda f: [float("inf"), 1.0], [1.0, 1.0], 1e-3, 1.0, 5.0)


# --- 4.5.2 Stackelberg screening --------------------------------------------------------------------------
def _braess_total_time(shortcut_open: bool) -> float:
    links, demands = te.braess_network(4000.0, with_shortcut=shortcut_open)
    ue = te.solve_equilibrium(links, demands, rg_tol=1e-10, max_iterations=500)
    return ue["mean_travel_time"]


def test_braess_closure_improves_the_user_equilibrium_by_18_75_percent():
    assert _braess_total_time(True) == pytest.approx(80.0, rel=1e-6)
    assert _braess_total_time(False) == pytest.approx(65.0, rel=1e-6)


def test_stackelberg_screen_confirms_a_real_improvement_with_crn():
    """Candidates: close the shortcut or not; the simulator adds common-random-number noise to J."""

    def noise(seed: int) -> float:
        return ((seed * 7919) % 101 - 50) / 500.0           # deterministic, shared by every arm (CRN)

    def simulate(candidate, seed):
        return _braess_total_time(candidate != "close") + noise(seed)

    out = g.stackelberg_screen(
        ["keep", "close"], lambda u: True, lambda u: _braess_total_time(u != "close"), simulate, list(range(1, 9)), baseline="keep",
    )
    assert out["status"] == "improvement"
    assert out["winner"] == "close"
    assert out["relative_improvement"] == pytest.approx(15.0 / 80.0, abs=1e-3)   # noise mean enters the baseline denominator only
    assert out["screened"][0]["candidate"] == "close"
    assert all(row["ci_low"] > 0 for row in out["confirmed"] if row["candidate"] == "close")


def test_stackelberg_screen_reports_no_meaningful_improvement_when_noise_dominates():
    def simulate(candidate, seed):
        return 100.0 + (0.1 if candidate == "x" else 0.0) + (-1) ** seed * 5.0 * (1 + seed % 3)

    out = g.stackelberg_screen(["x"], lambda u: True, lambda u: 1.0, simulate, list(range(10)), baseline=None)
    assert out["status"] == "no meaningful improvement"
    assert out["winner"] is None


def test_stackelberg_screen_filters_invalid_candidates_before_ranking():
    seen: list = []

    def objective(u):
        seen.append(u)
        return float(u)

    out = g.stackelberg_screen([1, 2, 3, 4], lambda u: u % 2 == 0, objective, lambda u, s: 10.0 if u is None else 5.0, [1, 2, 3])
    assert sorted(seen) == [2, 4]                      # shield / INT_LIMITS: invalid candidates never reach the ranking
    assert [r["candidate"] for r in out["screened"]] == [2, 4]


def test_stackelberg_screen_with_no_admissible_candidate_is_explicit():
    out = g.stackelberg_screen([1, 2], lambda u: False, float, lambda u, s: 1.0, [1, 2])
    assert out["status"] == "no_admissible_candidate" and out["winner"] is None


def test_stackelberg_screen_top_k_limits_the_simulations():
    calls: list = []

    def simulate(u, s):
        calls.append(u)
        return 1.0 if u is None else 0.5 + 0.01 * s

    g.stackelberg_screen(list(range(10)), lambda u: True, float, simulate, [1, 2, 3], k_top=2)
    assert {c for c in calls if c is not None} == {0, 1}
    assert calls.count(None) == 3                     # the baseline is simulated once per seed (CRN), not once per candidate


def test_stackelberg_screen_limits_and_validation():
    with pytest.raises(ValueError, match="exceed the screening limit"):
        g.stackelberg_screen(list(range(40)), lambda u: True, float, lambda u, s: 1.0, [1, 2])
    with pytest.raises(ValueError):
        g.stackelberg_screen([1], lambda u: True, float, lambda u, s: 1.0, [1])
    with pytest.raises(ValueError):
        g.stackelberg_screen([1], lambda u: True, float, lambda u, s: 1.0, [1, 1])
    with pytest.raises(ValueError):
        g.stackelberg_screen([1], lambda u: True, float, lambda u, s: 1.0, [1, 2], k_top=0)
    with pytest.raises(ValueError):
        g.stackelberg_screen([1], lambda u: True, float, lambda u, s: math.nan, [1, 2])


# --- 4.5.3 information diffusion --------------------------------------------------------------------------
@pytest.mark.parametrize("t,expected", [(30, 0.0433), (60, 0.1687), (120, 0.8030)])
def test_si_fraction_worked_example(t, expected):
    assert g.si_fraction(t, 0.05, 0.01) == pytest.approx(expected, abs=5e-5)


def test_si_times_to_half_and_ninety_percent():
    assert g.si_time_to_fraction(0.5, 0.05, 0.01) == pytest.approx(91.9, abs=0.05)
    assert g.si_time_to_fraction(0.9, 0.05, 0.01) == pytest.approx(135.85, abs=0.01)
    assert g.si_fraction(g.si_time_to_fraction(0.9, 0.05, 0.01), 0.05, 0.01) == pytest.approx(0.9, rel=1e-12)


def test_si_fraction_is_monotone_bounded_and_overflow_free():
    values = [g.si_fraction(t, 0.05, 0.01) for t in range(0, 600, 10)]
    assert all(0.0 < v <= 1.0 for v in values)
    assert all(b >= a for a, b in zip(values, values[1:]))
    assert g.si_fraction(1e9, 1.0, 0.5) == 1.0            # naive e^{beta t} would overflow


def test_si_inverse_requires_a_reachable_fraction():
    with pytest.raises(ValueError):
        g.si_time_to_fraction(0.005, 0.05, 0.01)           # already exceeded at t = 0
    for bad in (0.0, 1.0):
        with pytest.raises(ValueError):
            g.si_time_to_fraction(bad, 0.05, 0.01)
    with pytest.raises(ValueError):
        g.si_fraction(-1.0, 0.05, 0.01)
    with pytest.raises(ValueError):
        g.si_fraction(1.0, 0.0, 0.02)


def test_alert_jump_only_raises_the_informed_fraction():
    assert g.alert_jump(0.1, 0.6) == 0.6
    assert g.alert_jump(0.8, 0.6) == 0.8
    with pytest.raises(ValueError):
        g.alert_jump(1.2, 0.5)


@pytest.mark.parametrize(
    "informed,x1,x2,t1,t2,tstt",
    [
        (0.0, 3200.0, 800.0, 167.286, 15.011, 547326),
        (0.25, 2400.0, 1600.0, 59.766, 15.182, 167731),
        (0.5, 1600.0, 2400.0, 19.83, 15.922, 69940),
        (0.75, 1426.9, 2573.1, 16.218, 16.218, 64871),
        (1.0, 1426.9, 2573.1, 16.218, 16.218, 64871),
    ],
)
def test_two_class_equilibrium_table(informed, x1, x2, t1, t2, tstt):
    links, demands = te.two_route_bpr_network(capacity=(1000.0, 3000.0))
    out = g.two_class_equilibrium(links, 4000.0, informed, {"r1": 0.8, "r2": 0.2})
    assert out["flows"]["r1"] == pytest.approx(x1, abs=0.1)
    assert out["flows"]["r2"] == pytest.approx(x2, abs=0.1)
    assert out["times_s"]["r1"] == pytest.approx(t1, abs=2e-3)
    assert out["times_s"]["r2"] == pytest.approx(t2, abs=2e-3)
    assert out["tstt"] == pytest.approx(tstt, abs=1.0)
    assert sum(out["flows"].values()) == pytest.approx(4000.0, abs=1e-9)


def test_two_class_fully_informed_matches_the_static_user_equilibrium():
    links, demands = te.two_route_bpr_network(capacity=(1000.0, 3000.0))
    ue = te.solve_equilibrium(links, demands, rg_tol=1e-10, max_iterations=500)
    out = g.two_class_equilibrium(links, 4000.0, 1.0, {"r1": 0.5, "r2": 0.5})
    assert out["flows"]["r1"] == pytest.approx(ue["link_flows"]["r1"], rel=1e-6)


def test_two_class_total_time_never_increases_with_information_on_this_example():
    links, _ = te.two_route_bpr_network(capacity=(1000.0, 3000.0))
    series = [g.two_class_equilibrium(links, 4000.0, i / 10, {"r1": 0.8, "r2": 0.2})["tstt"] for i in range(11)]
    assert all(b <= a + 1e-6 for a, b in zip(series, series[1:]))


def test_two_class_validation():
    links, _ = te.two_route_bpr_network()
    for bad in ({"r1": 0.5, "r2": 0.6}, {"r1": 1.0}, {"r1": -0.2, "r2": 1.2}):
        with pytest.raises(ValueError):
            g.two_class_equilibrium(links, 4000.0, 0.5, bad)
    with pytest.raises(ValueError):
        g.two_class_equilibrium(links, 4000.0, 1.5, {"r1": 0.5, "r2": 0.5})
    with pytest.raises(ValueError):
        g.two_class_equilibrium(links, 0.0, 0.5, {"r1": 0.5, "r2": 0.5})


# --- 4.5.6 chicken game -----------------------------------------------------------------------------------
def test_chicken_mixed_nash_example():
    ne = g.chicken_mixed_ne()
    assert ne["q_yield"] == pytest.approx(25 / 28, rel=1e-12)             # 0.892857
    assert ne["p_collision"] == pytest.approx(0.01148, abs=5e-6)
    assert ne["expected_value"] == pytest.approx(-0.17857, abs=5e-6) or ne["expected_value"] == pytest.approx(-5 / 28, abs=1e-12)
    assert abs(ne["indifference_residual"]) < 1e-14


@pytest.mark.parametrize(
    "lam,q,p_pct",
    [(0.5, 0.7222, 7.72), (2.0, 0.8240, 3.10), (10.0, 0.8754, 1.55), (100.0, 0.8910, 1.19)],
)
def test_chicken_qre_table(lam, q, p_pct):
    out = g.chicken_qre(lam)
    assert out["q_yield"] == pytest.approx(q, abs=5e-4)
    assert 100 * out["p_collision"] == pytest.approx(p_pct, abs=0.01)
    assert abs(out["residual"]) < 1e-11


def test_chicken_qre_limits():
    assert g.chicken_qre(0.0)["q_yield"] == pytest.approx(0.5, abs=1e-12)        # lambda = 0: uniform play
    ne = g.chicken_mixed_ne()["q_yield"]
    assert g.chicken_qre(1e6)["q_yield"] == pytest.approx(ne, abs=1e-5)           # lambda -> infinity recovers the NE
    qs = [g.chicken_qre(x)["q_yield"] for x in (0.5, 1, 2, 5, 10, 100, 1000)]
    assert all(b > a for a, b in zip(qs, qs[1:]))                                   # more rationality, fewer collisions


def test_chicken_rejects_non_chicken_payoffs():
    with pytest.raises(ValueError):
        g.chicken_mixed_ne(u_gg=2.0)            # Go-Go better than yielding to a Go: not a chicken game
    with pytest.raises(ValueError):
        g.chicken_qre(-1.0)
    with pytest.raises(ValueError):
        g.chicken_qre(1.0, u_gy=float("nan"))
