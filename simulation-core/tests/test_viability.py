"""DOC-02 section 15.10: viability kernel recursion and the safe horizon (TST-UNIT-09: N* = 12)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import viability as vb

PARAMS = dict(x_min=0.3, x_max=1.0, u_lo=0.0, u_hi=0.10, d=0.15)


# --------------------------------------------------------------------------- the worked example
@pytest.mark.parametrize("N,lower", [(0, 0.300), (4, 0.500), (8, 0.700), (12, 0.900)])
def test_doc_table_recursion_equals_closed_form(N, lower):
    rec = vb.viability_recursion_1d(**PARAMS, N=N)[N]
    assert rec is not None and rec[0] == pytest.approx(lower, abs=1e-9) and rec[1] == pytest.approx(1.0)
    assert vb.closed_form_lower_end(0.3, 0.15, 0.10, N) == pytest.approx(lower, abs=1e-12)


def test_recursion_equals_closed_form_for_every_horizon():
    rec = vb.viability_recursion_1d(**PARAMS, N=14)
    for n, k in enumerate(rec):
        assert k is not None and k[0] == pytest.approx(0.3 + 0.05 * n, abs=1e-9)
    assert vb.viability_recursion_1d(**PARAMS, N=17)[15:] == [None, None, None]  # 0.3 + 15 * 0.05 > 1: nothing survives 15 steps


def test_safe_horizon_is_twelve_steps_from_090():
    assert vb.safe_horizon_closed_form(0.90, 0.3, 0.15, 0.10) == 12  # floor((0.9 - 0.3)/0.05); 0.6/0.05 is not exactly 12 in binary
    assert vb.safe_horizon(0.90, **{k: PARAMS[k] for k in ("x_min", "x_max", "u_lo", "u_hi", "d")}) == 12


def test_closed_form_and_recursion_agree_on_a_grid_of_starts():
    for x0 in np.linspace(0.3, 1.0, 29):
        a = vb.safe_horizon_closed_form(float(x0), 0.3, 0.15, 0.10)
        b = vb.safe_horizon(float(x0), **{k: PARAMS[k] for k in ("x_min", "x_max", "u_lo", "u_hi", "d")})
        assert a == b


def test_float_guard_keeps_exact_multiples():
    # (x0 - x_min)/(d - u_max) is an exact integer in decimal arithmetic for these but not in binary
    for n in range(1, 20):
        x0 = 0.3 + n * 0.05
        assert vb.safe_horizon_closed_form(x0, 0.3, 0.15, 0.10) == n
    assert vb.safe_horizon_closed_form(0.3 + 12.5 * 0.05, 0.3, 0.15, 0.10) == 12  # a true non-multiple is still floored


def test_below_the_floor_is_not_viable_at_all():
    assert vb.safe_horizon_closed_form(0.2, 0.3, 0.15, 0.10) == -1
    assert vb.safe_horizon(0.2, **{k: PARAMS[k] for k in ("x_min", "x_max", "u_lo", "u_hi", "d")}) == -1


# --------------------------------------------------------------------------- infinite horizon
def test_infinite_horizon_kernel_is_empty_when_repair_is_too_weak():
    assert vb.infinite_horizon_kernel_is_empty(**PARAMS)  # u_max = 0.10 < d = 0.15
    assert vb.viability_recursion_1d(**PARAMS, N=15)[15] is None  # consistent with the finite recursion
    # a persistent deficit can only be postponed: the horizon is finite for every start in K
    assert all(math.isfinite(vb.safe_horizon(x0, 0.3, 1.0, 0.0, 0.10, 0.15)) for x0 in (0.3, 0.6, 1.0))


def test_enough_capacity_gives_an_infinite_horizon():
    assert not vb.infinite_horizon_kernel_is_empty(0.3, 1.0, 0.0, 0.15, 0.15)
    assert vb.safe_horizon(0.5, 0.3, 1.0, 0.0, 0.15, 0.15) == math.inf  # u = d holds the state forever
    assert vb.safe_horizon_closed_form(0.5, 0.3, 0.15, 0.20) == math.inf
    rec = vb.viability_recursion_1d(0.3, 1.0, 0.0, 0.20, 0.15, 10)
    assert all(k == (0.3, 1.0) for k in rec)  # the kernel is K itself


def test_a_forced_minimum_control_empties_the_kernel_from_above():
    # u must be >= 0.2 > d: the state is pushed up at 0.05 per step and leaves K
    assert vb.infinite_horizon_kernel_is_empty(0.3, 1.0, 0.2, 0.3, 0.15)
    assert vb.safe_horizon(0.95, 0.3, 1.0, 0.2, 0.3, 0.15) == 1  # 0.95 is in K_1 = [0.3, 0.95] but not in K_2 = [0.3, 0.90]
    rec = vb.viability_recursion_1d(0.3, 1.0, 0.2, 0.3, 0.15, 20)
    assert rec[1][0] == pytest.approx(0.3) and rec[1][1] == pytest.approx(0.95) and rec[2][1] == pytest.approx(0.90)
    assert rec[14] is not None and rec[15] is None  # upper end 1 - 0.05 n falls below 0.3 at n = 15


def test_reserve_needed():
    assert vb.reserve_needed(12, 0.15, 0.10) == pytest.approx(0.6)  # the margin above the floor that buys 12 steps
    assert vb.reserve_needed(12, 0.10, 0.15) == 0.0 and vb.reserve_needed(0, 0.15, 0.10) == 0.0
    # consistency with the horizon: starting at floor + reserve survives exactly that many steps
    assert vb.safe_horizon_closed_form(0.3 + vb.reserve_needed(7, 0.15, 0.10), 0.3, 0.15, 0.10) == 7


# --------------------------------------------------------------------------- grid scheme cross-check
def test_grid_kernel_agrees_with_the_exact_interval_within_one_cell():
    x = np.linspace(0.0, 1.2, 601)  # h = 0.002
    h = x[1] - x[0]
    ctrl = np.linspace(0.0, 0.10, 11)
    for N in (0, 4, 8, 12):
        exact = vb.viability_recursion_1d(**PARAMS, N=N)[N]
        for cons in (True, False):
            mask = vb.viability_kernel_grid_1d(x, ctrl, lambda s, u: s + u - 0.15, (0.3, 1.0), N, conservative=cons)
            assert x[mask].min() == pytest.approx(exact[0], abs=2 * h) and x[mask].max() == pytest.approx(exact[1], abs=2 * h)
        inner = vb.viability_kernel_grid_1d(x, ctrl, lambda s, u: s + u - 0.15, (0.3, 1.0), N, conservative=True)
        assert x[inner].min() >= exact[0] - 1e-9  # the conservative set never claims a start the exact kernel excludes


def test_grid_kernel_handles_a_nonlinear_map_and_empties():
    x = np.linspace(0.0, 1.0, 401)
    f = lambda s, u: 0.9 * s - 0.2 * s * s + u - 0.12  # nonlinear decay with a deficit, repair u in [0, 0.1]
    m = vb.viability_kernel_grid_1d(x, np.linspace(0.0, 0.1, 6), f, (0.3, 1.0), 6)
    sizes = [int(vb.viability_kernel_grid_1d(x, np.linspace(0.0, 0.1, 6), f, (0.3, 1.0), n).sum()) for n in range(0, 8)]
    assert sizes == sorted(sizes, reverse=True) and m.sum() < sizes[0]  # the kernels are nested: K_{i+1} subset of K_i
    assert vb.viability_kernel_grid_1d(x, [0.0], lambda s, u: s - 0.5, (0.3, 1.0), 3).sum() == 0  # a drop of 0.5 per step: empty


def test_validation():
    with pytest.raises(ValueError):
        vb.viability_recursion_1d(1.0, 0.3, 0.0, 0.1, 0.15, 3)  # x_min > x_max
    with pytest.raises(ValueError):
        vb.viability_recursion_1d(0.3, 1.0, 0.2, 0.1, 0.15, 3)  # u_lo > u_hi
    with pytest.raises(ValueError):
        vb.viability_recursion_1d(0.3, 1.0, 0.0, 0.1, float("nan"), 3)
    with pytest.raises(ValueError):
        vb.viability_recursion_1d(0.3, 1.0, 0.0, 0.1, 0.15, -1)
    with pytest.raises(ValueError):
        vb.safe_horizon(0.5, 0.3, 1.0, 0.0, 0.1, 0.15, n_max=0)
    with pytest.raises(ValueError):
        vb.closed_form_lower_end(0.3, 0.15, 0.10, -1)
    with pytest.raises(ValueError):
        vb.reserve_needed(-1, 0.15, 0.10)
    with pytest.raises(ValueError):
        vb.viability_kernel_grid_1d([0.0, 0.1, 0.25], [0.0], lambda s, u: s, (0.0, 1.0), 1)  # not uniform
    with pytest.raises(ValueError):
        vb.viability_kernel_grid_1d(np.linspace(0, 1, 10), [], lambda s, u: s, (0.0, 1.0), 1)
    assert not vb.contains(None, 0.5) and vb.contains((0.3, 0.9), 0.9)
