"""DOC-02 §12.2.1: MMS with a manufactured source, >= 4 grids (ratio 2), L1/L2/Linf, p_fit gate (|p_fit - p| <= 0.15)."""

from __future__ import annotations

import math

import pytest
import sympy as sp

import mms

GRIDS_HEAT = (10, 20, 40, 80, 160)
GRIDS_OTHER = (20, 40, 80, 160, 320)
_PTS = [(0.13, 0.0), (0.4, 0.07), (0.77, 0.31), (0.95, 0.5)]


# --------------------------------------------------------------------------- the manufactured sources are L[u_m]
def test_heat_source_equals_symbolic_operator():
    x, t = sp.symbols("x t")
    D, L = 0.1, 1.0
    u = 1 + sp.sin(2 * sp.pi * x / L + sp.Rational(1, 2)) * sp.exp(-t)
    f = sp.diff(u, t) - D * sp.diff(u, x, 2)
    man = mms.heat_manufactured(D, L)
    for xv, tv in _PTS:
        assert man["u"](xv, tv) == pytest.approx(float(u.subs({x: xv, t: tv})), rel=1e-13)
        assert man["f"](xv, tv) == pytest.approx(float(f.subs({x: xv, t: tv})), rel=1e-12, abs=1e-14)


def test_advection_diffusion_source_equals_symbolic_operator():
    x, t = sp.symbols("x t")
    a, D, k, L = 1.0, 0.005, 0.5, 1.0
    u = 1 + sp.Rational(1, 2) * sp.sin(2 * sp.pi / L * (x - sp.Rational(3, 10) * t)) * sp.exp(-t / 2)
    f = sp.diff(u, t) + a * sp.diff(u, x) - D * sp.diff(u, x, 2) + k * u
    man = mms.advection_diffusion_manufactured(a, D, k, L)
    for xv, tv in _PTS:
        assert man["f"](xv, tv) == pytest.approx(float(f.subs({x: xv, t: tv})), rel=1e-12, abs=1e-14)


def test_lwr_source_equals_symbolic_conservation_law():
    x, t = sp.symbols("x t")
    L, vf, rj, c = 2000.0, 15.0, 0.18, 5.0
    w = 2 * sp.pi / L
    rho = sp.Rational(5, 100) + sp.Rational(2, 100) * sp.sin(w * (x - c * t)) + sp.Rational(1, 100) * sp.cos(2 * w * (x - c * t))
    q = vf * rho * (1 - rho / rj)
    f = sp.diff(rho, t) + sp.diff(q, x)
    man = mms.lwr_manufactured(L, vf, 180.0, c)
    for xv, tv in [(100.0, 0.0), (850.0, 12.5), (1900.0, 30.0)]:
        assert man["u"](xv, tv) == pytest.approx(float(rho.subs({x: xv, t: tv})), rel=1e-13)
        assert man["f"](xv, tv) == pytest.approx(float(f.subs({x: xv, t: tv})), rel=1e-11, abs=1e-15)


def test_lwr_manufactured_density_is_subcritical_and_in_domain():
    man = mms.lwr_manufactured()
    vals = [man["u"](2000.0 * i / 200, 30.0 * j / 10) for i in range(201) for j in range(11)]
    assert 0.0 < min(vals) and max(vals) < 0.09  # rho_c = rho_j / 2 = 0.09 PCU/m: purely upwind Godunov flux
    with pytest.raises(ValueError):
        mms.lwr_manufactured(rho_j_pcu_km=100.0)  # rho_c = 0.05 < max rho_m


# --------------------------------------------------------------------------- helpers
def test_cell_average_gauss_is_accurate():
    assert mms.cell_average(math.sin, 0.0, 0.5) == pytest.approx((1.0 - math.cos(0.5)) / 0.5, rel=1e-8)
    assert mms.cell_average(lambda x: x**5, 0.0, 1.0) == pytest.approx(1.0 / 6.0, rel=1e-14)  # exact to degree 5
    assert mms.cell_average(lambda x: 3.0, -1.0, 4.0) == pytest.approx(3.0)


def test_error_norms_definitions():
    n = mms.error_norms([3.0, -4.0], 0.5)
    assert n["L1"] == pytest.approx(0.5 * 7.0) and n["L2"] == pytest.approx(math.sqrt(0.5 * 25.0))
    assert n["Linf"] == 4.0
    with pytest.raises(ValueError):
        mms.error_norms([], 0.1)
    with pytest.raises(ValueError):
        mms.error_norms([1.0], 0.0)
    with pytest.raises(ValueError, match="blew up"):
        mms.error_norms([1.0, float("nan")], 0.1)


# --------------------------------------------------------------------------- the gate passes on correct codes
def test_heat_ftcs_second_order_on_all_norms():
    s = mms.mms_study(mms.heat_mms_errors, GRIDS_HEAT, 2.0)
    assert s["passed"] and s["status"] == "PASS" and len(s["grids"]) == 5
    for norm in ("L1", "L2", "Linf"):
        assert abs(s["p_fit"][norm] - 2.0) <= 0.15 and s["passed_by_norm"][norm]
        assert all(abs(p - 2.0) < 0.15 for p in s["p_obs"][norm])  # even the coarse pair is asymptotic
        e = s["errors"][norm]
        assert all(e[i] > e[i + 1] for i in range(len(e) - 1))  # monotone convergence
    assert s["p_fit"]["L2"] == pytest.approx(2.03, abs=0.02)


def test_advection_diffusion_upwind_first_order():
    s = mms.mms_study(mms.advection_diffusion_mms_errors, GRIDS_OTHER, 1.0)
    assert s["passed"]
    assert all(0.85 < s["p_fit"][n] < 1.05 for n in ("L1", "L2", "Linf"))
    assert all(p < 1.0 + 1e-9 for p in s["p_obs"]["L1"])  # upwind approaches 1 from below


