"""MOD-UQ: Monte Carlo / ensemble statistics and sampling designs (DOC-02 sections 12.4 and 12.5).

Why a new module
----------------
``montecarlo.monte_carlo_summary`` (called by ``analysis.py``) uses the *normal* quantile z = 1.96 and silently falls back to
1.96 for an unknown confidence level; for R = 12 runs the doc's example needs t_{0.975,11} = 2.201 (CI [402.09, 418.41], not
[403.0, 417.5]), and R = 1 returns a zero-width interval.  The legacy function is left untouched (its numbers feed ``analysis``;
see PROGRESS decision 23); everything below follows 12.4 / 12.5:

* Student-t intervals, run counts R >= (t s / h)^2 (minimal R with the quantile that belongs to R), Wilson / Wald proportions,
  rule of three, percentile bootstrap, ENSEMBLE with sequential stopping and the UQ_NOT_CONVERGED flag (never for comparisons),
  warm-up truncation (MSER-5) and batch means (>= 20 batches), seeds from ``SeedSequence(master).spawn(R)``.
* Rare events: R ~ (1-p)/(p eps^2), importance sampling with ESS, splitting product.
* Designs: MC / LHS / scrambled Sobol (N = 2^m), RMSE-vs-N study with log-log slopes (TST-CONV-04), Morris (r, p) screening,
  Saltelli-2010 first-order and Jansen total Sobol indices (N (k+2) runs), computation budget, Spearman rank stability (TST-VAL-05).

All results are plain dicts; randomness comes only from explicit seeds (INV-13).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence

import numpy as np
from scipy import stats
from scipy.stats import qmc

Z975 = 1.959963984540054


# --------------------------------------------------------------------------- 12.4 estimation
def t_quantile(conf: float, dof: int) -> float:
    """Two-sided Student-t quantile t_{1-alpha/2, dof} with alpha = 1 - conf (no silent fallback for unusual levels)."""
    if not (0.0 < conf < 1.0):
        raise ValueError("conf must be in (0, 1)")
    if int(dof) != dof or dof < 1:
        raise ValueError("dof must be a positive integer")
    return float(stats.t.ppf(0.5 + conf / 2.0, dof))


def mean_ci(samples: Sequence[float], conf: float = 0.95) -> dict[str, float]:
    """Mean, s, SE = s/sqrt(R) and the Student-t interval of R >= 2 independent *runs* (the statistical unit is a whole run)."""
    y = np.asarray(samples, dtype=float)
    if y.ndim != 1 or y.size < 2 or not np.all(np.isfinite(y)):
        raise ValueError("need R >= 2 finite run results (one value per complete run)")
    r = int(y.size)
    mean, s = float(y.mean()), float(y.std(ddof=1))
    se = s / math.sqrt(r)
    t = t_quantile(conf, r - 1)
    half = t * se
    return {
        "R": r, "mean": mean, "s": s, "se": se, "t": t, "half_width": half, "ci_low": mean - half, "ci_high": mean + half,
        "rel_half_width": half / abs(mean) if mean != 0.0 else math.inf, "conf": conf,
    }


def runs_for_half_width(s: float, h: float, conf: float = 0.95, r_max: int = 10_000_000) -> int:
    """Smallest R >= 2 with R >= (t_{1-alpha/2,R-1} s / h)^2  (h = target half-width, same unit as s)."""
    if not (s >= 0.0 and h > 0.0 and math.isfinite(s) and math.isfinite(h)):
        raise ValueError("need s >= 0 and h > 0")
    r = 2
    while r < r_max:
        if r >= (t_quantile(conf, r - 1) * s / h) ** 2:
            return r
        r += 1
    raise ValueError("R exceeds r_max")


def runs_for_cv(cv: float, rel_half_width: float, conf: float = 0.95) -> int:
    """Runs for a coefficient of variation CV = s / mean and a relative half-width (the CV table of 12.4)."""
    return runs_for_half_width(cv, rel_half_width, conf)


def runs_for_se(s: float, se: float) -> float:
    """R = (s/SE)^2 : halving the standard error costs 4x the runs (12, 144 -> 576 -> 2304 for s = 12)."""
    if not (s >= 0.0 and se > 0.0):
        raise ValueError("need s >= 0 and SE > 0")
    return (s / se) ** 2


def wilson_interval(k: int, n: int, conf: float = 0.95) -> tuple[float, float]:
    """Wilson score interval for a binary outcome (always inside [0, 1]; 0/20 -> [0, 0.1611])."""
    if not (0 <= k <= n and n >= 1):
        raise ValueError("need 0 <= k <= n and n >= 1")
    z = float(stats.norm.ppf(0.5 + conf / 2.0))
    p = k / n
    d = 1.0 + z * z / n
    centre = (p + z * z / (2.0 * n)) / d
    half = z / d * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n))
    return max(0.0, centre - half), min(1.0, centre + half)


def wald_interval(k: int, n: int, conf: float = 0.95) -> dict[str, Any]:
    """The Wald interval, returned only to show why it is NOT used: it can leave [0, 1] (17/20 -> [0.6935, 1.0065])."""
    if not (0 <= k <= n and n >= 1):
        raise ValueError("need 0 <= k <= n and n >= 1")
    z = float(stats.norm.ppf(0.5 + conf / 2.0))
    p = k / n
    h = z * math.sqrt(p * (1.0 - p) / n)
    lo, hi = p - h, p + h
    return {"low": lo, "high": hi, "valid": 0.0 <= lo and hi <= 1.0, "degenerate": h == 0.0}


def rule_of_three(n: int) -> float:
    """Upper 95 % bound 3/n for a probability when 0 events are seen in n runs."""
    if n < 1:
        raise ValueError("n must be >= 1")
    return 3.0 / n


def bootstrap_percentile_ci(
    samples: Sequence[float], stat: Callable[[np.ndarray], float | np.ndarray] = np.median, *, B: int = 10_000, conf: float = 0.95, seed: int = 0
) -> dict[str, float]:
    """Percentile bootstrap of a statistic over runs (B >= 10 000, 12.4; doc: median 411.00, CI [400, 419] with seed 20261021)."""
    y = np.asarray(samples, dtype=float)
    if y.ndim != 1 or y.size < 2 or not np.all(np.isfinite(y)):
        raise ValueError("need >= 2 finite samples")
    if B < 10_000:
        raise ValueError("B >= 10 000 resamples are required for percentile intervals")
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, y.size, size=(B, y.size))
    vals = np.apply_along_axis(stat, 1, y[idx]) if stat is not np.median else np.median(y[idx], axis=1)
    lo, hi = np.percentile(vals, [100 * (1 - conf) / 2, 100 * (0.5 + conf / 2)])
    return {"estimate": float(stat(y)), "ci_low": float(lo), "ci_high": float(hi), "B": B, "conf": conf}


# --------------------------------------------------------------------------- seeds, ensemble
def spawn_seeds(master: int, R: int) -> list[np.random.SeedSequence]:
    """Independent streams for runs 0..R-1 (ADR-019); consecutive integer seeds 1, 2, 3 ... are forbidden for non-splittable RNGs."""
    if R < 1:
        raise ValueError("R must be >= 1")
    return np.random.SeedSequence(int(master)).spawn(int(R))


def ensemble(
    run: Callable[[np.random.SeedSequence], float | Mapping[str, float]],
    master_seed: int,
    *,
    R_min: int = 10,
    R_max: int = 200,
    batch: int = 10,
    eps_rel: float = 0.05,
    alpha: float = 0.05,
    for_comparison: bool = False,
) -> dict[str, Any]:
    """ENSEMBLE (12.4): add ``batch`` replications until max_k hw_k/|mean_k| <= eps_rel (and R >= R_min) or R >= R_max.

    ``run(seed_sequence)`` returns one value or a dict of KPI values.  If R_max is reached without convergence the result carries
    the flag ``UQ_NOT_CONVERGED`` and the interval as measured.  Sequential stopping slightly inflates false positives, so it
    is refused for comparisons (use a fixed, pre-registered R: ``causal.compare``).
    """
    if for_comparison:
        raise ValueError("sequential stopping is not allowed for comparison claims (12.4/12.7): fix R in advance")
    if not (1 <= R_min <= R_max and batch >= 1 and eps_rel > 0.0 and 0.0 < alpha < 1.0):
        raise ValueError("invalid ensemble parameters")
    seeds = spawn_seeds(master_seed, R_max)
    rows: list[dict[str, float]] = []
    R = 0
    summary: dict[str, dict[str, float]] = {}
    while True:
        for sq in seeds[R : min(R + batch, R_max)]:
            out = run(sq)
            rows.append(dict(out) if isinstance(out, Mapping) else {"value": float(out)})
        R = len(rows)
        keys = sorted(rows[0])
        if any(sorted(r) != keys for r in rows):
            raise ValueError("every run must report the same KPIs")
        summary = {k: mean_ci([r[k] for r in rows], 1.0 - alpha) for k in keys} if R >= 2 else {}
        worst = max((v["rel_half_width"] for v in summary.values()), default=math.inf)
        converged = R >= max(R_min, 2) and worst <= eps_rel
        if converged or R >= R_max:
            break
    flags = [] if converged else ["UQ_NOT_CONVERGED"]
    return {"R": R, "converged": converged, "flags": flags, "worst_rel_half_width": worst, "kpis": summary, "samples": rows, "eps_rel": eps_rel}


def mser_truncation(series: Sequence[float], batch: int = 5) -> dict[str, Any]:
    """MSER-5 warm-up cut: minimise z_d = sum_{i>d}(Y_i - Ybar_d)^2/(n-d)^2 over batch means, d <= n/2 (U).

    The statistical unit stays a whole run: this only removes the initial transient of an empty network before a run is reduced
    to one KPI value.
    """
    y = np.asarray(series, dtype=float)
    if y.ndim != 1 or y.size < 4 * batch or not np.all(np.isfinite(y)):
        raise ValueError("need a finite series with at least 4 batches")
    m = y.size // batch
    b = y[: m * batch].reshape(m, batch).mean(axis=1)
    best_d, best_z = 0, math.inf
    for d in range(0, m // 2 + 1):
        tail = b[d:]
        z = float(np.sum((tail - tail.mean()) ** 2) / (tail.size**2))
        if z < best_z:
            best_d, best_z = d, z
    return {"truncate_steps": best_d * batch, "batches_dropped": best_d, "mser": best_z, "kept": int(y.size - best_d * batch)}


def warmup_min_length(travel_times: Sequence[float]) -> float:
    """Warm-up of at least the longest travel time in the network (U)."""
    t = [float(v) for v in travel_times]
    if not t or any(v < 0.0 or not math.isfinite(v) for v in t):
        raise ValueError("travel times must be finite and >= 0")
    return max(t)


def batch_means(series: Sequence[float], n_batches: int = 20, conf: float = 0.95) -> dict[str, float]:
    """Batch-means CI of a steady-state KPI (>= 20 batches); NOT valid for scenarios with events (12.4)."""
    if n_batches < 20:
        raise ValueError("batch means need >= 20 batches")
    y = np.asarray(series, dtype=float)
    if y.ndim != 1 or y.size < n_batches * 2 or not np.all(np.isfinite(y)):
        raise ValueError("series too short for the requested number of batches")
    size = y.size // n_batches
    b = y[: size * n_batches].reshape(n_batches, size).mean(axis=1)
    out = mean_ci(b, conf)
    out.update({"batch_size": size, "lag1_batch_corr": float(np.corrcoef(b[:-1], b[1:])[0, 1])})
    return out


# --------------------------------------------------------------------------- rare events
def rare_event_runs(p: float, eps_rel: float) -> float:
    """R ~ (1-p)/(p eps^2) for relative error eps of a probability p (0.05, 10 % -> 1900; 1e-3 -> 99 900)."""
    if not (0.0 < p < 1.0 and eps_rel > 0.0):
        raise ValueError("need 0 < p < 1 and eps > 0")
    return (1.0 - p) / (p * eps_rel**2)


def effective_sample_size(w: Sequence[float]) -> float:
    """ESS = (sum w)^2 / sum w^2 (equals R for equal weights; collapses when a few weights dominate)."""
    x = np.asarray(w, dtype=float)
    if x.size == 0 or np.any(x < 0.0) or not np.all(np.isfinite(x)):
        raise ValueError("weights must be finite and >= 0")
    s2 = float(np.sum(x**2))
    return float(np.sum(x) ** 2 / s2) if s2 > 0.0 else 0.0


def importance_estimate(indicator: Sequence[float], weights: Sequence[float]) -> dict[str, float]:
    """p-hat = mean(1[A] w), its standard error and relative SE, plus the ESS of the weights of the *hits*."""
    a, w = np.asarray(indicator, dtype=float), np.asarray(weights, dtype=float)
    if a.shape != w.shape or a.size < 2:
        raise ValueError("indicator and weights must have the same length >= 2")
    v = a * w
    p = float(v.mean())
    se = float(v.std(ddof=1) / math.sqrt(v.size))
    return {"p_hat": p, "se": se, "rel_se": se / p if p > 0 else math.inf, "ess_hits": effective_sample_size(w[a > 0]) if np.any(a > 0) else 0.0, "n": int(v.size)}


def importance_normal_tail(a: float, shift: float, n: int, seed: int) -> dict[str, float]:
    """P(Z > a) by sampling X ~ N(shift, 1) with weight w = f/g = exp(-shift x + shift^2/2)  (doc: a = 4, shift = 4 -> w = exp(-4x+8))."""
    if n < 2:
        raise ValueError("n >= 2 required")
    x = np.random.default_rng(seed).normal(shift, 1.0, size=n)
    w = np.exp(-shift * x + 0.5 * shift * shift)
    out = importance_estimate((x > a).astype(float), w)
    exact = float(stats.norm.sf(a))
    out.update({"exact": exact, "rel_error": out["p_hat"] / exact - 1.0})
    return out


def importance_normal_tail_rel_se(a: float, shift: float, n: int) -> float:
    """Analytic relative SE of the shifted-normal estimator at a = shift (closed form: E_g[w^2 1{x>a}] = e^{shift^2} P(Z > a + shift))."""
    if abs(a - shift) > 1e-12:
        raise ValueError("closed form implemented for shift == a (the doc's setting)")
    p = float(stats.norm.sf(a))
    second = math.exp(shift * shift) * float(stats.norm.sf(a + shift))
    return math.sqrt(max(second - p * p, 0.0) / n) / p


def splitting_probability(conditionals: Sequence[float]) -> float:
    """p = prod_j P(L_{j+1} | L_j) for a rare dynamic event (T2; cascade of 8.4)."""
    c = [float(v) for v in conditionals]
    if not c or any(not (0.0 < v <= 1.0) for v in c):
        raise ValueError("conditional probabilities must lie in (0, 1]")
    return float(np.prod(c))


# --------------------------------------------------------------------------- 12.5 designs
def mc_points(N: int, k: int, seed: int) -> np.ndarray:
    if N < 1 or k < 1:
        raise ValueError("N, k >= 1")
    return np.random.default_rng(seed).random((N, k))


def lhs_points(N: int, k: int, seed: int) -> np.ndarray:
    """Latin hypercube (McKay): one point in every one of the N equal strata of every margin."""
    if N < 1 or k < 1:
        raise ValueError("N, k >= 1")
    rng = np.random.default_rng(seed)
    u = np.empty((N, k))
    for j in range(k):
        u[:, j] = (rng.permutation(N) + rng.random(N)) / N
    return u


def sobol_points(N: int, k: int, seed: int, scramble: bool = True) -> np.ndarray:
    """Owen-scrambled Sobol sequence; N must be a power of two (balance properties)."""
    if N < 1 or (N & (N - 1)) != 0:
        raise ValueError("Sobol designs need N = 2^m")
    if k < 1:
        raise ValueError("k >= 1")
    return qmc.Sobol(d=k, scramble=scramble, seed=seed).random(N)


_DESIGNS = {"mc": mc_points, "lhs": lhs_points, "sobol": sobol_points}


def design_rmse_study(
    f: Callable[[np.ndarray], np.ndarray], truth: float, k: int, Ns: Sequence[int], reps: int = 200, seed: int = 0, designs: Sequence[str] = ("mc", "lhs", "sobol")
) -> dict[str, Any]:
    """RMSE of the integral estimate mean f(u) over ``reps`` independent replications per N (12.5 table: exp(sum u), k = 4)."""
    if reps < 2:
        raise ValueError("reps >= 2")
    ss = np.random.SeedSequence(seed)
    out: dict[str, Any] = {"N": list(Ns), "rmse": {d: [] for d in designs}}
    for d in designs:
        for N in Ns:
            kids = ss.spawn(reps)
            est = np.array([float(np.mean(f(_DESIGNS[d](N, k, int(c.generate_state(1)[0]))))) for c in kids])
            out["rmse"][d].append(float(np.sqrt(np.mean((est - truth) ** 2))))
    out["slope"] = {d: loglog_slope(Ns, out["rmse"][d]) for d in designs}
    return out


def loglog_slope(N: Sequence[float], err: Sequence[float]) -> float:
    """Least-squares slope of log(err) against log(N): -0.5 for MC / LHS, steeper for scrambled Sobol on smooth responses."""
    n, e = np.asarray(N, dtype=float), np.asarray(err, dtype=float)
    if n.size < 2 or n.size != e.size or np.any(n <= 0) or np.any(e <= 0):
        raise ValueError("need >= 2 positive (N, error) pairs")
    return float(np.polyfit(np.log(n), np.log(e), 1)[0])


def convergence_slope_gate(slope: float, lo: float = -0.55, hi: float = -0.45) -> dict[str, Any]:
    """TST-CONV-04 (U): the log-log slope of the SE of plain MC against N must lie in [-0.55, -0.45]."""
    return {"slope": slope, "passed": lo <= slope <= hi, "range": (lo, hi)}


# ---- Morris screening
def morris_design(k: int, r: int, p: int, rng: np.random.Generator) -> list[tuple[np.ndarray, np.ndarray, np.ndarray]]:
    """r Morris trajectories on the p-level grid of [0,1]^k, Delta = p/(2(p-1)): each is (points (k+1, k), order, signs)."""
    if k < 1 or r < 1 or p < 2 or p % 2 != 0:
        raise ValueError("need k, r >= 1 and an even number of levels p >= 2")
    delta = p / (2.0 * (p - 1))
    levels = np.arange(p) / (p - 1)
    lowers = levels[levels + delta <= 1.0 + 1e-12]
    traj = []
    for _ in range(r):
        x = rng.choice(levels, size=k)
        order = rng.permutation(k)
        pts = np.empty((k + 1, k))
        pts[0] = x
        signs = np.empty(k)
        for step, i in enumerate(order):
            x = x.copy()
            up = bool(np.isclose(lowers, x[i]).any())  # on the p-level grid exactly one direction (+/-Delta) stays inside [0, 1]
            x[i] += delta if up else -delta
            signs[step] = 1.0 if up else -1.0
            pts[step + 1] = x
        traj.append((pts, order, signs))
    return traj


def morris(f: Callable[[np.ndarray], float], k: int, r: int = 30, p: int = 4, seed: int = 0) -> dict[str, Any]:
    """Morris elementary effects EE_i = [f(x + Delta e_i) - f(x)]/Delta; mu*_i = mean |EE|, sigma_i = std (cost r (k+1) runs)."""
    rng = np.random.default_rng(seed)
    delta = p / (2.0 * (p - 1))
    ee: list[list[float]] = [[] for _ in range(k)]
    for pts, order, signs in morris_design(k, r, p, rng):
        vals = [float(f(pt)) for pt in pts]
        for step, i in enumerate(order):
            ee[i].append((vals[step + 1] - vals[step]) / (signs[step] * delta))
    e = np.asarray(ee)  # (k, r)
    mu_star = np.abs(e).mean(axis=1)
    return {
        "mu": e.mean(axis=1), "mu_star": mu_star, "sigma": e.std(axis=1, ddof=1) if r > 1 else np.zeros(k),
        "runs": r * (k + 1), "r": r, "p": p, "delta": delta, "ee": e,
    }


def morris_screen(mu_star: Sequence[float], frac: float = 0.05) -> list[int]:
    """CALIBRATE step 1: keep S = {i : mu*_i >= frac * max_j mu*_j} (frac = 0.05)."""
    m = np.asarray(mu_star, dtype=float)
    if m.size == 0 or np.any(m < 0.0) or not np.all(np.isfinite(m)):
        raise ValueError("mu* must be finite and >= 0")
    return [int(i) for i in np.flatnonzero(m >= frac * m.max())] if m.max() > 0 else []


# ---- Sobol indices
def sobol_indices(f: Callable[[np.ndarray], np.ndarray], k: int, N: int, seed: int = 0, sampler: str = "sobol") -> dict[str, Any]:
    """Saltelli-2010 first-order and Jansen total indices from A, B and A_B^(i) (cost N (k+2) evaluations).

    S_i  = (1/(N V)) sum_j f(B)_j (f(A_B^i)_j - f(A)_j);   ST_i = (1/(2 N V)) sum_j (f(A)_j - f(A_B^i)_j)^2.
    A and B are the two halves of one 2k-dimensional design (scrambled Sobol by default; N = 2^m).
    """
    if sampler not in _DESIGNS:
        raise ValueError("sampler must be one of mc, lhs, sobol")
    u = _DESIGNS[sampler](N, 2 * k, seed)
    A, B = u[:, :k], u[:, k:]
    fA, fB = np.asarray(f(A), dtype=float), np.asarray(f(B), dtype=float)
    V = float(np.var(np.concatenate([fA, fB]), ddof=1))
    if not V > 0.0:
        raise ValueError("the response has zero variance")
    S, ST = np.empty(k), np.empty(k)
    for i in range(k):
        ABi = A.copy()
        ABi[:, i] = B[:, i]
        fAB = np.asarray(f(ABi), dtype=float)
        S[i] = float(np.mean(fB * (fAB - fA)) / V)
        ST[i] = float(np.sum((fA - fAB) ** 2) / (2.0 * N * V))
    return {"S": S, "ST": ST, "V": V, "evaluations": N * (k + 2), "N": N}


def ishigami(x: np.ndarray, a: float = 7.0, b: float = 0.1) -> np.ndarray:
    """Ishigami test function on [0,1]^3 mapped to [-pi, pi]^3: sin x1 + a sin^2 x2 + b x3^4 sin x1."""
    z = np.atleast_2d(x) * 2.0 * math.pi - math.pi
    return np.sin(z[:, 0]) + a * np.sin(z[:, 1]) ** 2 + b * z[:, 2] ** 4 * np.sin(z[:, 0])


def ishigami_analytic(a: float = 7.0, b: float = 0.1) -> dict[str, Any]:
    """Closed-form variance and indices: S = (0.3139, 0.4424, 0), ST = (0.5576, 0.4424, 0.2437) for a = 7, b = 0.1."""
    V = a * a / 8.0 + b * math.pi**4 / 5.0 + b * b * math.pi**8 / 18.0 + 0.5
    V1 = 0.5 * (1.0 + b * math.pi**4 / 5.0) ** 2
    V2 = a * a / 8.0
    V13 = b * b * math.pi**8 * 8.0 / 225.0
    return {"V": V, "S": np.array([V1 / V, V2 / V, 0.0]), "ST": np.array([(V1 + V13) / V, V2 / V, V13 / V])}


def spearman_rank_stability(a: Sequence[float], b: Sequence[float], threshold: float = 0.8) -> dict[str, Any]:
    """TST-VAL-05 (U): the factor ranking from two independent sample sets must agree, Spearman rho >= 0.8."""
    x, y = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
    if x.shape != y.shape or x.size < 3:
        raise ValueError("need two equally long vectors with >= 3 factors")
    rho = float(stats.spearmanr(x, y).statistic)
    return {"rho": rho, "passed": rho >= threshold, "threshold": threshold}


def computation_budget(
    runs: int, minutes_per_run: float = 18.0, workers: int = 4, efficiency: float = 0.7
) -> dict[str, float]:
    """Wall-clock = runs x minutes / (W eta)  (3 h of simulation at RTF 10 = 18 min; W = 4, eta = 0.7)."""
    if runs < 1 or minutes_per_run <= 0.0 or workers < 1 or not (0.0 < efficiency <= 1.0):
        raise ValueError("invalid budget parameters")
    minutes = runs * minutes_per_run / (workers * efficiency)
    return {"runs": runs, "minutes": minutes, "hours": minutes / 60.0, "days": minutes / 1440.0}


def design_cost(kind: str, k: int, *, N: int | None = None, r: int | None = None, n: int | None = None) -> int:
    """Number of simulator runs: Morris r (k+1), Sobol N (k+2), LHS n, ensemble n."""
    if kind == "morris" and r:
        return r * (k + 1)
    if kind == "sobol" and N:
        return N * (k + 2)
    if kind in ("lhs", "ensemble") and n:
        return n
    raise ValueError("unknown design or missing size")
