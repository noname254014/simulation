"""Batch 21: audit pins for the legacy 1-D solver ``shallowwater.py`` (DOC-02 section 7.5, TST-VAL-08).

Closed forms: lake at rest and the Stoker wet-bed dam break (intermediate state from
2(c0 - cm) = (hm - hr) sqrt(g (hm + hr) / (2 hm hr)), label C).
"""

from __future__ import annotations

import math

import pytest
from scipy.optimize import brentq

import shallowwater as sw

G = 9.81


def _stoker(hl: float, hr: float):
    c0 = math.sqrt(G * hl)

    def residual(hm: float) -> float:
        return 2.0 * (c0 - math.sqrt(G * hm)) - (hm - hr) * math.sqrt(G * (hm + hr) / (2.0 * hm * hr))

    hm = brentq(residual, hr + 1e-12, hl - 1e-12)
    um = 2.0 * (c0 - math.sqrt(G * hm))
    shock = hm * um / (hm - hr)
    return hm, um, shock


def _exact_depth(x: float, t: float, hl: float, hr: float) -> float:
    hm, um, shock = _stoker(hl, hr)
    c0, cm = math.sqrt(G * hl), math.sqrt(G * hm)
    xi = x / t
    if xi < -c0:
        return hl
    if xi < um - cm:
        return (2.0 * c0 - xi) ** 2 / (9.0 * G)
    if xi < shock:
        return hm
    return hr


def _l1(nx: int, **kw) -> tuple[float, dict]:
    run = sw.simulate_dam_break(length_m=1000.0, nx=nx, h_left=2.0, h_right=0.5, t_end=20.0, sample_every=10**9, **kw)
    dx = run["dx_m"]
    err = sum(abs(run["final_depths_m"][i] - _exact_depth((i + 0.5) * dx - 500.0, 20.0, 2.0, 0.5)) * dx for i in range(nx))
    return err, run


@pytest.mark.parametrize(
    "bed_fn",
    [lambda i: 0.0, lambda i: 0.5 * math.exp(-(((i - 50) / 8.0) ** 2)), lambda i: 0.005 * i],
    ids=["flat", "gaussian-bump", "slope"],
)
def test_lake_at_rest_is_preserved_on_variable_bed(bed_fn) -> None:
    n, eta = 100, 2.0
    bed = [bed_fn(i) for i in range(n)]
    h = [eta - z for z in bed]
    q = [0.0] * n
    for _ in range(200):
        h, q = sw.rusanov_step(h, q, 10.0, 0.05, bed)
    assert max(abs(v) for v in q) < 1e-12
    assert max(abs(h[i] + bed[i] - eta) for i in range(n)) < 1e-12


def test_stoker_plateau_and_front_positions() -> None:
    hm, um, shock = _stoker(2.0, 0.5)
    assert hm == pytest.approx(1.1034938538, rel=1e-9)
    assert um == pytest.approx(2.2785367923, rel=1e-9)
    assert shock == pytest.approx(4.1663246942, rel=1e-9)
    _, run = _l1(400)
    dx = run["dx_m"]
    plateau = [run["final_depths_m"][i] for i in range(400) if 0.0 < (i + 0.5) * dx - 500.0 < 60.0]
    assert max(abs(v - hm) for v in plateau) < 0.03 * hm


def test_l1_error_against_stoker_decreases_with_refinement() -> None:
    errors = [_l1(nx)[0] for nx in (100, 200, 400)]
    assert errors[0] > errors[1] > errors[2]
    order = math.log(errors[1] / errors[2]) / math.log(2.0)
    assert order > 0.5  # first-order scheme on a shock + rarefaction: observed ~0.7


def test_closed_domain_conserves_volume_with_and_without_friction() -> None:
    _, run = _l1(200)
    assert run["mass_error_rel"] < 1e-14
    h = [2.0] * 50 + [0.5] * 50
    q = [0.0] * 100
    v0 = math.fsum(h)
    for _ in range(100):
        h, q = sw.rusanov_step(h, q, 10.0, 0.5, None, 0.03)
    assert abs(math.fsum(h) - v0) < 1e-12


def test_friction_only_reduces_momentum() -> None:
    h = [2.0] * 20 + [0.5] * 20
    q = [0.0] * 40
    h1, q1 = sw.rusanov_step(h, q, 10.0, 0.5, None, 0.0)
    h2, q2 = sw.rusanov_step(h, q, 10.0, 0.5, None, 0.05)
    assert h1 == h2
    assert all(abs(b) <= abs(a) + 1e-15 for a, b in zip(q1, q2))
    assert any(abs(b) < abs(a) for a, b in zip(q1, q2))


def test_depth_stays_non_negative_and_bounded_for_standard_cfl_values() -> None:
    for cfl in (0.4, 0.5, 0.9):
        run = sw.simulate_dam_break(nx=200, cfl=cfl, t_end=20.0, sample_every=10**9)
        assert run["min_depth_final"] >= 0.5 - 1e-9
        assert run["max_depth_final"] <= 2.0 + 1e-9
        assert run["time"]["actual_end_s"] == 20.0


def test_equal_depths_stay_at_rest() -> None:
    run = sw.simulate_dam_break(nx=40, h_left=1.0, h_right=1.0, t_end=10.0, sample_every=10**9)
    assert max(abs(v) for v in run["final_discharge_m2_s"]) == 0.0
    assert set(run["final_depths_m"]) == {1.0}


def test_run_is_deterministic() -> None:
    a = sw.simulate_dam_break(nx=60, t_end=10.0)
    b = sw.simulate_dam_break(nx=60, t_end=10.0)
    assert a == b


def test_oversized_step_raises_instead_of_clipping() -> None:
    h = [2.0] * 5 + [1e-6] * 5
    with pytest.raises(RuntimeError):
        sw.rusanov_step(h, [0.0] * 10, 1.0, 50.0)


@pytest.mark.parametrize(
    "kwargs",
    [
        {"nx": 3},
        {"nx": True},
        {"nx": 10.0},
        {"cfl": 0.95},
        {"cfl": 0.0},
        {"cfl": float("nan")},
        {"h_left": 0.0},
        {"h_right": -1.0},
        {"t_end": 0.0},
        {"length_m": float("inf")},
        {"sample_every": 0},
    ],
)
def test_dam_break_rejects_invalid_input(kwargs) -> None:
    with pytest.raises(ValueError):
        sw.simulate_dam_break(**kwargs)


@pytest.mark.parametrize(
    "args",
    [
        ([-0.1, 1.0], [0.0, 0.0], 1.0, 0.1),
        ([1.0, 1.0], [0.0], 1.0, 0.1),
        ([1.0, 1.0], [0.0, 0.0], 0.0, 0.1),
        ([1.0, 1.0], [0.0, 0.0], 1.0, -0.1),
        ([1.0], [0.0], 1.0, 0.1),
        ([1.0, float("nan")], [0.0, 0.0], 1.0, 0.1),
    ],
)
def test_rusanov_step_rejects_invalid_input(args) -> None:
    with pytest.raises(ValueError):
        sw.rusanov_step(*args)
