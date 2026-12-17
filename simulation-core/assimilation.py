"""MOD-ASSIMILATION: data fusion, Kalman / ensemble Kalman filters and filter consistency (DOC-02 sections 12.6, 14.9.3).

Layers (pure python; scipy only for the chi-square quantiles of ``nis_window_check``):

* ``enkf_update`` / ``enkf_run`` -- the original perturbed-observation EnKF used by ``analysis.py`` (unchanged; no
  inflation and no localization).
* ``inverse_variance_fusion`` / ``covariance_fusion`` -- section 12.6 data fusion (example: 0.30 +/- 0.10 and 0.36 +/- 0.05
  give 0.3480 +/- 0.0447).
* ``kalman_filter`` / ``scalar_kalman_filter`` -- linear Kalman filter (Joseph form) returning gains, posterior moments,
  innovations nu_k, innovation covariances S_k and NIS_k (example: K = 0.8016, 0.4570, 0.3320, 0.2711).
* ``nis_window_check`` -- sum NIS_j ~ chi2_{mN}, two-sided window (m = 2, N = 10 -> [9.591, 34.170]); above = over-confident.
* ``inflate_ensemble``, ``gaspari_cohn``, ``localization_matrix``, ``enkf_update_localized`` -- the inflation and Schur-product
  localization that section 12.6 requires for an EnKF with a small ensemble.
* ``least_squares_slope`` / ``structural_bias`` -- Kennedy-O'Hagan: ignoring the discrepancy delta(x) biases theta.

Original EnKF description (reduced, U):

Perturbed-observation EnKF for a linear Gaussian state-space model:
    x_{k+1} = F x_k + w,   w ~ N(0, Q)
    y_k     = H x_k + v,   v ~ N(0, R)

Used for toy data-assimilation demos (e.g., nudging a flood depth or traffic
count series toward noisy observations). ``enkf_update`` / ``enkf_run`` implement neither covariance inflation nor
localization; use ``enkf_update_localized`` for those.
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


# =============================================================================================================
# DOC-02 section 12.6: data fusion, Kalman filter, NIS, inflation/localization, model discrepancy
# =============================================================================================================
Matrix = list[list[float]]


def _identity(n: int) -> Matrix:
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def _mm(a: Matrix, b: Matrix) -> Matrix:
    if not a or len(a[0]) != len(b):
        raise ValueError("matrix dimensions do not match.")
    cols = list(zip(*b))
    return [[math.fsum(x * y for x, y in zip(row, col)) for col in cols] for row in a]


def _tr(a: Matrix) -> Matrix:
    return [list(col) for col in zip(*a)]


def _add(a: Matrix, b: Matrix, sign: float = 1.0) -> Matrix:
    if len(a) != len(b) or any(len(r) != len(q) for r, q in zip(a, b)):
        raise ValueError("matrix dimensions do not match.")
    return [[x + sign * y for x, y in zip(r, q)] for r, q in zip(a, b)]


def _inv(a: Matrix) -> Matrix:
    return _solve(a, _identity(len(a)))


def _check_cov(name: str, m: Matrix, n: int, *, psd_tol: float = 1e-12) -> None:
    if len(m) != n or any(len(r) != n for r in m):
        raise ValueError(f"{name} must be {n} x {n}.")
    if any(not math.isfinite(v) for r in m for v in r):
        raise ValueError(f"{name} contains non-finite values.")
    if any(abs(m[i][j] - m[j][i]) > 1e-9 * max(1.0, abs(m[i][j])) for i in range(n) for j in range(i)):
        raise ValueError(f"{name} must be symmetric.")
    if any(m[i][i] < -psd_tol for i in range(n)):
        raise ValueError(f"{name} has a negative variance.")


def inverse_variance_fusion(values: list[float], sigmas: list[float]) -> dict[str, Any]:
    """x_hat = sum w_i x_i / sum w_i with w_i = sigma_i^-2, sigma_hat^2 = 1 / sum w_i (independent, unbiased sources)."""
    if not values or len(values) != len(sigmas):
        raise ValueError("need aligned, non-empty values and sigmas.")
    if any(not (s > 0.0 and math.isfinite(s)) for s in sigmas) or any(not math.isfinite(v) for v in values):
        raise ValueError("sigmas must be positive and finite; values finite.")
    w = [1.0 / (s * s) for s in sigmas]
    total = math.fsum(w)
    return {
        "estimate": math.fsum(wi * v for wi, v in zip(w, values)) / total,
        "sigma": math.sqrt(1.0 / total),
        "weights_normalised": [wi / total for wi in w],
    }


def covariance_fusion(values: list[float], covariance: Matrix) -> dict[str, Any]:
    """Correlated errors: x_hat = (1' S^-1 1)^-1 1' S^-1 x, var = (1' S^-1 1)^-1 (S symmetric positive definite)."""
    n = len(values)
    if n == 0:
        raise ValueError("need at least one value.")
    _check_cov("covariance", covariance, n)
    inv = _inv(covariance)
    ones_inv = [math.fsum(inv[i][j] for j in range(n)) for i in range(n)]  # S^-1 1 (symmetric)
    denom = math.fsum(ones_inv)
    if not denom > 0.0:
        raise ValueError("covariance is not positive definite.")
    weights = [w / denom for w in ones_inv]
    return {"estimate": math.fsum(w * v for w, v in zip(weights, values)), "sigma": math.sqrt(1.0 / denom),
            "weights": weights}


def kalman_filter(
    F: Matrix,
    H: Matrix,
    Q: Matrix,
    R: Matrix,
    x0: list[float],
    P0: Matrix,
    observations: list[list[float] | None],
) -> dict[str, Any]:
    """Linear Kalman filter: P- = F P F' + Q;  S = H P- H' + R;  K = P- H' S^-1;  x = x- + K nu;  P = Joseph form.

    ``x0, P0`` are the moments *before* the first prediction (the document's x_0, P_0).  A ``None`` observation skips the
    update (prediction only).  ``nis[k] = nu' S^-1 nu`` is chi2_m distributed when the filter is consistent (section 14.9.3).
    """
    n = len(x0)
    if n == 0 or len(F) != n or any(len(r) != n for r in F):
        raise ValueError("F must be n x n for an n-dimensional state.")
    m = len(H)
    if m == 0 or any(len(r) != n for r in H):
        raise ValueError("H must be m x n.")
    _check_cov("Q", Q, n)
    _check_cov("R", R, m)
    _check_cov("P0", P0, n)
    x = [[v] for v in x0]
    P = [r[:] for r in P0]
    out: dict[str, list[Any]] = {k: [] for k in ("x", "P", "P_pred", "K", "nu", "S", "nis")}
    for z in observations:
        x = _mm(F, x)
        Pp = _add(_mm(_mm(F, P), _tr(F)), Q)
        out["P_pred"].append(Pp)
        if z is None:
            P = Pp
            for key in ("K", "nu", "S", "nis"):
                out[key].append(None)
        else:
            if len(z) != m or any(not math.isfinite(v) for v in z):
                raise ValueError("each observation must be a finite vector of length m (or None).")
            S = _add(_mm(_mm(H, Pp), _tr(H)), R)
            S_inv = _inv(S)
            K = _mm(_mm(Pp, _tr(H)), S_inv)
            nu = _add([[v] for v in z], _mm(H, x), -1.0)
            x = _add(x, _mm(K, nu))
            ikh = _add(_identity(n), _mm(K, H), -1.0)
            P = _add(_mm(_mm(ikh, Pp), _tr(ikh)), _mm(_mm(K, R), _tr(K)))  # Joseph form: symmetric, PSD-preserving
            out["K"].append(K)
            out["nu"].append([r[0] for r in nu])
            out["S"].append(S)
            out["nis"].append(_mm(_mm(_tr(nu), S_inv), nu)[0][0])
        out["x"].append([r[0] for r in x])
        out["P"].append([r[:] for r in P])
    return out


def scalar_kalman_filter(z: list[float], x0: float, P0: float, Q: float, R: float) -> dict[str, Any]:
    """Scalar baseline of section 12.6 (F = H = 1) in the document's notation: K_k, x_k, P_k, innovations and NIS."""
    res = kalman_filter([[1.0]], [[1.0]], [[Q]], [[R]], [x0], [[P0]], [[v] for v in z])
    return {
        "K": [k[0][0] for k in res["K"]],
        "x": [v[0] for v in res["x"]],
        "P": [p[0][0] for p in res["P"]],
        "P_pred": [p[0][0] for p in res["P_pred"]],
        "nu": [v[0] for v in res["nu"]],
        "S": [s[0][0] for s in res["S"]],
        "nis": res["nis"],
    }


def nis_window_check(nis_values: list[float], m: int, confidence: float = 0.95) -> dict[str, Any]:
    """Window test of section 14.9.3: sum_{j=1}^{N} NIS_j ~ chi2_{mN} for a consistent filter; two-sided bounds.

    Above the upper bound: over-confident (R or Q too small / wrong model); below the lower bound: over-cautious.
    """
    from scipy.stats import chi2

    if not nis_values or m < 1 or not (0.0 < confidence < 1.0):
        raise ValueError("need NIS values, m >= 1 and 0 < confidence < 1.")
    if any(v < 0.0 or not math.isfinite(v) for v in nis_values):
        raise ValueError("NIS values must be finite and non-negative.")
    dof = m * len(nis_values)
    tail = 0.5 * (1.0 - confidence)
    lo, hi = float(chi2.ppf(tail, dof)), float(chi2.ppf(1.0 - tail, dof))
    total = math.fsum(nis_values)
    verdict = "overconfident" if total > hi else ("overcautious" if total < lo else "consistent")
    return {"sum": total, "dof": dof, "lower": lo, "upper": hi, "verdict": verdict, "consistent": verdict == "consistent"}


def inflate_ensemble(ensemble: list[list[float]], factor: float) -> list[list[float]]:
    """Multiplicative inflation x_j <- mean + factor (x_j - mean) (factor >= 1 counters the under-dispersion of small ensembles)."""
    if not ensemble or factor < 1.0 or not math.isfinite(factor):
        raise ValueError("need a non-empty ensemble and a finite factor >= 1.")
    n = len(ensemble)
    mean = [math.fsum(e[i] for e in ensemble) / n for i in range(len(ensemble[0]))]
    return [[mean[i] + factor * (e[i] - mean[i]) for i in range(len(mean))] for e in ensemble]


def gaspari_cohn(distance: float, half_width: float) -> float:
    """Gaspari-Cohn (1999) compactly supported correlation: 1 at 0, 0 beyond 2 * half_width, C^2 in between."""
    if half_width <= 0.0 or distance < 0.0:
        raise ValueError("need half_width > 0 and distance >= 0.")
    r = distance / half_width
    if r >= 2.0:
        return 0.0
    if r <= 1.0:
        return -0.25 * r**5 + 0.5 * r**4 + 0.625 * r**3 - (5.0 / 3.0) * r**2 + 1.0
    return r**5 / 12.0 - 0.5 * r**4 + 0.625 * r**3 + (5.0 / 3.0) * r**2 - 5.0 * r + 4.0 - (2.0 / 3.0) / r


def localization_matrix(state_coords: list[float], obs_coords: list[float], half_width: float) -> Matrix:
    """Taper rho[i][r] = GC(|x_i - y_r|, c) between state variable i and observation r (1-D coordinates, same units)."""
    return [[gaspari_cohn(abs(xi - yr), half_width) for yr in obs_coords] for xi in state_coords]


def enkf_update_localized(
    ensemble: list[list[float]],
    observations: list[float],
    H: Matrix,
    R: Matrix,
    rng: random.Random,
    *,
    inflation: float = 1.0,
    loc_xy: Matrix | None = None,
    loc_yy: Matrix | None = None,
) -> list[list[float]]:
    """Perturbed-observation EnKF analysis with inflation and Schur-product localization.

    K = (rho_xy o P_f H') (rho_yy o H P_f H' + R)^-1, ``inflation`` applied to the forecast ensemble first.  With
    ``loc_*`` = None and ``inflation`` = 1 this is the plain EnKF update (the same covariances as ``enkf_update``).
    """
    n_ens, n_state, n_obs = len(ensemble), len(ensemble[0]), len(observations)
    if n_ens < 2:
        raise ValueError("need at least two members.")
    if len(H) != n_obs or any(len(r) != n_state for r in H) or len(R) != n_obs:
        raise ValueError("inconsistent H / R / observation dimensions.")
    for name, mat, shape in (("loc_xy", loc_xy, (n_state, n_obs)), ("loc_yy", loc_yy, (n_obs, n_obs))):
        if mat is not None and (len(mat) != shape[0] or any(len(r) != shape[1] for r in mat)):
            raise ValueError(f"{name} must be {shape[0]} x {shape[1]}.")
    ens = inflate_ensemble(ensemble, inflation) if inflation != 1.0 else [list(e) for e in ensemble]
    mean = [math.fsum(e[i] for e in ens) / n_ens for i in range(n_state)]
    anom = [[e[i] - mean[i] for i in range(n_state)] for e in ens]
    dY = [[math.fsum(H[r][c] * a[c] for c in range(n_state)) for r in range(n_obs)] for a in anom]
    pxy = [[math.fsum(anom[j][i] * dY[j][r] for j in range(n_ens)) / (n_ens - 1) for r in range(n_obs)] for i in range(n_state)]
    pyy = [[math.fsum(dY[j][r] * dY[j][s] for j in range(n_ens)) / (n_ens - 1) for s in range(n_obs)] for r in range(n_obs)]
    if loc_xy is not None:
        pxy = [[pxy[i][r] * loc_xy[i][r] for r in range(n_obs)] for i in range(n_state)]
    if loc_yy is not None:
        pyy = [[pyy[r][s] * loc_yy[r][s] for s in range(n_obs)] for r in range(n_obs)]
    pyy = [[pyy[r][s] + R[r][s] for s in range(n_obs)] for r in range(n_obs)]
    kt = _solve(pyy, _tr(pxy))
    gain = _tr(kt)  # n_state x n_obs
    out = []
    for member in ens:
        pert = [obs + rng.gauss(0.0, math.sqrt(max(R[r][r], 0.0))) for r, obs in enumerate(observations)]
        innov = [pert[r] - math.fsum(H[r][c] * member[c] for c in range(n_state)) for r in range(n_obs)]
        out.append([member[i] + math.fsum(gain[i][r] * innov[r] for r in range(n_obs)) for i in range(n_state)])
    return out


def least_squares_slope(x: list[float], y: list[float]) -> float:
    """theta_hat = sum x y / sum x^2 for the model y = theta x (regression through the origin)."""
    if not x or len(x) != len(y) or math.fsum(v * v for v in x) == 0.0:
        raise ValueError("need aligned non-trivial data.")
    return math.fsum(a * b for a, b in zip(x, y)) / math.fsum(a * a for a in x)


def structural_bias(x: list[float], delta: list[float], theta_true: float, noise: list[float] | None = None) -> dict[str, Any]:
    """Kennedy-O'Hagan: data y = theta* x + delta(x) + eps fitted with eta = theta x (delta ignored).

    Noise-free, theta_hat - theta* = sum x delta / sum x^2 exactly (the discrepancy leaks into the parameter); the LS residuals
    r = y - theta_hat x satisfy sum x r = 0 yet keep the structure of delta.
    """
    eps = [0.0] * len(x) if noise is None else list(noise)
    if len(delta) != len(x) or len(eps) != len(x):
        raise ValueError("x, delta and noise must have equal length.")
    y = [theta_true * a + d + e for a, d, e in zip(x, delta, eps)]
    theta_hat = least_squares_slope(x, y)
    return {"theta_hat": theta_hat, "bias": theta_hat - theta_true, "relative_bias": theta_hat / theta_true - 1.0,
            "residuals": [b - theta_hat * a for a, b in zip(x, y)]}
