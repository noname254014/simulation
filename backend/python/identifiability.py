"""MOD-IDENT: practical/structural identifiability diagnostics (§15, reduced).

For a parametric model y(t; theta), builds the sensitivity matrix
S_ij = dy_i/dtheta_j numerically and reports:
- parameter identifiability via singular values / correlation of columns
- which parameters are (nearly) unidentifiable given the observed outputs

This is a local sensitivity diagnostic, NOT a proof of structural
identifiability (which requires differential-algebra analysis). U.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence


def sensitivity_matrix(
    model: Callable[[Sequence[float]], Sequence[float]],
    theta: Sequence[float],
    rel_step: float = 1e-4,
) -> list[list[float]]:
    """Numerical Jacobian dy/dtheta via central differences.

    model(theta) -> vector of outputs (e.g., time series flattened).
    Returns S with shape (n_outputs x n_params).
    """
    theta = [float(t) for t in theta]
    n_out = len(model(theta))
    S = [[0.0] * len(theta) for _ in range(n_out)]
    for j, t in enumerate(theta):
        h = rel_step * max(abs(t), 1e-6)
        tp = theta[:]
        tm = theta[:]
        tp[j] = t + h
        tm[j] = t - h
        yp = model(tp)
        ym = model(tm)
        for i in range(n_out):
            S[i][j] = (yp[i] - ym[i]) / (2 * h)
    return S


def _svd_2x2(A: list[list[float]]) -> tuple[float, float]:
    """Singular values of a small matrix via eigen of A^T A (Jacobi, 2x2/3x3 ok)."""
    # compute A^T A
    n = len(A[0]) if A else 0
    AtA = [[sum(A[k][i] * A[k][j] for k in range(len(A))) for j in range(n)] for i in range(n)]
    # power iteration for largest eigenvalue
    def matvec(M, v):
        return [sum(M[i][j] * v[j] for j in range(n)) for i in range(n)]

    v = [1.0 / math.sqrt(n)] * n
    for _ in range(200):
        w = matvec(AtA, v)
        norm = math.sqrt(sum(x * x for x in w)) or 1.0
        v = [x / norm for x in w]
    lam_max = sum(v[i] * matvec(AtA, v)[i] for i in range(n))
    return math.sqrt(max(lam_max, 0.0)), lam_max


def identifiability_report(
    model: Callable[[Sequence[float]], Sequence[float]],
    theta: Sequence[float],
    param_names: Sequence[str] | None = None,
    rel_step: float = 1e-4,
) -> dict[str, Any]:
    """Diagnose which parameters the outputs can identify.

    Uses column norms of the sensitivity matrix: a parameter whose output
    sensitivity is ~0 across all observations is practically unidentifiable.
    Also reports the sensitivity correlation matrix to flag compensating
    (structurally ambiguous) parameter pairs.
    """
    theta = [float(t) for t in theta]
    names = list(param_names) if param_names else [f"theta_{i}" for i in range(len(theta))]
    if len(names) != len(theta):
        raise ValueError("param_names length mismatch")
    S = sensitivity_matrix(model, theta, rel_step)
    n_out = len(S)
    n_par = len(theta)
    col_norms = [
        math.sqrt(sum(S[i][j] ** 2 for i in range(n_out))) for j in range(n_par)
    ]
    max_norm = max(col_norms) if col_norms else 0.0
    scale = max_norm if max_norm > 0 else 1.0
    # correlation between parameter sensitivity columns
    corr: dict[str, float] = {}
    for a in range(n_par):
        for b in range(a + 1, n_par):
            num = sum(S[i][a] * S[i][b] for i in range(n_out))
            den = math.sqrt(
                sum(S[i][a] ** 2 for i in range(n_out))
                * sum(S[i][b] ** 2 for i in range(n_out))
            )
            if den > 0:
                corr[f"{names[a]}~{names[b]}"] = num / den
    per_param = [
        {
            "name": names[j],
            "sensitivity_norm": col_norms[j],
            "relative_norm": col_norms[j] / scale,
            "practically_identifiable": col_norms[j] / scale > 1e-3,
        }
        for j in range(n_par)
    ]
    return {
        "n_outputs": n_out,
        "n_params": n_par,
        "parameters": per_param,
        "high_correlation_pairs": {
            k: v for k, v in corr.items() if abs(v) > 0.95
        },
        "note": (
            "Local finite-difference sensitivity diagnostic only; NOT a "
            "structural identifiability proof (needs DAISY/observability "
            "analysis for that). U."
        ),
    }
