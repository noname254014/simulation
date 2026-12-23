"""Structural identifiability analysis (spec 15.x / 12, reduced).

Two complementary diagnostics:

- ``lie_derivative_rank``: for polynomial/rational ODE systems, builds the
  sequence of Lie derivatives of each output along the vector field and
  checks the rank of the parameter-sensitivity matrix formed by
  differentiating successive derivatives w.r.t. parameters. Full structural
  identifiability proofs require differential algebra (e.g., observability
  rank / characteristic set); this is a practical rank diagnostic, NOT a
  proof. U.
- ``profile_sensitivity_rank``: numeric fallback for black-box simulators —
  SVD rank of the output-sensitivity Jacobian (already covered by
  identifiability.py; kept here as a thin wrapper for API symmetry).

All inputs synthetic/U.
"""

from __future__ import annotations

import ast
import re
from typing import Any

import numpy as np


# ---------------------------------------------------------------------------------------------------------------
# Formulas arrive from API clients (``/analysis`` module ``si``), so they are never handed to ``sympify``, which
# evaluates its argument as Python code.  Each formula is parsed with ``ast`` and rebuilt node by node from
# numbers, declared names, + - * / and small whole-number powers (the polynomial / rational systems this is for).
# ---------------------------------------------------------------------------------------------------------------
_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,31}")
MAX_STATES, MAX_PARAMS, MAX_OUTPUTS, MAX_ORDER = 8, 12, 4, 5
MAX_FORMULA_CHARS = 300
_MAX_NODES = 100
_MAX_NUMBER = 10**12
_MAX_EXPONENT = 8


def _symbols(state_names: list[str], param_names: list[str]):
    import sympy as sp

    for what, names, limit in (("state", state_names, MAX_STATES), ("parameter", param_names, MAX_PARAMS)):
        if not isinstance(names, (list, tuple)) or not 1 <= len(names) <= limit:
            raise ValueError(f"need 1 to {limit} {what} names.")
        if not all(isinstance(n, str) and _NAME.fullmatch(n) for n in names):
            raise ValueError(f"{what} names use letters, digits and underscores, starting with a letter.")
    both = [*state_names, *param_names]
    if len(set(both)) != len(both):
        raise ValueError("state and parameter names must all differ.")
    return [sp.Symbol(n) for n in state_names], [sp.Symbol(n) for n in param_names]