def test_lwr_godunov_first_order_on_smooth_subcritical_solution():
    s = mms.mms_study(mms.lwr_godunov_mms_errors, GRIDS_OTHER, 1.0)
    assert s["passed"]
    assert s["p_fit"]["Linf"] == pytest.approx(0.913, abs=0.02)
    assert s["p_fit"]["L1"] == pytest.approx(0.954, abs=0.02)
    # the observed order increases monotonically towards the formal order 1 as h -> 0
    for norm in ("L1", "L2", "Linf"):
        po = s["p_obs"][norm]
        assert all(po[i] < po[i + 1] for i in range(len(po) - 1)) and po[-1] > 0.95


def test_standard_suite_all_pass_and_is_deterministic():
    a = mms.standard_mms_suite()
    b = mms.standard_mms_suite()
    assert set(a) == {"heat_ftcs", "advection_diffusion_upwind", "lwr_godunov"}
    assert all(v["passed"] for v in a.values())
    assert a == b  # no RNG anywhere: bitwise-identical studies


# --------------------------------------------------------------------------- negative controls: a defect must FAIL
def test_wrong_source_fails_the_gate():
    s = mms.mms_study(mms.heat_mms_errors, GRIDS_HEAT, 2.0, source_scale=0.9)
    assert not s["passed"] and s["status"].startswith("FAIL")
    assert all(not ok for ok in s["passed_by_norm"].values())
    assert all(abs(s["p_fit"][n]) < 0.3 for n in ("L1", "L2", "Linf"))  # the error stalls: it does not converge at all
    lw = mms.mms_study(mms.lwr_godunov_mms_errors, GRIDS_OTHER, 1.0, source_scale=0.9)
    assert not lw["passed"] and lw["p_fit"]["L2"] < 0.85


def test_boundary_data_not_taken_from_u_m_fails():
    s = mms.mms_study(mms.heat_mms_errors, GRIDS_HEAT, 2.0, freeze_boundaries=True)
    assert not s["passed"] and s["p_fit"]["Linf"] == pytest.approx(0.0, abs=1e-9)  # error pinned by the boundary


def test_flipped_reaction_sign_fails():
    s = mms.mms_study(mms.advection_diffusion_mms_errors, GRIDS_OTHER, 1.0, reaction_sign=-1.0)
    assert not s["passed"] and max(s["p_fit"].values()) < 0.1


def test_gate_requires_every_norm_not_just_one():
    # tolerance tightened so that only some norms pass (|p_fit - 1| = 0.046, 0.058, 0.087 for L1, L2, Linf)
    s = mms.mms_study(mms.lwr_godunov_mms_errors, GRIDS_OTHER, 1.0, tol=0.07)
    assert s["passed_by_norm"] == {"L1": True, "L2": True, "Linf": False}
    assert not s["passed"] and s["status"].startswith("FAIL")


def test_wrong_formal_order_fails_even_for_a_correct_code():
    # claiming second order for a first-order scheme is a documentation defect and must be rejected
    s = mms.mms_study(mms.advection_diffusion_mms_errors, GRIDS_OTHER, 2.0)
    assert not s["passed"] and all(d < -0.9 for d in s["deviation"].values())


# --------------------------------------------------------------------------- study validation
def test_study_requires_four_grids_with_ratio_two():
    with pytest.raises(ValueError, match="at least 4"):
        mms.mms_study(mms.heat_mms_errors, (10, 20, 40), 2.0)  # the legacy 3-grid study is not a gate
    with pytest.raises(ValueError, match="ratio exactly 2"):
        mms.mms_study(mms.heat_mms_errors, (10, 20, 40, 100), 2.0)
    with pytest.raises(ValueError, match="ratio exactly 2"):
        mms.mms_study(mms.heat_mms_errors, (10, 15, 30, 60), 2.0)


def test_solver_input_validation():
    with pytest.raises(ValueError):
        mms.heat_mms_errors(1)
    with pytest.raises(ValueError):
        mms.advection_diffusion_mms_errors(20, a=-1.0)
    with pytest.raises(ValueError):
        mms.lwr_godunov_mms_errors(20, cfl=1.5)
    with pytest.raises(ValueError):
        mms.lwr_godunov_mms_errors(1)


def test_heat_time_step_respects_ftcs_stability_and_scales_with_dx_squared():
    r = [mms.heat_mms_errors(n) for n in (10, 20)]
    for n, row in zip((10, 20), r):
        assert 0.1 * row["dt"] / (1.0 / n) ** 2 <= 0.4 + 1e-12  # D dt / dx^2 <= 0.4 < 1/2
    assert 3.0 < r[0]["dt"] / r[1]["dt"] <= 4.0 + 1e-9  # dt ~ dx^2 (ceil of the step count rounds dt down)


def test_lwr_scheme_respects_the_cfl_design_limit_and_resolves_the_signal():
    row = mms.lwr_godunov_mms_errors(320)
    assert row["dt"] * 15.0 / row["h"] <= 0.5 + 1e-12  # CFL <= 0.5 (below the INV-02 design limit 0.9)
    assert row["Linf"] < 1e-3  # < 5 % of the 0.02 PCU/m oscillation amplitude on the finest grid


# --------------------------------------------------------------------------- legacy study is untouched
def test_legacy_mms_convergence_is_unchanged_and_second_order():
    legacy = mms.mms_convergence()
    assert [e["nx"] for e in legacy["errors"]] == [20, 40, 80]
    assert all(1.9 < p < 2.1 for p in legacy["observed_orders"])
    assert "gate" not in legacy  # no pass/fail verdict: this is why it is not the section 12.2.1 procedure
