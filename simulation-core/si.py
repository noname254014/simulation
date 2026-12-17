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

from typing import Any

import numpy as np


def _state_vars(state_names: list[str]):
    import sympy as sp

    return sp.symbols(" ".join(state_names)) if len(state_names) > 1 else sp.symbols(state_names[0])


def lie_derivative_series(
    output_exprs: list[str],
    state_names: list[str],
    rhs_exprs: list[str],
    param_names: list[str],
    order: int = 3,
) -> dict[str, Any]:
    """Compute Lie derivatives L_f^k h of outputs along the vector field.

    output_exprs: list of sympy-parseable strings in state+param symbols.
    state_names / rhs_exprs: dx_i/dt = rhs_i (strings).
    Returns list of derivative expression strings per output per order.
    """
    import sympy as sp

    states = _state_vars(state_names)
    if not isinstance(states, (list, tuple)):
        states = [states]
    params = sp.symbols(" ".join(param_names)) if len(param_names) > 1 else sp.symbols(param_names[0])
    if not isinstance(params, (list, tuple)):
        params = [params]
    all_syms = list(states) + list(params)

    def parse(s: str):
        return sp.sympify(s, locals={str(sym): sym for sym in all_syms})

    f = [parse(r) for r in rhs_exprs]
    h = [parse(o) for o in output_exprs]

    series = []
    for out in h:
        derivs = [out]
        cur = out
        for _ in range(order):
            # L_f g = sum_i df/dx_i * f_i  (params treated as constants)
            cur = sum(sp.diff(cur, x) * fi for x, fi in zip(states, f))
            cur = sp.simplify(cur)
            derivs.append(cur)
        series.append([str(d) for d in derivs])
    return {
        "orders": order + 1,
        "series": series,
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

    series = lie_derivative_series(
        output_exprs, state_names, rhs_exprs, param_names, order=order
    )["series"]
    states = _state_vars(state_names)
    if not isinstance(states, (list, tuple)):
        states = [states]
    params = sp.symbols(" ".join(param_names)) if len(param_names) > 1 else sp.symbols(param_names[0])
    if not isinstance(params, (list, tuple)):
        params = [params]
    all_syms = list(states) + list(params)
    local = {str(sym): sym for sym in all_syms}

    deriv_exprs = [sp.sympify(d, locals=local) for out in series for d in out]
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


# ---------------------------------------------------------------------------------------------------------------
# Additive (B54): corrected per-parameter flags, null-space directions and generic rank over several test points.
# ``structural_identifiability_check`` above sets  flag_j = (rank drops without column j) OR (||column j|| > tol);
# the second term is True for almost every parameter, so for x' = -a b x, y = x both a and b are reported
# "identifiable" although only the product a*b is.  Column j is identifiable iff it is NOT in the span of the other
# columns, i.e. iff every null vector of the Jacobian has a zero j-th component.
# ---------------------------------------------------------------------------------------------------------------
def structural_identifiability_report(
    output_exprs: list[str],
    state_names: list[str],
    rhs_exprs: list[str],
    param_names: list[str],
    order: int = 3,
    tol: float = 1e-8,
    n_points: int = 3,
) -> dict[str, Any]:
    """Rank/null-space diagnostic of the Lie-derivative parameter Jacobian J = d(L_f^k h)/d theta (U, necessary condition).

    The Jacobian is evaluated at ``n_points`` deterministic test points (a single point can sit on a rank-deficient
    set); the generic rank is the maximum over points and the null space is taken at the first point attaining it.
    ``parameter_identifiable[p]`` is False when p has a non-zero component in some null direction
    (||N[p,:]|| > sqrt(tol)); ``unidentifiable_directions`` lists the null vectors (unit norm, signs arbitrary).
    """
    import sympy as sp

    if isinstance(n_points, bool) or not isinstance(n_points, int) or n_points < 1:
        raise ValueError("n_points must be a positive integer.")
    series = lie_derivative_series(output_exprs, state_names, rhs_exprs, param_names, order=order)["series"]
    states = _state_vars(state_names)
    if not isinstance(states, (list, tuple)):
        states = [states]
    params = sp.symbols(" ".join(param_names)) if len(param_names) > 1 else sp.symbols(param_names[0])
    if not isinstance(params, (list, tuple)):
        params = [params]
    all_syms = list(states) + list(params)
    local = {str(sym): sym for sym in all_syms}
    jac_exprs = [[sp.diff(sp.sympify(d, locals=local), p) for p in params] for out in series for d in out]

    best_rank, best_matrix = -1, None
    ranks = []
    for point in range(n_points):
        values = {sym: 0.7 + 0.13 * i + 0.31 * point + 0.017 * point * i * i for i, sym in enumerate(all_syms)}
        mat = np.array([[float(sp.N(e.subs(values))) for e in row] for row in jac_exprs], dtype=float)
        if not np.all(np.isfinite(mat)):
            raise ValueError("non-finite Jacobian entry at a test point; choose other expressions.")
        rank = int(np.linalg.matrix_rank(mat, tol=tol))
        ranks.append(rank)
        if rank > best_rank:
            best_rank, best_matrix = rank, mat
    assert best_matrix is not None
    _, sv, vt = np.linalg.svd(best_matrix)
    n_par = len(param_names)
    null = vt[best_rank:].T if best_rank < n_par else np.zeros((n_par, 0))
    share = np.sqrt((null ** 2).sum(axis=1)) if null.size else np.zeros(n_par)
    flags = {name: bool(share[j] <= np.sqrt(tol)) for j, name in enumerate(param_names)}
    return {
        "rank": best_rank,
        "ranks_per_point": ranks,
        "n_parameters": n_par,
        "all_identifiable_at_point": best_rank >= n_par,
        "parameter_identifiable": flags,
        "null_space_share": {name: float(share[j]) for j, name in enumerate(param_names)},
        "unidentifiable_directions": [
            {name: float(null[j, k]) for j, name in enumerate(param_names)} for k in range(null.shape[1])
        ],
        "singular_values": [float(x) for x in sv],
        "note": "Generic-rank diagnostic over several test points: necessary, not sufficient, for structural identifiability. U.",
    }
