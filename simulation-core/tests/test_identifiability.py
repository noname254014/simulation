"""``identifiability.py`` (local sensitivity diagnostics) and ``si.py`` (Lie-derivative rank diagnostics), including the
additive corrections ``identifiability_svd`` (unit-free, any-size collinearity) and ``structural_identifiability_report``
(correct per-parameter flags).  Labels U: local, necessary-not-sufficient diagnostics, not identifiability proofs."""

from __future__ import annotations

import math

import numpy as np
import pytest

import identifiability as idf
import si

T = np.linspace(1.0, 5.0, 8)


# --- sensitivity matrix -------------------------------------------------------------------------------------------------
def test_sensitivity_matrix_matches_the_analytic_jacobian():
    def model(th):
        return [th[0] * math.exp(-th[1] * t) for t in T]

    th = [2.0, 0.3]
    S = idf.sensitivity_matrix(model, th)
    for i, t in enumerate(T):
        assert S[i][0] == pytest.approx(math.exp(-0.3 * t), rel=1e-7)
        assert S[i][1] == pytest.approx(-2.0 * t * math.exp(-0.3 * t), rel=1e-7)


def test_sensitivity_matrix_is_exact_for_a_linear_model_and_shape_is_outputs_by_params():
    S = idf.sensitivity_matrix(lambda th: [3 * th[0] + th[1], th[0] - 2 * th[1], 5 * th[1]], [1.0, 2.0])
    assert len(S) == 3 and len(S[0]) == 2
    assert S == [[pytest.approx(3.0), pytest.approx(1.0)], [pytest.approx(1.0), pytest.approx(-2.0)],
                 [pytest.approx(0.0, abs=1e-8), pytest.approx(5.0)]]


# --- legacy report --------------------------------------------------------------------------------------------------------
def test_report_flags_a_parameter_the_outputs_do_not_depend_on():
    rep = idf.identifiability_report(lambda th: [th[0] * t for t in T], [2.0, 7.0], ["slope", "unused"])
    flags = {p["name"]: p["practically_identifiable"] for p in rep["parameters"]}
    assert flags == {"slope": True, "unused": False}
    assert rep["n_outputs"] == len(T) and rep["n_params"] == 2


def test_report_finds_collinear_pairs_but_not_the_product_parameter_as_unidentifiable():
    rep = idf.identifiability_report(lambda th: [th[0] * th[1] * t for t in T], [2.0, 3.0], ["a", "b"])
    assert rep["high_correlation_pairs"]["a~b"] == pytest.approx(1.0, abs=1e-9)
    assert all(p["practically_identifiable"] for p in rep["parameters"])      # column norms alone cannot see it (B55)


def test_report_relative_norm_depends_on_the_units_of_theta_b55():
    """Same physics, theta_2 expressed in other units: the column-norm verdict flips, the SVD verdict does not."""
    def metres(th):
        return [th[0] * t + th[1] * t ** 2 for t in T]

    def millimetres(th):                         # th[1] is in "mm per s^2" instead of "m per s^2"
        return [th[0] * t + 1e-6 * th[1] * t ** 2 for t in T]

    rep_m = idf.identifiability_report(metres, [1.0, 1.0])
    rep_mm = idf.identifiability_report(millimetres, [1.0, 1.0])
    rel_m = [p["relative_norm"] for p in rep_m["parameters"]]
    rel_mm = [p["relative_norm"] for p in rep_mm["parameters"]]
    assert rel_m[1] > 0.5 and rel_mm[1] < 1e-3
    assert rep_m["parameters"][1]["practically_identifiable"] and not rep_mm["parameters"][1]["practically_identifiable"]
    # log-sensitivity singular values are the same for theta = (1, 1) and the rescaled model at theta = (1, 1e6)
    a = idf.identifiability_svd(metres, [1.0, 1.0])["singular_values"]
    b = idf.identifiability_svd(millimetres, [1.0, 1e6])["singular_values"]
    assert a == pytest.approx(b, rel=1e-4)


def test_report_input_validation():
    with pytest.raises(ValueError):
        idf.identifiability_report(lambda th: [th[0]], [1.0, 2.0], ["only_one_name"])
    rep = idf.identifiability_report(lambda th: [0.0, 0.0], [1.0])                      # all-zero sensitivity: no division by zero
    assert not rep["parameters"][0]["practically_identifiable"]


# --- additive SVD diagnostic ------------------------------------------------------------------------------------------------
def test_svd_finds_a_collinear_combination_of_three_parameters():
    def model(th):
        return [th[0] * th[1] * t + th[2] * t ** 2 for t in T]

    d = idf.identifiability_svd(model, [2.0, 3.0, 0.5], ["a", "b", "c"])
    assert d["rank"] == 2 and d["n_params"] == 3
    assert d["singular_values"][-1] < 1e-8 * d["singular_values"][0]
    assert d["null_share"]["a"] == pytest.approx(1 / math.sqrt(2), abs=1e-6)
    assert d["null_share"]["b"] == pytest.approx(1 / math.sqrt(2), abs=1e-6)
    assert d["null_share"]["c"] < 1e-6
    assert d["practically_identifiable"] == {"a": False, "b": False, "c": True}
    v = d["unidentifiable_directions"][0]
    assert abs(v["a"]) == pytest.approx(abs(v["b"]), rel=1e-6) and v["a"] * v["b"] < 0          # a up, b down: log(ab) fixed
    assert d["condition_number"] > 1e8