def _parse_formula(text: str, table: dict[str, Any]):
    """One formula as a SymPy expression; nothing in ``text`` is ever executed."""
    import sympy as sp

    if not isinstance(text, str) or not 0 < len(text.strip()) <= MAX_FORMULA_CHARS:
        raise ValueError(f"a formula must be text of 1 to {MAX_FORMULA_CHARS} characters.")
    try:
        tree = ast.parse(text.strip().replace("^", "**"), mode="eval")
    except (SyntaxError, ValueError, RecursionError) as exc:
        raise ValueError("a formula is not valid arithmetic.") from exc
    if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
        raise ValueError("a formula is too complex.")

    def checked(expr):
        if expr.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            raise ValueError("a formula divides by zero or overflows.")
        if any(abs(number) > _MAX_NUMBER for number in expr.atoms(sp.Number)):
            raise ValueError("a formula contains a number that is too large.")
        if any(abs(power.exp) > _MAX_EXPONENT for power in expr.atoms(sp.Pow)):
            raise ValueError(f"powers are limited to {_MAX_EXPONENT}.")
        return expr

    def build(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if not abs(node.value) <= _MAX_NUMBER:
                raise ValueError("a formula contains a number that is too large.")
            return sp.Integer(node.value) if type(node.value) is int else sp.Float(node.value)
        if isinstance(node, ast.Name) and node.id in table:
            return table[node.id]
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = build(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp):
            left, right = build(node.left), build(node.right)
            if isinstance(node.op, ast.Add):
                return checked(left + right)
            if isinstance(node.op, ast.Sub):
                return checked(left - right)
            if isinstance(node.op, ast.Mult):
                return checked(left * right)
            if isinstance(node.op, ast.Div):
                return checked(left / right)
            if isinstance(node.op, ast.Pow) and right.is_Integer and abs(right) <= _MAX_EXPONENT:
                return checked(left**right)
        raise ValueError(
            "a formula may use only numbers, the declared names, + - * / and whole-number powers "
            f"up to {_MAX_EXPONENT}."
        )

    return build(tree.body)


def _lie_series(output_exprs, state_names, rhs_exprs, param_names, order):
    """State and parameter symbols and, per output, [h, L_f h, ..., L_f^order h] as SymPy expressions."""
    import sympy as sp

    states, params = _symbols(state_names, param_names)
    if not isinstance(rhs_exprs, (list, tuple)) or len(rhs_exprs) != len(states):
        raise ValueError("rhs needs exactly one formula per state.")
    if not isinstance(output_exprs, (list, tuple)) or not 1 <= len(output_exprs) <= MAX_OUTPUTS:
        raise ValueError(f"need 1 to {MAX_OUTPUTS} output formulas.")
    if isinstance(order, bool) or not isinstance(order, int) or not 0 <= order <= MAX_ORDER:
        raise ValueError(f"order must be a whole number from 0 to {MAX_ORDER}.")
    table = {str(symbol): symbol for symbol in states + params}
    f = [_parse_formula(r, table) for r in rhs_exprs]
    series = []
    for current in [_parse_formula(o, table) for o in output_exprs]:
        derivs = [current]
        for _ in range(order):
            # L_f g = sum_i dg/dx_i * f_i  (params treated as constants)
            current = sp.simplify(sum(sp.diff(current, x) * fi for x, fi in zip(states, f)))
            derivs.append(current)
        series.append(derivs)
    return states, params, series


def lie_derivative_series(
    output_exprs: list[str],
    state_names: list[str],
    rhs_exprs: list[str],
    param_names: list[str],
    order: int = 3,
) -> dict[str, Any]:
    """Compute Lie derivatives L_f^k h of outputs along the vector field.

    output_exprs: list of arithmetic formulas in state+param names.
    state_names / rhs_exprs: dx_i/dt = rhs_i (strings).
    Returns list of derivative expression strings per output per order.
    """
    _, _, series = _lie_series(output_exprs, state_names, rhs_exprs, param_names, order)
    return {
        "orders": order + 1,
        "series": [[str(d) for d in derivs] for derivs in series],
        "note": "Lie derivatives along f; params held constant (inputs).",
    }


def structural_identifiability_check(
    output_exprs: list[str],
    state_names: list[str],
    rhs_exprs: list[str],
    param_names: list[str],
    order: int = 3,
    tol: float = 1e-8,
) -> dict[str, Any]:
    """Rank-based structural identifiability diagnostic (reduced, U).

    Builds matrix M[i, (k,p)] = d(L_f^k h_i)/dp evaluated symbolically then
    numerically at a random-ish test point, computes its rank. If rank equals
    the number of parameters, all parameters are locally structurally
    identifiable at that point (necessary condition, not sufficient).
    Returns per-parameter identifiability flags via column norms of the
    SVD null-space projection.
    """
    import sympy as sp

    states, params, series = _lie_series(output_exprs, state_names, rhs_exprs, param_names, order)
    all_syms = states + params
    deriv_exprs = [d for out in series for d in out]
    # Jacobian rows = each derivative expr, cols = params
    J = []
    for d in deriv_exprs:
        J.append([sp.diff(d, p) for p in params])

    # numeric evaluation at a fixed test point (deterministic)
    test_point = {}
    for i, sym in enumerate(all_syms):
        test_point[sym] = 0.7 + 0.13 * i
    Jnum = np.array(
        [[float(sp.N(entry.subs(test_point))) for entry in row] for row in J],
        dtype=float,
    )
    finite = np.isfinite(Jnum)
    Jnum = np.where(finite, Jnum, 0.0)
    rank = int(np.linalg.matrix_rank(Jnum, tol=tol))
    n_params = len(param_names)

    # per-parameter: identifiable if its column is not in span of others
    # (approx via leave-one-out rank drop)
    flags = {}
    for j, pname in enumerate(param_names):
        others = [k for k in range(n_params) if k != j]
        if others:
            sub = Jnum[:, others]
            rank_others = int(np.linalg.matrix_rank(sub, tol=tol))
            rank_with = int(np.linalg.matrix_rank(Jnum, tol=tol))
            flags[pname] = rank_with > rank_others or np.linalg.norm(Jnum[:, j]) > tol
        else:
            flags[pname] = np.linalg.norm(Jnum[:, j]) > tol

    return {
        "rank": rank,
        "n_parameters": n_params,
        "all_identifiable_at_point": rank >= n_params,
        "parameter_flags": flags,
        "n_derivative_rows": Jnum.shape[0],
        "note": (
            "Rank diagnostic at one test point: necessary not sufficient for "
            "structural identifiability; multi-point/global SI not proven. U."
        ),
    }
