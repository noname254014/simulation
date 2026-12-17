"""MOD-STR offline: viability kernels and the safe horizon (DOC-02 section 15.10; T, Aubin).

For x_{k+1} = f(x_k, u_k), u_k in U(x_k) and a constraint set K, the finite-horizon viability kernel is the backward
recursion  K_0 = K,  K_{i+1} = {x in K : exists u in U(x), f(x, u) in K_i}  (dynamic programming over the state space).

``viability_recursion_1d`` is the **exact** interval recursion for the additive model x' = x + u - d, u in [u_lo, u_hi]
(the DOC-02 example): K_{i+1} = [max(x_min, a_i + d - u_hi), min(x_max, b_i + d - u_lo)], hence for u_lo = 0 < u_max < d the
lower end is x_min + N (d - u_max) and the safe horizon from x0 is N* = floor((x0 - x_min)/(d - u_max)).  When u_max < d the
infinite-horizon kernel is *empty*: no finite reserve survives a persistent deficit -- one can only buy time.

``viability_kernel_grid_1d`` is the generic grid scheme for dynamics without a closed form; with ``conservative=True`` the
successor must fall between two viable cells, so the computed set is an *inner* approximation (never claims safety that the
exact kernel lacks, up to one cell).  Cost is exponential in the state dimension, so this module is 1-D by design: real
multi-dimensional models need a conservative reduction (constrained MPC, reachability) and the kernel is valid only
*relative to the reduced model* (label U).
"""

from __future__ import annotations

import math
from typing import Callable, Sequence

import numpy as np

TOL = 1e-12  # relative guard for float equality of interval ends (e.g. 0.3 + 12 * 0.05 vs 0.9); documented, not a repair
Interval = tuple[float, float]


def _check_model(x_min: float, x_max: float, u_lo: float, u_hi: float, d: float) -> None:
    if not all(math.isfinite(v) for v in (x_min, x_max, u_lo, u_hi, d)):
        raise ValueError("all parameters must be finite")
    if x_min > x_max:
        raise ValueError("need x_min <= x_max")
    if u_lo > u_hi:
        raise ValueError("need u_lo <= u_hi")


def _slack(a: float, b: float) -> float:
    return TOL * max(1.0, abs(a), abs(b))


def viability_recursion_1d(x_min: float, x_max: float, u_lo: float, u_hi: float, d: float, N: int) -> list[Interval | None]:
    """[K_0, ..., K_N] for x' = x + u - d, u in [u_lo, u_hi], K = [x_min, x_max]; ``None`` once the set is empty (and after)."""
    _check_model(x_min, x_max, u_lo, u_hi, d)
    if N < 0 or int(N) != N:
        raise ValueError("N must be a non-negative integer")
    out: list[Interval | None] = [(x_min, x_max)]
    cur: Interval | None = (x_min, x_max)
    for _ in range(int(N)):
        if cur is None:
            out.append(None)
            continue
        a, b = cur
        lo, hi = max(x_min, a + d - u_hi), min(x_max, b + d - u_lo)
        cur = (lo, hi) if lo <= hi + _slack(lo, hi) else None
        out.append(cur)
    return out


def contains(interval: Interval | None, x: float) -> bool:
    """x in [a, b] up to the float guard ``TOL``; False for the empty set."""
    if interval is None:
        return False
    a, b = interval
    s = _slack(a, b)
    return a - s <= x <= b + s


def closed_form_lower_end(x_min: float, d: float, u_max: float, N: int) -> float:
    """x_min + N (d - u_max): the smallest state from which N steps can be survived (needs u_lo = 0, d > u_max)."""
    if N < 0:
        raise ValueError("N must be non-negative")
    return x_min + N * (d - u_max)


def safe_horizon_closed_form(x0: float, x_min: float, d: float, u_max: float) -> float:
    """N* = floor((x0 - x_min)/(d - u_max)); +inf when the repair capacity covers the deficit (u_max >= d); -1 if x0 < x_min.

    The quotient is nudged by the relative guard ``TOL`` so that an exact multiple such as (0.9 - 0.3)/(0.15 - 0.10) = 12
    (12.000000000000002 or 11.999999999999998 in binary) is not lost to rounding.
    """
    if not all(math.isfinite(v) for v in (x0, x_min, d, u_max)):
        raise ValueError("all arguments must be finite")
    if x0 < x_min - _slack(x0, x_min):
        return -1
    if u_max >= d:
        return math.inf
    q = (x0 - x_min) / (d - u_max)
    return math.floor(q * (1.0 + TOL) + TOL)


