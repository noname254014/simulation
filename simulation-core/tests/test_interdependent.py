"""DOC-02 section 15.7: Buldyrev interdependent ER networks (TST-UNIT-08 p_c<k> = 2.4554) and the IIM / Leontief bridge (TST-INV-19)."""

from __future__ import annotations

import math

import numpy as np
import pytest

import interdependent as ib
import invariant_gate as ig


# --------------------------------------------------------------------------- closed forms
def test_critical_point_matches_published_numbers():
    cp = ib.critical_point()
    assert cp["y_c"] == pytest.approx(1.25643, abs=1e-5) and math.expm1(cp["y_c"]) == pytest.approx(2.0 * cp["y_c"], rel=1e-12)
    assert cp["pc_a"] == pytest.approx(2.4554, abs=5e-4)  # TST-UNIT-08: p_c <k> = 2.4554 +- 0.0005
    assert cp["f_c"] == pytest.approx(0.28467, abs=1e-5) and cp["f_c"] == pytest.approx(math.exp(-cp["y_c"]))
    assert cp["x_c_a"] == pytest.approx(1.2564, abs=1e-4)


def test_tangency_is_the_minimum_of_the_curve():
    cp = ib.critical_point()
    for y in np.linspace(0.2, 6.0, 60):
        assert ib._g(float(y)) >= cp["pc_a"] - 1e-12  # y/(1-e^-y)^2 never goes below p_c a


def test_table_rows_match_doc():
    rows = {int(r["k"]): r for r in ib.buldyrev_table()}
    exp = {
        3: (0.3333, 0.667, 0.8185, 0.182, 0.4188),
        4: (0.2500, 0.750, 0.6139, 0.386, 0.3141),
        6: (0.1667, 0.833, 0.4092, 0.591, 0.2094),
        10: (0.1000, 0.900, 0.2455, 0.754, 0.1256),
    }
    for k, e in exp.items():
        r = rows[k]
        got = (r["pc_single"], r["max_removable_single"], r["pc_dependent"], r["max_removable_dependent"], r["giant_at_pc"])
        assert got == pytest.approx(e, abs=6e-4)
    assert rows[4]["max_removable_dependent"] < 0.52 * rows[4]["max_removable_single"]  # 38.6 % vs 75 %


@pytest.mark.parametrize("p,x", [(0.55, 0.0), (0.60, 0.0), (0.62, 0.3689), (0.65, 0.4598), (0.70, 0.5576), (0.80, 0.7088), (1.00, 0.9570)])
def test_theory_column_of_the_verification_table(p, x):
    assert ib.mutual_giant_fraction(4.0, p) == pytest.approx(x, abs=5e-5)


def test_fixed_point_equation_and_first_order_jump():
    for p in (0.62, 0.8, 1.0):
        x = ib.mutual_giant_fraction(4.0, p)
        assert x == pytest.approx(p * (1.0 - math.exp(-4.0 * x)) ** 2, abs=1e-12)
    pc = ib.interdependent_critical_p(4.0)
    just_above, just_below = ib.mutual_giant_fraction(4.0, pc * 1.0001), ib.mutual_giant_fraction(4.0, pc * 0.9999)
    assert just_below == 0.0 and just_above == pytest.approx(0.3141, abs=2e-2)  # a jump of ~0.31 to zero: discontinuous
    assert ib.interdependent_critical_p(4.0) > ib.single_network_critical_p(4.0)


def test_validation_and_generation_cost():
    for a, p in ((0.0, 0.5), (4.0, 1.5), (4.0, -0.1)):
        with pytest.raises(ValueError):
            ib.mutual_giant_fraction(a, p)
    with pytest.raises(ValueError):
        ib.interdependent_critical_p(-1.0)
    assert ib.generations_to_minutes(23) == pytest.approx(23.0)  # 23 generations of 60 s = 23 simulated minutes
    assert ib.generations_to_minutes(10, 30.0) == pytest.approx(5.0)
    with pytest.raises(ValueError):
        ib.generations_to_minutes(-1)


# --------------------------------------------------------------------------- simulation (muc E)
def test_simulation_matches_theory_above_the_threshold():
    rows = ib.buldyrev_scan(20_000, 4.0, [0.65, 0.80, 1.00], runs=3, seed=7)
    for r in rows:
        assert r["x_min"] - 0.02 <= r["theory"] <= r["x_max"] + 0.02  # doc: ranges within ~0.004 of theory at N = 5e4


def test_simulation_collapses_below_the_threshold_and_slows_down_near_it():
    below = ib.buldyrev_simulation(20_000, 4.0, 0.55, seed=3)
    assert below["x"] < 1e-3 and below["theory"] == 0.0  # the mutual giant component is (numerically) empty
    near = [ib.buldyrev_simulation(20_000, 4.0, 0.62, seed=3, run=r)["iterations"] for r in range(3)]
    far = ib.buldyrev_simulation(20_000, 4.0, 1.0, seed=3)["iterations"]
    assert min(near) > far  # more cascade generations close to p_c (critical slowing)


