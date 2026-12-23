"""``multirate.py`` (MOD-MULTIRATE demo integrators): orders of accuracy, determinism, validation and the additive
flux-matched example ``queue_to_ctm_conserving`` (the legacy ``queue_to_ctm_example`` is documented to mismatch fluxes)."""

from __future__ import annotations

import math

import pytest

import multirate as mr
import tier3


def _decay(fast_rate=1.0, forcing=2.0):
    """Fast y' = -k (y - s) with the slow variable s constant: exact y(t) = s + (y0 - s) exp(-k t)."""
    def fast(yf, ys, _t):
        return [-fast_rate * (yf[0] - ys[0])]

    def slow(_yf, _ys, _t):
        return [0.0]

    return fast, slow, forcing


def _error(scheme, substeps, t_span=2.0):
    fast, slow, s = _decay()
    out = scheme(fast, slow, [0.0], [s], t_span, 1.0, substeps)
    exact = s + (0.0 - s) * math.exp(-t_span)
    return abs(out["series"][-1]["fast"][0] - exact)


def test_euler_is_first_order_and_rk2_second_order_in_the_fast_step():
    ord_e = tier3.observed_order([_error(mr.multirate_euler, n) for n in (4, 8, 16, 32)])
    ord_r = tier3.observed_order([_error(mr.multirate_rk2, n) for n in (4, 8, 16, 32)])
    assert ord_e[-1] == pytest.approx(1.0, abs=0.1)
    assert ord_r[-1] == pytest.approx(2.0, abs=0.1)
    assert _error(mr.multirate_rk2, 8) < _error(mr.multirate_euler, 8)


def test_slow_variable_is_updated_once_per_outer_step_with_the_end_of_step_fast_state():
    calls = []

    def fast(yf, ys, t):
        return [1.0]                                    # y_fast(t) = t

    def slow(yf, ys, t):
        calls.append((t, list(yf)))
        return [yf[0]]

    out = mr.multirate_euler(fast, slow, [0.0], [0.0], 3.0, 1.0, 4)
    assert len(calls) == 3                               # once per slow step, not once per substep
    assert [c[1][0] for c in calls] == pytest.approx([1.0, 2.0, 3.0])
    assert [p["slow"][0] for p in out["series"]] == pytest.approx([1.0, 3.0, 6.0])    # s_{n+1} = s_n + h * y_fast(t_{n+1})


def test_series_layout_and_time_stamps():
    fast, slow, s = _decay()
    out = mr.multirate_rk2(fast, slow, [0.0], [s], 5.0, 0.5, 5)
    assert out["h_slow"] == 0.5 and out["h_fast"] == pytest.approx(0.1) and out["substeps"] == 5
    assert len(out["series"]) == 10
    assert out["series"][-1]["t"] == pytest.approx(5.0)
    assert all(b["t"] > a["t"] for a, b in zip(out["series"], out["series"][1:]))


def test_integrators_are_deterministic():
    fast, slow, s = _decay()
    a = mr.multirate_rk2(fast, slow, [0.0], [s], 4.0, 1.0, 6)
    b = mr.multirate_rk2(fast, slow, [0.0], [s], 4.0, 1.0, 6)
    assert a == b


@pytest.mark.parametrize("scheme", [mr.multirate_euler, mr.multirate_rk2])
@pytest.mark.parametrize("h_slow,substeps", [(0.0, 4), (-1.0, 4), (1.0, 0)])
def test_integrator_parameter_validation(scheme, h_slow, substeps):
    fast, slow, s = _decay()
    with pytest.raises(ValueError):
        scheme(fast, slow, [0.0], [s], 2.0, h_slow, substeps)


def test_legacy_integrators_silently_round_the_horizon_b57():
    """t_span = 10.4 with h_slow = 1 is integrated to t = 10 without any warning (documented)."""
    fast, slow, s = _decay()
    out = mr.multirate_euler(fast, slow, [0.0], [s], 10.4, 1.0, 2)
    assert out["series"][-1]["t"] == pytest.approx(10.0)


