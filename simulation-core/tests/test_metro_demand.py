"""MOD-MTR / MOD-DEM verification against the worked examples of DOC-02 §3.8 and §6 (labels C)."""

from __future__ import annotations

import math

import pytest

import demand
import metro


# ---------------------------------------------------------------- §3.8.2 Furness / IPF
def test_furness_reproduces_the_doc_example_in_13_iterations() -> None:
    out = demand.furness([400, 600], [500, 500], [[5, 15], [15, 5]], "exp", 0.1)
    t = out["trips"]
    assert out["converged"] and out["iterations"] == 13
    assert (t[0][0], t[0][1], t[1][0], t[1][1]) == pytest.approx((309.7323, 90.2677, 190.2677, 409.7323), abs=5e-4)
    assert [sum(r) for r in t] == pytest.approx([400.0, 600.0], abs=1e-6)
    assert [t[0][j] + t[1][j] for j in range(2)] == pytest.approx([500.0, 500.0], abs=1e-6)
    assert out["mean_cost_minutes"] == pytest.approx(7.8054, abs=5e-5)


def test_furness_margins_for_a_non_square_problem_and_other_deterrence() -> None:
    o, d = [100.0, 250.0, 150.0], [200.0, 300.0]
    cost = [[10.0, 20.0], [15.0, 12.0], [30.0, 8.0]]
    for kind in ("exp", "power", "tanner"):
        out = demand.furness(o, d, cost, kind, beta=0.08, gamma=1.5, n=1.0)
        t = out["trips"]
        assert out["converged"]
        assert [sum(r) for r in t] == pytest.approx(o, rel=1e-8)
        assert [sum(t[i][j] for i in range(3)) for j in range(2)] == pytest.approx(d, rel=1e-8)
        assert all(x >= 0.0 for row in t for x in row)


def test_furness_balances_small_imbalance_and_rejects_large_one() -> None:
    out = demand.furness([400.0, 600.0], [510.0, 500.0], [[5, 15], [15, 5]], "exp", 0.1)  # +1 %
    assert out["destinations_rescaled"]
    assert out["total_trips"] == pytest.approx(1000.0, rel=1e-9)
    with pytest.raises(ValueError):
        demand.furness([400.0, 600.0], [600.0, 500.0], [[5, 15], [15, 5]], "exp", 0.1)  # +10 % -> E-DAT-004
    with pytest.raises(ValueError):
        demand.furness([1.0], [1.0, 1.0], [[1.0]], "exp", 0.1)


def test_furness_mean_cost_decreases_monotonically_with_beta() -> None:
    means = [demand.furness([400, 600], [500, 500], [[5, 15], [15, 5]], "exp", b)["mean_cost_minutes"]
             for b in (0.0, 0.05, 0.1, 0.2, 0.5)]
    assert all(a > b for a, b in zip(means, means[1:]))  # spec: monotone decreasing, so bisection is valid


# ---------------------------------------------------------------- §6.2 platform queue and line capacity
def test_batch_queue_doc_example() -> None:
    stable = metro.batch_queue(4.0, 180.0, 1200.0)
    assert stable["stable"] and stable["queues"] == [0.0] * 6
    unstable = metro.batch_queue(7.0, 180.0, 1200.0)
    assert not unstable["stable"] and unstable["queues"] == pytest.approx([60, 120, 180, 240, 300, 360])
    assert unstable["rho"] == pytest.approx(1260.0 / 1200.0)


def test_line_capacity_doc_example() -> None:
    assert metro.line_capacity_pax_per_hour(1200.0, 300.0) == pytest.approx(14_400.0)
    assert metro.line_capacity_pax_per_hour(1200.0, 180.0) == pytest.approx(24_000.0)
    with pytest.raises(ValueError):
        metro.line_capacity_pax_per_hour(1200.0, 0.0)


# ---------------------------------------------------------------- §6.3 Erlang-C
@pytest.mark.parametrize(
    "c,rho,p_wait,w_q,l_q",
    [(4, 0.80, 0.5964, 1.491, 2.386), (5, 0.64, 0.2886, 0.321, 0.513), (6, 0.5333, 0.1271, 0.091, 0.145)],
)
def test_erlang_c_doc_example(c: int, rho: float, p_wait: float, w_q: float, l_q: float) -> None:
    out = metro.erlang_c(1.6, 0.5, c)
    assert out["rho"] == pytest.approx(rho, abs=1e-4)
    assert out["p_wait"] == pytest.approx(p_wait, abs=5e-5)
    assert out["w_q_seconds"] == pytest.approx(w_q, abs=5e-4)
    assert out["l_q"] == pytest.approx(l_q, abs=5e-4)


def test_erlang_c_with_one_server_is_mm1_and_littles_law_holds() -> None:
    """TST-MMS-10: M/M/1 at rho = 0.8: L = 4, W = 5, lambda W = L."""
    lam, mu = 0.4, 0.5
    out = metro.erlang_c(lam, mu, 1)
    rho = lam / mu
    assert out["p_wait"] == pytest.approx(rho)  # M/M/1: P(wait) = rho
    w_q = rho / (mu - lam)
    assert out["w_q_seconds"] == pytest.approx(w_q)
    assert out["l_q"] == pytest.approx(lam * w_q)
    assert out["w_q_seconds"] + 1.0 / mu == pytest.approx(1.0 / (mu - lam))  # W = 1/(mu - lambda) = 5
    assert rho / (1.0 - rho) == pytest.approx(4.0)  # L