def test_simulation_is_deterministic_and_validated():
    assert ib.buldyrev_simulation(2000, 4.0, 0.7, seed=1) == ib.buldyrev_simulation(2000, 4.0, 0.7, seed=1)
    assert ib.buldyrev_simulation(2000, 4.0, 0.7, seed=1) != ib.buldyrev_simulation(2000, 4.0, 0.7, seed=2)
    with pytest.raises(ValueError):
        ib.buldyrev_simulation(5, 4.0, 0.7, seed=0)
    with pytest.raises(ValueError):
        ib.buldyrev_scan(1000, 4.0, [0.7], runs=0, seed=0)


# --------------------------------------------------------------------------- IIM (muc I)
A_STAR = [[0.0, 0.2, 0.1], [0.3, 0.0, 0.2], [0.1, 0.1, 0.0]]


def test_iim_example_matches_doc():
    out = ib.iim_solve(A_STAR, [0.20, 0.0, 0.0])
    assert out["rho"] == pytest.approx(0.33318, abs=5e-6)
    assert out["leontief"] == pytest.approx(
        np.array([[1.0853, 0.2326, 0.1550], [0.3544, 1.0963, 0.2547], [0.1440, 0.1329, 1.0410]]), abs=5.1e-5
    )
    assert out["q"] == pytest.approx([0.2171, 0.0709, 0.0288], abs=5.1e-5) and out["q_total"] == pytest.approx(0.3167, abs=5e-5)
    assert out["amplification"][0] == pytest.approx(1.0853, abs=5e-5)
    assert out["spreading_power"] == pytest.approx([1.5836, 1.4618, 1.4507], abs=5.1e-5)  # sector 1 spreads most
    assert out["sensitivity"] == pytest.approx([1.4729, 1.7054, 1.3178], abs=5.1e-5)  # sector 2 is the most exposed
    assert out["residual"] < 1e-14 and not out["q_exceeds_one"]


def test_neumann_series_truncation_error_and_norm_bound():
    exact = ib.iim_solve(A_STAR)["leontief"]
    assert np.abs(ib.neumann_series(A_STAR, 5) - exact).max() == pytest.approx(0.00096, abs=5e-6)
    assert np.abs(ib.neumann_series(A_STAR, 60) - exact).max() < 1e-12
    bound = ib.neumann_norm_bound(A_STAR)  # ||A||_inf = 0.5 -> 1/(1-0.5) = 2
    assert bound == pytest.approx(2.0) and ib.iim_solve(A_STAR)["inf_norm"] <= bound
    assert ib.iim_solve(A_STAR)["inf_norm"] == pytest.approx(ig.leontief_amplification(A_STAR))  # same quantity as INV-19's output
    assert ib.neumann_norm_bound([[0.0, 1.2], [0.0, 0.0]]) is None  # ||A|| >= 1: the bound does not apply (rho = 0 though)
    with pytest.raises(ValueError):
        ib.neumann_norm_bound(A_STAR, ord=2)


def test_amplification_blows_up_as_rho_tends_to_one():
    amps = []
    for s in (0.5, 0.9, 0.99, 0.999):
        out = ib.iim_solve([[0.0, s], [s, 0.0]])  # rho = s
        assert out["rho"] == pytest.approx(s) and out["inf_norm"] >= 1.0 / (1.0 - s) - 1e-9  # lower bound 1/(1-rho)
        amps.append(out["inf_norm"])
    assert amps == sorted(amps) and amps[-1] > 500.0


def test_inv19_boundary_and_validation():
    with pytest.raises(ValueError):
        ib.iim_solve([[0.0, 1.0], [1.0, 0.0]])  # rho = 1: singular
    with pytest.raises(ValueError):
        ib.iim_solve([[0.0, 0.8], [1.4, 0.0]])  # rho > 1
    with pytest.raises(ValueError):
        ib.iim_solve([[0.0, -0.1], [0.1, 0.0]])  # negative interaction (INV-19: A* >= 0)
    with pytest.raises(ValueError):
        ib.iim_solve([[0.0, 0.1, 0.0], [0.1, 0.0, 0.0]])
    with pytest.raises(ValueError):
        ib.iim_solve(A_STAR, [0.1, 0.1])
    with pytest.raises(ValueError):
        ib.iim_solve(A_STAR, [0.1, -0.1, 0.0])
    gate = ig.inv19_io_stability(A_STAR)
    assert gate["rho"] == pytest.approx(ib.iim_solve(A_STAR)["rho"]) and gate["starts_run"]  # one source of truth for rho


def test_q_above_one_is_reported_not_clipped():
    out = ib.iim_solve(A_STAR, [0.9, 0.9, 0.9])
    assert out["q_exceeds_one"] and out["q"].max() > 1.0  # the physical range [0, 1] is violated: say so, do not repair