def test_slow_step_count_refuses_a_non_integer_number_of_steps():
    assert mr.slow_step_count(10.0, 1.0) == 10
    assert mr.slow_step_count(0.3, 0.1) == 3                      # floating-point ratio 2.9999999999999996 is accepted
    for t, h in ((10.4, 1.0), (0.5, 1.0), (0.0, 1.0), (1.0, 0.0), (-1.0, 1.0), (float("inf"), 1.0), (True, 1.0)):
        with pytest.raises(ValueError):
            mr.slow_step_count(t, h)


# --- legacy queue example: flux mismatch (documented) -------------------------------------------------------------------------
def test_legacy_queue_example_feeds_the_fast_layer_substeps_times_the_slow_outflow_b56():
    demand, substeps = 2.0, 10
    out = mr.queue_to_ctm_example(demand, 5.0, queue0=50.0, t_span=10.0, h_slow=1.0, substeps=substeps)
    q_end = out["final"]["slow"][0]
    assert q_end == pytest.approx(50.0 - 10 * demand)             # the slow layer released demand per step
    # ... but the fast cell relaxes towards min(q, demand*substeps)/h_slow = 20 = 10 x the released rate
    assert out["final"]["fast"][0] > 5 * demand
    assert out["scheme"] == "multirate_rk2" and out["capacity_per_step"] == 5.0


# --- additive flux-matched example ---------------------------------------------------------------------------------------------
def test_conserving_example_matches_flux_and_conserves_mass_to_round_off():
    r = mr.queue_to_ctm_conserving(2.0, 5.0, queue0=50.0, t_span=30.0, h_slow=1.0, substeps=10)
    assert r["mass_error"] < 1e-12 * 50.0
    first = r["series"][0]
    assert first["queue"] == pytest.approx(48.0)
    assert first["cell0"] < 2.0                                 # never more than the 2.0 that left the queue in that step
    assert first["cell0"] + first["cell1"] + first["exited"] == pytest.approx(2.0, abs=1e-12)
    assert r["final"]["queue"] == 0.0 and r["final"]["exited"] == pytest.approx(50.0 - r["final"]["cell0"] - r["final"]["cell1"])
    assert r["total0"] == 50.0


def test_conserving_example_includes_initial_cell_content_and_capacity_limit():
    r = mr.queue_to_ctm_conserving(1.0, 0.2, queue0=3.0, cell0=4.0, t_span=20.0, h_slow=1.0, substeps=20)
    assert r["total0"] == 7.0 and r["mass_error"] < 1e-12
    # capacity 0.2 per step caps the exit: after 5 steps at most 1.0 can have left
    assert r["series"][4]["exited"] <= 1.0 + 1e-9
    exits = [p["exited"] for p in r["series"]]
    assert all(b >= a - 1e-15 for a, b in zip(exits, exits[1:]))


def test_conserving_example_converges_as_the_fast_step_is_refined():
    coarse = mr.queue_to_ctm_conserving(2.0, 5.0, queue0=50.0, t_span=10.0, h_slow=1.0, substeps=4)["final"]["exited"]
    fine = mr.queue_to_ctm_conserving(2.0, 5.0, queue0=50.0, t_span=10.0, h_slow=1.0, substeps=64)["final"]["exited"]
    finer = mr.queue_to_ctm_conserving(2.0, 5.0, queue0=50.0, t_span=10.0, h_slow=1.0, substeps=128)["final"]["exited"]
    assert abs(coarse - finer) == pytest.approx(1.5e-3, abs=2e-4)           # 4 substeps: ~1.5e-3 of 12.19 exited
    assert abs(fine - finer) < 1e-5 and abs(coarse - finer) > 100 * abs(fine - finer)


@pytest.mark.parametrize(
    "kwargs",
    [dict(demand_per_step=-1.0), dict(capacity_per_step=0.0), dict(queue0=-1.0), dict(cell0=-1.0), dict(tau=0.0),
     dict(demand_per_step=float("nan")), dict(t_span=10.4), dict(h_slow=0.0), dict(substeps=0)],
)
def test_conserving_example_validation(kwargs):
    base = dict(demand_per_step=2.0, capacity_per_step=5.0, queue0=10.0, t_span=10.0, h_slow=1.0, substeps=4)
    base.update(kwargs)
    with pytest.raises(ValueError):
        mr.queue_to_ctm_conserving(**base)