def safe_horizon(x0: float, x_min: float, x_max: float, u_lo: float, u_hi: float, d: float, n_max: int = 100_000) -> float:
    """Largest N with x0 in K_N from the exact recursion; ``inf`` if x0 stays in the infinite-horizon kernel; -1 if x0 not in K.

    Searches up to ``n_max`` steps and stops as soon as the sets reach a fixed point (then the horizon is infinite) or x0 leaves.
    """
    _check_model(x_min, x_max, u_lo, u_hi, d)
    if n_max < 1:
        raise ValueError("n_max >= 1")
    cur: Interval | None = (x_min, x_max)
    if not contains(cur, x0):
        return -1
    n = 0
    while n < n_max:
        a, b = cur  # type: ignore[misc]
        lo, hi = max(x_min, a + d - u_hi), min(x_max, b + d - u_lo)
        nxt: Interval | None = (lo, hi) if lo <= hi + _slack(lo, hi) else None
        if nxt is not None and abs(nxt[0] - a) <= _slack(a, nxt[0]) and abs(nxt[1] - b) <= _slack(b, nxt[1]):
            return math.inf if contains(nxt, x0) else n  # fixed point reached: kernel of infinite horizon
        if not contains(nxt, x0):
            return n
        cur, n = nxt, n + 1
    raise RuntimeError("n_max reached without a decision; raise n_max")


def infinite_horizon_kernel_is_empty(x_min: float, x_max: float, u_lo: float, u_hi: float, d: float) -> bool:
    """True iff Viab(K) is empty: the control cannot hold the state (not u_lo <= d <= u_hi) while K has finite extent in the
    drifting direction, or K itself is empty.  If d in [u_lo, u_hi] then u = d keeps every x in K forever (kernel = K)."""
    _check_model(x_min, x_max, u_lo, u_hi, d)
    return not (u_lo <= d <= u_hi)


def reserve_needed(horizon: int, d: float, u_max: float) -> float:
    """State margin above the floor needed to ride out ``horizon`` steps of a persistent deficit: N (d - u_max) (0 if u_max >= d)."""
    if horizon < 0:
        raise ValueError("horizon must be non-negative")
    return max(0.0, horizon * (d - u_max))


def viability_kernel_grid_1d(
    x_grid: Sequence[float],
    controls: Sequence[float],
    f: Callable[[np.ndarray, float], np.ndarray],
    K: Interval,
    N: int,
    *,
    conservative: bool = True,
) -> np.ndarray:
    """Boolean mask of K_N on a uniform grid for a generic scalar map ``f(x_array, u)``.

    Successors are tested on the grid: with ``conservative`` both neighbouring cells of f(x, u) must be viable (inner
    approximation), otherwise the nearest cell (error O(h) either way).  Successors outside the grid are not viable.
    """
    x = np.asarray(x_grid, dtype=float)
    if x.ndim != 1 or x.size < 3 or not np.all(np.diff(x) > 0):
        raise ValueError("x_grid must be strictly increasing with >= 3 points")
    h = float(x[1] - x[0])
    if not np.allclose(np.diff(x), h, rtol=1e-9, atol=0.0):
        raise ValueError("x_grid must be uniform")
    ctrl = [float(u) for u in controls]
    if not ctrl or N < 0 or K[0] > K[1]:
        raise ValueError("need at least one control, N >= 0 and K = (lo, hi) with lo <= hi")
    in_k = (x >= K[0] - TOL) & (x <= K[1] + TOL)
    viable = in_k.copy()
    for _ in range(int(N)):
        ok = np.zeros_like(viable)
        for u in ctrl:
            y = np.asarray(f(x, u), dtype=float)
            pos = (y - x[0]) / h
            if conservative:
                lo, hi = np.floor(pos + 1e-9).astype(int), np.ceil(pos - 1e-9).astype(int)
                inside = (lo >= 0) & (hi < x.size)
                good = np.zeros_like(viable)
                good[inside] = viable[lo[inside]] & viable[hi[inside]]
            else:
                m = np.rint(pos).astype(int)
                inside = (m >= 0) & (m < x.size)
                good = np.zeros_like(viable)
                good[inside] = viable[m[inside]]
            ok |= good
        viable = in_k & ok
    return viable