def test_erlang_c_rejects_unstable_or_invalid_input() -> None:
    with pytest.raises(ValueError):
        metro.erlang_c(2.0, 0.5, 4)  # rho = 1
    with pytest.raises(ValueError):
        metro.erlang_c(1.0, 0.0, 2)
    with pytest.raises(ValueError):
        metro.erlang_c(1.0, 1.0, 0)


# ---------------------------------------------------------------- §6.5 logit mode choice
def test_logit_doc_example_and_conservation_of_trips() -> None:
    base = metro.logit_mode_shares({"metro": 30.0, "motorcycle": 28.0, "car": 40.0}, 0.1)["shares"]
    dis = metro.logit_mode_shares({"metro": 55.0, "motorcycle": 28.0, "car": 40.0}, 0.1)["shares"]  # +25 min
    assert [base[m] for m in ("metro", "motorcycle", "car")] == pytest.approx([0.3862, 0.4717, 0.1421], abs=5e-5)
    assert [dis[m] for m in ("metro", "motorcycle", "car")] == pytest.approx([0.0491, 0.7308, 0.2201], abs=5e-5)
    assert sum(base.values()) == pytest.approx(1.0, abs=1e-12) and sum(dis.values()) == pytest.approx(1.0, abs=1e-12)
    shift = metro.metro_to_road_shift(5000.0, base, dis, {"motorcycle": 1.3, "car": 1.5})
    assert shift["pax_left_metro_per_hour"] == pytest.approx(1685.5, abs=0.05)
    added = shift["added_vehicles_per_hour"]
    assert added["motorcycle"] == pytest.approx(996.4, abs=0.05) and added["car"] == pytest.approx(260.1, abs=0.05)
    assert shift["total_added_vehicles"] == pytest.approx(1256.5, abs=0.05)
    # passengers moving to road modes equal passengers leaving metro (trip conservation, 1e-6)
    pax_to_road = 5000.0 * ((dis["motorcycle"] - base["motorcycle"]) + (dis["car"] - base["car"]))
    assert pax_to_road == pytest.approx(shift["pax_left_metro_per_hour"], abs=1e-6)


def test_logit_is_translation_invariant_and_numerically_stable() -> None:
    a = metro.logit_mode_shares({"x": 10.0, "y": 12.0}, 0.3)["shares"]
    b = metro.logit_mode_shares({"x": 110.0, "y": 112.0}, 0.3)["shares"]
    assert a["x"] == pytest.approx(b["x"], rel=1e-12)
    big = metro.logit_mode_shares({"x": 5000.0, "y": 5001.0}, 1.0)["shares"]  # exp(-5000) underflows naively
    assert all(math.isfinite(v) for v in big.values()) and sum(big.values()) == pytest.approx(1.0)


def test_generalized_cost_formula() -> None:
    assert metro.generalized_cost(20.0, t_wait=5.0, fare=3.0, vot=1.5, omega=2.0, penalty=1.0) == pytest.approx(
        20.0 + 2.0 * 5.0 + 3.0 / 1.5 + 1.0)


# ---------------------------------------------------------------- §6.6 cascade between lines
def test_line_cascade_doc_example() -> None:
    out = metro.line_cascade([14400, 14400, 9600], [9000, 6000, 4000], disrupted=0, phi=0.6)
    assert out["new_loads"] == pytest.approx([0.0, 9240.0, 6160.0])
    assert out["overflow_pax_per_hour"] == 0.0 and out["to_road_pax_per_hour"] == pytest.approx(3600.0)
    # passengers are conserved: stranded = redistributed + to road
    assert out["redistributed_pax_per_hour"] + out["to_road_pax_per_hour"] == pytest.approx(9000.0)


def test_line_cascade_overflow_goes_to_road_and_conserves_passengers() -> None:
    caps = [10000, 10000, 10000]
    out = metro.line_cascade(caps, [9000, 9500, 9000], disrupted=0, phi=1.0)
    assert out["overflow_pax_per_hour"] == pytest.approx(7500.0)  # residual (500, 1000) absorbs only 1500 of 9000
    assert all(load <= cap + 1e-9 for load, cap in zip(out["new_loads"], caps))  # no line above capacity
    assert sum(out["new_loads"]) + out["to_road_pax_per_hour"] == pytest.approx(9000 + 9500 + 9000)
    assert out["redistributed_pax_per_hour"] + out["to_road_pax_per_hour"] == pytest.approx(9000.0)


def test_line_cascade_with_no_residual_capacity_sends_everything_to_road() -> None:
    out = metro.line_cascade([100, 100], [100, 100], disrupted=0, phi=0.6)
    assert out["to_road_pax_per_hour"] == pytest.approx(100.0) and out["redistributed_pax_per_hour"] == 0.0
    assert sum(out["new_loads"]) + out["to_road_pax_per_hour"] == pytest.approx(200.0)


def test_line_cascade_validation() -> None:
    with pytest.raises(ValueError):
        metro.line_cascade([1, 2], [1, 2], disrupted=2)
    with pytest.raises(ValueError):
        metro.line_cascade([1, 2], [1, 2], disrupted=0, phi=1.1)


def test_dwell_time_doc_example_and_clamping() -> None:
    assert metro.dwell_time(60.0, 80.0, n_doors=4) == pytest.approx(15.0 + 80.0 / 6.0)  # 28.33 s
    assert metro.dwell_time(5000.0, 0.0) == 90.0  # tau_max
    assert metro.dwell_time(0.0, 0.0, tau0=5.0) == 15.0  # tau_min
    with pytest.raises(ValueError):
        metro.dwell_time(1.0, 1.0, n_doors=0)
