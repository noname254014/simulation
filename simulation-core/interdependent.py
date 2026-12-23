"""MOD-NET offline: interdependent networks (Buldyrev) and the inoperability input-output bridge (DOC-02 section 15.7).

Buldyrev model (W; EV-061): networks A and B, every node of A depends on exactly one node of B and vice versa; a node
survives only if it lies in the giant component *of its own network* and its partner survives.  After removing 1-p of the
nodes of A the cascade iterates to a fixed point; the mutual giant component x satisfies x = p p_A(p p_B(x)).  For two ER
networks of equal mean degree a:

    x = p (1 - exp(-a x))^2     (checked against three published numbers; C)

a non-zero root exists iff the curve touches, e^y - 1 = 2y with y = a x, giving y_c = 1.25643, p_c a = y_c/(1-e^-y_c)^2 =
2.45541, f_c = exp(-y_c) = 0.28467, x_c = y_c/a.  The transition is first order (the giant jumps from x_c to 0).

Limits: one-to-one binary dependence, no buffers, no delay, uncorrelated random graphs -> p_c is a *pessimistic reference*,
not a Hanoi forecast.  In simulation, circular dependence is only allowed through delayed edges (INV-20, ADR-041), so one
cascade generation costs at least one synchronisation step (60 s): ``generations_to_minutes``.

IIM (linear bridge; economics in [20 s7]): q = A* q + c*  =>  q = (I - A*)^-1 c* = sum_j (A*)^j c*, convergent iff
rho(A*) < 1 (INV-19); ||(I-A*)^-1|| <= 1/(1-||A*||) for an induced norm with ||A*|| < 1.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

import percolation
from centrality import stream_seed
from invariant_gate import spectral_radius

RHO_SINGULAR_TOL = 1e-12  # rho >= 1 - tol is treated as rho = 1 (singular), same convention as INV-19


# =============================================================================================================
# Buldyrev closed forms (two ER networks, equal mean degree)
# =============================================================================================================
def critical_y(tol: float = 1e-15) -> float:
    """Non-trivial root of e^y - 1 = 2y (tangency condition), Newton from y = 1.5: 1.25643."""
    y = 1.5
    for _ in range(100):
        step = (math.expm1(y) - 2.0 * y) / (math.exp(y) - 2.0)
        y -= step
        if abs(step) < tol:
            return y
    raise RuntimeError("critical_y did not converge")


def _g(y: float) -> float:
    return y / (-math.expm1(-y)) ** 2  # y / (1 - e^-y)^2, stable for small y


def critical_point() -> dict[str, float]:
    """y_c, p_c a, f_c = exp(-y_c) and the giant x_c a at the transition (all independent of a once scaled by it)."""
    y = critical_y()
    return {"y_c": y, "pc_a": _g(y), "f_c": math.exp(-y), "x_c_a": y}


def interdependent_critical_p(a: float) -> float:
    """p_c = (p_c a)/a for two ER networks of mean degree a (a > 2.4554 needed for p_c < 1)."""
    if a <= 0:
        raise ValueError("mean degree must be positive")
    return critical_point()["pc_a"] / a


def single_network_critical_p(a: float) -> float:
    """ER giant component survives random removal iff p > 1/a (the isolated-network reference)."""
    if a <= 0:
        raise ValueError("mean degree must be positive")
    return 1.0 / a


def mutual_giant_fraction(a: float, p: float) -> float:
    """Largest root of x = p (1 - exp(-a x))^2 (fraction of the original N); 0 below p_c.

    With y = a x the root solves p a = y/(1-e^-y)^2 on the increasing branch y > y_c (bisection, no iteration noise).
    """
    if a <= 0 or not 0.0 <= p <= 1.0:
        raise ValueError("need a > 0 and p in [0, 1]")
    cp = critical_point()
    target = p * a
    if target < cp["pc_a"]:
        return 0.0
    lo, hi = cp["y_c"], cp["y_c"] + 1.0
    while _g(hi) < target:
        hi *= 2.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if _g(mid) < target:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15 * max(1.0, hi):
            break
    return 0.5 * (lo + hi) / a


def buldyrev_table(degrees: Sequence[float] = (3, 4, 6, 10)) -> list[dict[str, float]]:
    """DOC-02 15.7 table: isolated vs interdependent p_c, the largest removable fraction and the giant at the transition."""
    cp = critical_point()
    rows = []
    for a in degrees:
        pc_single, pc_dep = single_network_critical_p(a), interdependent_critical_p(a)
        rows.append(
            {
                "k": float(a),
                "pc_single": pc_single,
                "max_removable_single": 1.0 - pc_single,
                "pc_dependent": pc_dep,
                "max_removable_dependent": 1.0 - pc_dep,
                "giant_at_pc": cp["x_c_a"] / a,
            }
        )
    return rows


def generations_to_minutes(iterations: int, sync_step_s: float = 60.0) -> float:
    """Each cascade generation crosses a delayed edge, so it costs >= 1 synchronisation step: 23 iterations = 23 min."""
    if iterations < 0 or sync_step_s <= 0:
        raise ValueError("need iterations >= 0 and sync_step_s > 0")
    return iterations * sync_step_s / 60.0


# =============================================================================================================
# Buldyrev cascade simulation (two ER graphs, one-to-one dependence i <-> i)
# =============================================================================================================
def _giant_of(n: int, edges: np.ndarray, alive: np.ndarray) -> np.ndarray:
    labels = percolation._components(n, edges, alive)
    if not alive.any():
        return alive.copy()
    sizes = np.bincount(labels[alive], minlength=int(labels.max()) + 1)
    return alive & (labels == int(sizes.argmax()))


def buldyrev_simulation(N: int, a: float, p: float, seed: int, run: int = 0) -> dict[str, Any]:
    """One run: two ER graphs with mean degree a, remove a fraction 1-p of A at random, iterate to the fixed point.

    Stages alternate (giant of A on the surviving set, then of B on the nodes whose partner survived, ...) until the
    surviving set stops changing; ``iterations`` counts the stages that changed it.  Graphs and the removal come from the
    named stream ("buldyrev", N, a, p, run).  Returns the mutual giant fraction x = |survivors|/N.
    """
    if N < 10 or a <= 0 or not 0.0 <= p <= 1.0:
        raise ValueError("need N >= 10, a > 0, p in [0, 1]")
    rng = np.random.default_rng(stream_seed(seed, "buldyrev", N, a, p, run))
    ea, eb = percolation.erdos_renyi_edges(N, a, rng), percolation.erdos_renyi_edges(N, a, rng)
    alive = np.ones(N, dtype=bool)
    alive[rng.choice(N, size=int(round((1.0 - p) * N)), replace=False)] = False
    iterations, use_a = 0, True
    stable_stages = 0
    while stable_stages < 2:
        new = _giant_of(N, ea if use_a else eb, alive)
        if new.sum() == alive.sum():
            stable_stages += 1
        else:
            stable_stages = 0
            iterations += 1
        alive = new
        use_a = not use_a
        if not alive.any():
            break
    return {"x": float(alive.sum()) / N, "iterations": iterations, "theory": mutual_giant_fraction(a, p)}


def buldyrev_scan(N: int, a: float, p_values: Sequence[float], runs: int, seed: int) -> list[dict[str, Any]]:
    """The 15.7 verification table: min-max simulated x and the iteration counts per p over ``runs`` runs."""
    if runs < 1:
        raise ValueError("runs >= 1")
    rows = []
    for p in p_values:
        res = [buldyrev_simulation(N, a, p, seed, r) for r in range(runs)]
        xs = [r["x"] for r in res]
        its = [r["iterations"] for r in res]
        rows.append({"p": float(p), "x_min": min(xs), "x_max": max(xs), "theory": res[0]["theory"], "it_min": min(its), "it_max": max(its)})
    return rows


# =============================================================================================================
# IIM: q = A* q + c*
# =============================================================================================================
def _check_matrix(a_star: Sequence[Sequence[float]]) -> np.ndarray:
    a = np.asarray(a_star, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1] or a.shape[0] == 0 or not np.all(np.isfinite(a)):
        raise ValueError("A* must be a finite square matrix")
    if np.any(a < 0.0):
        raise ValueError("A* must be non-negative (INV-19)")
    return a


def iim_solve(a_star: Sequence[Sequence[float]], c_star: Sequence[float] | None = None) -> dict[str, Any]:
    """Leontief inverse, inoperability vector and the sector linkage indices; INV-19 (rho < 1) enforced.

    ``amplification[i]`` = L_ii (own-sector amplification), ``spreading_power[j]`` = column sum of L (how much sector j
    disturbs the system), ``sensitivity[i]`` = row sum (how exposed sector i is).  q is *not* clipped: ``q_exceeds_one``
    reports components outside the physical range [0, 1] instead of hiding them.
    """
    a = _check_matrix(a_star)
    n = a.shape[0]
    rho = spectral_radius(a)
    if rho >= 1.0 - RHO_SINGULAR_TOL:
        raise ValueError(f"rho(A*) = {rho:.12g} >= 1: (I - A*) is singular, no non-negative series (INV-19)")
    lin = np.linalg.inv(np.eye(n) - a)
    out: dict[str, Any] = {
        "rho": rho,
        "leontief": lin,
        "amplification": np.diag(lin).copy(),
        "spreading_power": lin.sum(axis=0),
        "sensitivity": lin.sum(axis=1),
        "inf_norm": float(np.abs(lin).sum(axis=1).max()),
    }
    if c_star is not None:
        c = np.asarray(c_star, dtype=float)
        if c.shape != (n,) or not np.all(np.isfinite(c)) or np.any(c < 0.0):
            raise ValueError("c* must be a finite non-negative vector of length n")
        q = lin @ c
        out["q"] = q
        out["q_total"] = float(q.sum())
        out["q_exceeds_one"] = bool(np.any(q > 1.0))
        out["residual"] = float(np.abs(q - (a @ q + c)).max())
    return out


def neumann_series(a_star: Sequence[Sequence[float]], terms: int) -> np.ndarray:
    """sum_{j=0}^{terms} (A*)^j (the truncated Leontief inverse)."""
    a = _check_matrix(a_star)
    if terms < 0:
        raise ValueError("terms >= 0")
    total, power = np.eye(a.shape[0]), np.eye(a.shape[0])
    for _ in range(terms):
        power = power @ a
        total = total + power
    return total


def neumann_norm_bound(a_star: Sequence[Sequence[float]], ord: float = np.inf) -> float | None:
    """1/(1 - ||A*||) for the induced norm ``ord`` (inf or 1); None when ||A*|| >= 1 (the bound does not apply)."""
    a = _check_matrix(a_star)
    if ord not in (1, np.inf):
        raise ValueError("ord must be 1 or inf")
    nrm = float(np.linalg.norm(a, ord))
    return None if nrm >= 1.0 else 1.0 / (1.0 - nrm)
