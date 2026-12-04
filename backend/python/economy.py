"""ECO sector pack lite — economy via input-output (doc 20 §7, reduced).

- ``io_diim``: Leontief demand-pull inverse A* = (I - A)^-1 with spectral
  radius check rho(A*) < 1 (INV-19); output response x = A* d
- ``unoperability``: sector service level q_s in [0,1] and effective
  output multiplier 1 - q_s (doc 20 §1.2: ECO phi = 1 - q_s)
- ``shock_propagation``: combine hazard/service shock on final demand with
  the IO multiplier

All coefficients synthetic U; no calibration to Hanoi IO tables.
"""

from __future__ import annotations

import math
from typing import Any


def spectral_radius(matrix: list[list[float]]) -> float:
    """Perron root via power iteration (dominant eigenvalue magnitude)."""
    n = len(matrix)
    v = [1.0 / math.sqrt(n)] * n
    lam = 0.0
    for _ in range(200):
        w = [sum(matrix[i][j] * v[j] for j in range(n)) for i in range(n)]
        norm = math.sqrt(sum(x * x for x in w))
        if norm == 0.0:
            return 0.0
        v = [x / norm for x in w]
        lam_new = sum(v[i] * sum(matrix[i][j] * v[j] for j in range(n))
                      for i in range(n))
        if abs(lam_new - lam) < 1e-12:
            lam = lam_new
            break
        lam = lam_new
    return abs(lam)


def io_diim(
    a_coeff: list[list[float]],
    final_demand: list[float],
) -> dict[str, Any]:
    """Leontief inverse demand-pull: x = (I-A)^-1 d.

    Validates rho(A) < 1 (Hawkins-Simon / INV-19 stability). Solves by
    Gaussian elimination; A must be square n x n.
    """
    n = len(a_coeff)
    if n == 0 or any(len(r) != n for r in a_coeff):
        raise ValueError("A must be a non-empty square matrix.")
    if len(final_demand) != n:
        raise ValueError("final_demand length must equal matrix size.")

    rho = spectral_radius(a_coeff)
    if rho >= 1.0:
        return {
            "stable": False,
            "spectral_radius": rho,
            "note": "INV-19 violated: rho(A) >= 1, no meaningful inverse.",
        }

    # Solve (I - A) x = d by Gauss elimination with partial pivoting.
    m = [[ (1.0 if i == j else 0.0) - a_coeff[i][j] for j in range(n)]
         + [final_demand[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[piv][col]) < 1e-14:
            return {"stable": False, "spectral_radius": rho,
                    "note": "singular (I-A); check coefficients."}
        m[col], m[piv] = m[piv], m[col]
        for r in range(col + 1, n):
            f = m[r][col] / m[col][col]
            for c in range(col, n + 1):
                m[r][c] -= f * m[col][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return {"stable": True, "spectral_radius": rho,
            "output": x, "final_demand": list(final_demand),
            "note": "Leontief inverse solution; coefficients U."}


def unoperability(
    sector_ids: list[str],
    service_level: dict[str, float],
) -> dict[str, Any]:
    """q_s un-operability per sector; phi_ECO = 1 - q_s (doc 20 §1.2)."""
    rows = []
    for sid in sector_ids:
        phi = float(service_level.get(sid, 1.0))
        if not 0.0 <= phi <= 1.0:
            raise ValueError(f"service_level[{sid}] must be in [0,1].")
        q = 1.0 - phi
        rows.append({"sector": sid, "q_unoperability": q,
                     "service_level": phi})
    return {"sectors": rows,
            "mean_q": sum(r["q_unoperability"] for r in rows) / max(len(rows), 1)}


def shock_propagation(
    a_coeff: list[list[float]],
    baseline_demand: list[float],
    shocked_demand: list[float],
) -> dict[str, Any]:
    """Compare IO output under baseline vs shocked final demand."""
    base = io_diim(a_coeff, baseline_demand)
    shock = io_diim(a_coeff, shocked_demand)
    if not base["stable"] or not shock["stable"]:
        return {"stable": False,
                "note": "IO system unstable; cannot propagate shock."}
    losses = [max(0.0, b - s) for b, s in zip(base["output"], shock["output"])]
    return {"stable": True,
            "baseline_output": base["output"],
            "shocked_output": shock["output"],
            "output_loss": losses,
            "total_loss": sum(losses),
            "spectral_radius": base["spectral_radius"],
            "note": "Demand-pull IO propagation; coefficients U."}
