"""Formulas sent to ``/analysis`` (module ``si``) are data: they must never be executed as Python."""

from __future__ import annotations

import pytest
import sympy

import analysis
import si

SCENARIO = {"seed": 1, "duration_minutes": 30, "demand_pcu_per_hour": 1000, "rainfall_intensity_mm_per_hour": 0}


def _report(rhs: str, params: list[str] | None = None) -> dict:
    return si.structural_identifiability_report(["x1"], ["x1"], [rhs], params or ["k"])


@pytest.mark.parametrize(
    "formula",
    [
        "x1.__class__",
        "__import__('os')",
        "open('f')",
        "exp(x1)",
        "x1[0]",
        "'a'",
        "(lambda: k)()",
        "[k for k in x1]",
        "x1 if k else x1",
        "x1 < k",
        "x1 + unknown_name",
        "k**x1",
        "x1**9",
        "((x1**8)**8)",
        "x1/0",
        "1e999*x1",
        "10**12*10**2*x1",
        "k*x1 " * 80,
        "",
    ],
)
def test_anything_but_small_arithmetic_is_rejected(formula: str) -> None:
    with pytest.raises(ValueError):
        _report(formula)


@pytest.mark.parametrize("name", ["x:100", "a b", "_k", "k()", "", "k" * 40])
def test_names_cannot_smuggle_syntax_or_symbol_ranges(name: str) -> None:
    with pytest.raises(ValueError):
        si.structural_identifiability_report(["x1"], ["x1"], ["-x1"], [name])


@pytest.mark.parametrize(
    "kwargs",
    [
        {"rhs_exprs": []},
        {"rhs_exprs": ["-x1", "-x1"]},
        {"order": 50},
        {"param_names": [f"p{i}" for i in range(13)]},
        {"output_exprs": ["x1"] * 5},
    ],
)
def test_model_size_is_bounded(kwargs: dict) -> None:
    model = {"output_exprs": ["x1"], "state_names": ["x1"], "rhs_exprs": ["-k*x1"], "param_names": ["k"], **kwargs}
    with pytest.raises(ValueError):
        si.structural_identifiability_report(**model)


@pytest.mark.parametrize("formula", ["-k*x1", "-k*x1 + 2.5e-3", "x1^2/(k + x1^2)", "-(k*x1)**2 - k/x1"])
def test_polynomial_and_rational_models_still_work(formula: str) -> None:
    assert _report(formula)["parameter_identifiable"] == {"k": True}


def test_user_text_never_reaches_sympify(monkeypatch: pytest.MonkeyPatch) -> None:
    real = sympy.sympify

    def guard(value, *args, **kwargs):
        assert not isinstance(value, str), "user text reached sympify"
        return real(value, *args, **kwargs)

    monkeypatch.setattr(sympy, "sympify", guard)
    si.lie_derivative_series(["x1"], ["x1"], ["-k*x1"], ["k"])
    si.structural_identifiability_check(["x1"], ["x1"], ["-k*x1"], ["k"])
    _report("-k*x1")


def test_analysis_reports_a_rejected_formula_as_a_module_error() -> None:
    out = analysis.run_analysis({
        "scenario": SCENARIO,
        "modules": ["si"],
        "params": {"si": {"mode": "lie", "rhs": ["x1.__class__"]}},
    })
    assert "si" in out["module_errors"]