def test_svd_well_posed_model_is_fully_identifiable():
    d = idf.identifiability_svd(lambda th: [th[0] * math.exp(-th[1] * t) for t in T], [2.0, 0.3], ["A", "k"])
    assert d["rank"] == 2 and all(d["practically_identifiable"].values())
    assert d["condition_number"] < 1e3
    assert not d["unidentifiable_directions"]


def test_svd_validation():
    model = lambda th: [th[0]] * 3
    for bad in ([], [0.0, 1.0], [float("nan")], [float("inf")]):
        with pytest.raises(ValueError):
            idf.identifiability_svd(model, bad)
    with pytest.raises(ValueError):
        idf.identifiability_svd(model, [1.0], ["a", "b"])


# --- Lie derivatives ---------------------------------------------------------------------------------------------------------
def test_lie_derivatives_of_a_linear_decay():
    out = si.lie_derivative_series(["x"], ["x"], ["-a*x"], ["a"], order=3)
    import sympy as sp

    x, a = sp.symbols("x a")
    expected = [x, -a * x, a ** 2 * x, -a ** 3 * x]
    for got, want in zip(out["series"][0], expected):
        assert sp.simplify(sp.sympify(got) - want) == 0
    assert out["orders"] == 4


def test_lie_derivatives_two_state_system():
    out = si.lie_derivative_series(["x1"], ["x1", "x2"], ["x2", "-k*x1"], ["k"], order=2)
    import sympy as sp

    x1, x2, k = sp.symbols("x1 x2 k")
    assert sp.simplify(sp.sympify(out["series"][0][1]) - x2) == 0
    assert sp.simplify(sp.sympify(out["series"][0][2]) + k * x1) == 0


# --- legacy structural check and its flag defect --------------------------------------------------------------------------
def test_legacy_check_rank_is_correct_but_flags_say_identifiable_for_a_product_b54():
    leg = si.structural_identifiability_check(["x"], ["x"], ["-a*b*x"], ["a", "b"])
    assert leg["rank"] == 1 and leg["n_parameters"] == 2 and not leg["all_identifiable_at_point"]
    assert all(bool(v) for v in leg["parameter_flags"].values())     # documented defect: contradicts the rank


def test_legacy_check_identifiable_and_unused_parameter():
    ok = si.structural_identifiability_check(["x"], ["x"], ["-a*x+b"], ["a", "b"])
    assert ok["rank"] == 2 and ok["all_identifiable_at_point"]
    unused = si.structural_identifiability_check(["x"], ["x"], ["-a*x"], ["a", "c"])
    assert unused["rank"] == 1 and not bool(unused["parameter_flags"]["c"]) and bool(unused["parameter_flags"]["a"])


# --- additive corrected report -----------------------------------------------------------------------------------------------
def test_report_product_parameters_are_not_individually_identifiable():
    r = si.structural_identifiability_report(["x"], ["x"], ["-a*b*x"], ["a", "b"])
    assert r["rank"] == 1 and not r["all_identifiable_at_point"]
    assert r["parameter_identifiable"] == {"a": False, "b": False}
    v = r["unidentifiable_directions"][0]
    assert v["a"] * v["b"] < 0 and abs(v["a"]) > 0 and abs(v["b"]) > 0
    assert math.hypot(v["a"], v["b"]) == pytest.approx(1.0, abs=1e-12)
    assert r["ranks_per_point"] == [1, 1, 1]


def test_report_full_rank_identifiable_and_partially_unidentifiable_models():
    full = si.structural_identifiability_report(["x"], ["x"], ["-a*x+b"], ["a", "b"])
    assert full["rank"] == 2 and full["all_identifiable_at_point"]
    assert full["parameter_identifiable"] == {"a": True, "b": True}
    assert full["unidentifiable_directions"] == []
    part = si.structural_identifiability_report(["x"], ["x"], ["-a*x"], ["a", "c"])
    assert part["parameter_identifiable"] == {"a": True, "c": False}
    assert part["null_space_share"]["c"] == pytest.approx(1.0, abs=1e-9)


def test_report_sum_of_two_rates_is_not_resolvable_but_two_outputs_fix_it():
    """x' = -(a+b)x observed alone only fixes a+b; also observing the split state y' = -b y separates them."""
    one = si.structural_identifiability_report(["x"], ["x"], ["-(a+b)*x"], ["a", "b"])
    assert one["rank"] == 1 and one["parameter_identifiable"] == {"a": False, "b": False}
    two = si.structural_identifiability_report(["x", "y"], ["x", "y"], ["-(a+b)*x", "-b*y"], ["a", "b"])
    assert two["rank"] == 2 and all(two["parameter_identifiable"].values())


def test_report_is_deterministic_and_validates_n_points():
    a = si.structural_identifiability_report(["x"], ["x"], ["-a*x+b"], ["a", "b"], n_points=2)
    b = si.structural_identifiability_report(["x"], ["x"], ["-a*x+b"], ["a", "b"], n_points=2)
    assert a == b
    for bad in (0, -1, True, 1.5):
        with pytest.raises(ValueError):
            si.structural_identifiability_report(["x"], ["x"], ["-a*x"], ["a"], n_points=bad)


def test_report_single_parameter_edge_case():
    r = si.structural_identifiability_report(["x"], ["x"], ["-a*x"], ["a"])
    assert r["rank"] == 1 and r["all_identifiable_at_point"] and r["parameter_identifiable"] == {"a": True}
