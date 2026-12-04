"""MOD-ASSIMILATION: ensemble Kalman filter (EnKF) lite (§12, reduced).

Perturbed-observation EnKF for a linear Gaussian state-space model:
    x_{k+1} = F x_k + w,   w ~ N(0, Q)
    y_k     = H x_k + v,   v ~ N(0, R)

Used for toy data-assimilation demos (e.g., nudging a flood depth or traffic
count series toward noisy observations). Synthetic/U — covariance inflation
and localization are not implemented.
"""

from __future__ import annotations

import math
import random
from typing import Any


def _matvec(F: list[list[float]], x: list[float]) -> list[float]:
    return [sum(F[i][j] * x[j] for j in range(len(x))) for i in range(len(F))]


def enkf_update(
    ensemble: list[list[float]],
    observations: list[float],
    H: list[list[float]],
    R: list[list[float]],
    rng: random.Random,
) -> list[list[float]]:
    """One perturbed-observation EnKF analysis step."""
    n_ens = len(ensemble)
    n_state = len(ensemble[0])
    n_obs = len(observations)
    # forecast mean
    mean = [sum(e[i] for e in ensemble) / n_ens for i in range(n_state)]
    # anomalies
    A = [[e[i] - mean[i] for i in range(n_state)] for e in ensemble]
    # observation-space anomalies: dY_j = H * A_j
    dY = [[sum(H[r][c] * A[j][c] for c in range(n_state)) for r in range(n_obs)] for j in range(n_ens)]
    # covariances
    # P_xy = (1/(N-1)) sum_j A_j dY_j^T  -> n_state x n_obs
    Pxy = [[sum(A[j][i] * dY[j][r] for j in range(n_ens)) / (n_ens - 1) for r in range(n_obs)] for i in range(n_state)]
    # P_yy = (1/(N-1)) sum_j dY_j dY_j^T + R
    Pyy = [
        [
            sum(dY[j][r] * dY[j][s] for j in range(n_ens)) / (n_ens - 1)
            + (R[r][s] if r == s else 0.0)
            for s in range(n_obs)
        ]
        for r in range(n_obs)
    ]
    # K = Pxy @ inv(Pyy). Pyy symmetric => K^T = inv(Pyy) @ Pxy^T.
    pxy_t = [[Pxy[i][r] for i in range(n_state)] for r in range(n_obs)]
    kt = _solve(Pyy, pxy_t)  # n_obs x n_state = K^T
    K = [[kt[r][i] for r in range(n_obs)] for i in range(n_state)]  # n_state x n_obs
    new_ensemble = []
    for j in range(n_ens):
        pert = [obs + rng.gauss(0.0, math.sqrt(max(R[r][r], 0.0))) for r, obs in enumerate(observations)]
        # innovation in obs space
        hx = [sum(H[r][c] * ensemble[j][c] for c in range(n_state)) for r in range(n_obs)]
        innov = [pert[r] - hx[r] for r in range(n_obs)]
        # K is n_state x n_obs
        delta = [sum(K[i][r] * innov[r] for r in range(n_obs)) for i in range(n_state)]
        new_ensemble.append([ensemble[j][i] + delta[i] for i in range(n_state)])
    return new_ensemble


def _solve(A: list[list[float]], B: list[list[float]]) -> list[list[float]]:
    """Solve A X = B for X (A square n x n, B n x m) via Gauss-Jordan."""
    n = len(A)
    m = len(B[0]) if B else 0
    M = [row[:] + B[i][:] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            raise ValueError("singular matrix in EnKF solve")
        M[col], M[piv] = M[piv], M[col]
        pv = M[col][col]
        M[col] = [v / pv for v in M[col]]
        for r in range(n):
            if r != col and abs(M[r][col]) > 0:
                f = M[r][col]
                M[r] = [a - f * b for a, b in zip(M[r], M[col])]
    return [row[n:] for row in M]


def enkf_run(
    F: list[list[float]],
    H: list[list[float]],
    Q: list[list[float]],
    R: list[list[float]],
    x0_mean: list[float],
    x0_cov_diag: list[float],
    observations: list[list[float]],
    n_ensemble: int = 50,
    seed: int = 0,
) -> dict[str, Any]:
    """Run EnKF over a sequence of observation vectors.

    Returns filtered mean trajectory and spread diagnostics.
    """
    rng = random.Random(seed)
    n_state = len(x0_mean)
    # Cholesky-free sampling: independent normals scaled by sqrt(diag)
    ensemble = [
        [x0_mean[i] + rng.gauss(0.0, math.sqrt(max(x0_cov_diag[i], 0.0))) for i in range(n_state)]
        for _ in range(n_ensemble)
    ]
    means: list[list[float]] = []
    spreads: list[float] = []
    for obs in observations:
        # forecast step: propagate each member
        forecast = [_matvec(F, e) for e in ensemble]
        # add process noise Q (diagonal approx)
        q_std = [math.sqrt(max(Q[i][i], 0.0)) for i in range(n_state)]
        forecast = [
            [v + rng.gauss(0.0, q_std[i]) for i, v in enumerate(e)] for e in forecast
        ]
        ensemble = enkf_update(forecast, obs, H, R, rng)
        mean = [sum(e[i] for e in ensemble) / n_ensemble for i in range(n_state)]
        means.append(mean)
        var = sum((e[i] - mean[i]) ** 2 for e in ensemble for i in range(n_state)) / (
            n_ensemble * n_state
        )
        spreads.append(math.sqrt(max(var, 0.0)))
    return {
        "filtered_means": means,
        "spread_rms": spreads,
        "n_ensemble": n_ensemble,
        "n_steps": len(observations),
        "note": "Perturbed-obs EnKF, diagonal Q/R only; no inflation/localization. U.",
    }
