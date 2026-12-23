"""DOC-02 section 4.5.4-4.5.5: Shapley value with core check, and a 1-D mean-field game (HJB-FP, fictitious play).

Both are *optional research* items (P10, outside G1-G3) and support decisions only (NB-15).  Parameters are U.

4.5.5  ``shapley_exact``      phi_i = sum_S |S|!(n-|S|-1)!/n! [v(S+i) - v(S)], exact for n <= 10 (2^n evaluations)
       ``shapley_sampled``    random-permutation Monte Carlo with the standard error sigma/sqrt(M)
       ``core_check``         efficiency and coalitional rationality (benefit or cost game)
4.5.4  ``solve_mfg_1d``       -u_t - nu u_xx + u_x^2/2 = V(x) + c m,   m_t - nu m_xx - (m u_x)_x = 0,
                              u(T) = u_T, m(0) = m_0, reflecting walls; damped fixed point (fictitious play)
       acceptance (section 4.5.4): int m dx = 1 at every time (<= 1e-9) and a decreasing fixed-point residual.
"""

from __future__ import annotations

import itertools
import math
import random
from typing import Any, Callable, Hashable, Mapping, Sequence

import numpy as np
from scipy.linalg import solve_banded


# ---------------------------------------------------------------------------------------------- Shapley
def _players(players: Sequence[Hashable]) -> list[Hashable]:
    out = list(players)
    if not out or len(set(out)) != len(out):
        raise ValueError("players must be a non-empty list of distinct names.")
    return out


def shapley_exact(players: Sequence[Hashable], v: Callable[[frozenset], float], max_players: int = 10) -> dict[Hashable, float]:
    """Exact Shapley values from the subset formula (the document's definition); v is evaluated once per subset."""
    names = _players(players)
    n = len(names)
    if n > max_players:
        raise ValueError(f"exact Shapley supports n <= {max_players}; use shapley_sampled.")
    cache: dict[frozenset, float] = {}

    def value(s: frozenset) -> float:
        if s not in cache:
            x = v(s)
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x):
                raise ValueError("characteristic function must return finite numbers.")
            cache[s] = float(x)
        return cache[s]

    fact = [math.factorial(k) for k in range(n + 1)]
    phi: dict[Hashable, float] = {}
    for i in names:
        others = [p for p in names if p != i]
        terms = []
        for size in range(n):
            weight = fact[size] * fact[n - size - 1] / fact[n]
            for subset in itertools.combinations(others, size):
                s = frozenset(subset)
                terms.append(weight * (value(s | {i}) - value(s)))
        phi[i] = math.fsum(terms)
    return phi


def shapley_sampled(players: Sequence[Hashable], v: Callable[[frozenset], float], n_permutations: int = 2000,
                    seed: int = 0) -> dict[str, Any]:
    """Monte-Carlo Shapley by random permutations; returns values, standard errors sigma/sqrt(M), and the efficiency gap.

    Every permutation telescopes to v(N) - v(empty), so the sampled values are exactly efficient.
    """
    names = _players(players)
    if isinstance(n_permutations, bool) or not isinstance(n_permutations, int) or n_permutations < 2:
        raise ValueError("n_permutations must be an integer >= 2.")
    rng = random.Random(seed)
    empty = float(v(frozenset()))
    samples: dict[Hashable, list[float]] = {p: [] for p in names}
    grand = float(v(frozenset(names)))
    for _ in range(n_permutations):
        order = names[:]
        rng.shuffle(order)
        coalition: frozenset = frozenset()
        prev = empty
        for p in order:
            coalition = coalition | {p}
            now = float(v(coalition))
            samples[p].append(now - prev)
            prev = now
    mean = {p: math.fsum(x) / n_permutations for p, x in samples.items()}
    se = {}
    for p, x in samples.items():
        m = mean[p]
        s2 = math.fsum((a - m) ** 2 for a in x) / (n_permutations - 1)
        se[p] = math.sqrt(s2 / n_permutations)
    return {"values": mean, "standard_error": se, "n_permutations": n_permutations,
            "efficiency_gap": abs(math.fsum(mean.values()) - (grand - empty))}


def core_check(players: Sequence[Hashable], v: Callable[[frozenset], float], allocation: Mapping[Hashable, float],
               kind: str = "benefit", tol: float = 1e-9) -> dict[str, Any]:
    """Efficiency sum x_i = v(N) and coalitional rationality sum_{i in S} x_i >= v(S) (benefit) or <= (cost) for all S."""
    if kind not in {"benefit", "cost"}:
        raise ValueError("kind must be 'benefit' or 'cost'.")
    names = _players(players)
    if set(allocation) != set(names):
        raise ValueError("allocation must cover exactly the players.")
    grand = float(v(frozenset(names)))
    efficiency_error = abs(math.fsum(allocation.values()) - grand)
    violations = []
    for size in range(1, len(names)):
        for subset in itertools.combinations(names, size):
            share = math.fsum(allocation[p] for p in subset)
            worth = float(v(frozenset(subset)))
            slack = share - worth if kind == "benefit" else worth - share
            if slack < -tol:
                violations.append({"coalition": subset, "share": share, "worth": worth, "slack": slack})
    return {"efficient": efficiency_error <= tol, "efficiency_error": efficiency_error, "in_core": efficiency_error <= tol and not violations,
            "violations": violations}


# ---------------------------------------------------------------------------------------------- MFG
def _tridiag_solve(nu_dt_dx2: float, rhs: np.ndarray) -> np.ndarray:
    """Solve (I - nu dt L) u = rhs with the Neumann Laplacian L (second difference, mirrored ends)."""
    n = rhs.size
    lam = nu_dt_dx2
    ab = np.zeros((3, n))
    ab[1, :] = 1.0 + 2.0 * lam
    ab[0, 1:] = -lam
    ab[2, :-1] = -lam
    ab[1, 0] = 1.0 + lam
    ab[1, -1] = 1.0 + lam
    return solve_banded((1, 1), ab, rhs)


def solve_mfg_1d(
    m0: Sequence[float],
    potential: Sequence[float] | None = None,
    *,
    nu: float = 0.05,
    coupling: float = 1.0,
    horizon: float = 0.5,
    n_steps: int = 200,
    terminal: Sequence[float] | None = None,
    max_iterations: int = 60,
    tol: float = 1e-6,
    length: float = 1.0,
    damping: float | None = None,
) -> dict[str, Any]:
    """Finite-difference MFG on [0, L] with reflecting walls and damped fixed-point (fictitious play) iteration.

    ``m0`` density on N cells (cell centres), ``potential`` V(x) (default 0), running cost F = V + coupling * m
    (coupling >= 0 is the Lasry-Lions monotone case, so the equilibrium is unique).  HJB runs backward with an
    implicit diffusion and the explicit gradient term; FP runs forward as a conservative upwind flux scheme, so
    int m dx is conserved to round-off and m stays non-negative under the CFL check below (violation raises).
    m_bar^1 is the best response to the frozen initial density.  Iteration k >= 1: solve HJB with m_bar^k, solve
    FP -> m_br; residual r_k = dx dt sum |m_br - m_bar^k| (L1 in space-time); then
    m_bar^{k+1} = (1 - s_k) m_bar^k + s_k m_br with s_k = 1/(k+1) (fictitious play, ``damping=None``) or a constant
    ``damping`` in (0, 1].  Fictitious play is robust but only O(1/k); ``converged`` is True only if r <= tol.
    """
    m_init = np.asarray(m0, dtype=float)
    if m_init.ndim != 1 or m_init.size < 4 or not np.all(np.isfinite(m_init)) or np.any(m_init < 0):
        raise ValueError("m0 must be a 1-D array of >= 4 finite non-negative densities.")
    n = m_init.size
    dx = length / n
    for name, value in (("nu", nu), ("coupling", coupling), ("horizon", horizon), ("tol", tol), ("length", length)):
        if isinstance(value, bool) or not math.isfinite(value):
            raise ValueError(f"{name} must be finite.")
    if nu <= 0 or coupling < 0 or horizon <= 0 or tol <= 0 or length <= 0:
        raise ValueError("need nu > 0, coupling >= 0, horizon > 0, tol > 0, length > 0.")
    if isinstance(n_steps, bool) or not isinstance(n_steps, int) or n_steps < 2 or isinstance(max_iterations, bool) or not isinstance(max_iterations, int) or max_iterations < 1:
        raise ValueError("n_steps >= 2 and max_iterations >= 1 are required.")
    if damping is not None and (isinstance(damping, bool) or not math.isfinite(damping) or not 0.0 < damping <= 1.0):
        raise ValueError("damping must be None (fictitious play) or in (0, 1].")
    mass0 = float(m_init.sum() * dx)
    if abs(mass0 - 1.0) > 1e-9:
        raise ValueError(f"m0 must integrate to 1 (got {mass0:.12g}).")
    v_pot = np.zeros(n) if potential is None else np.asarray(potential, dtype=float)
    u_term = np.zeros(n) if terminal is None else np.asarray(terminal, dtype=float)
    if v_pot.shape != (n,) or u_term.shape != (n,) or not np.all(np.isfinite(v_pot)) or not np.all(np.isfinite(u_term)):
        raise ValueError("potential and terminal must be finite arrays with the same length as m0.")
    dt = horizon / n_steps

    def hjb(m_path: np.ndarray) -> np.ndarray:
        u = np.empty((n_steps + 1, n))
        u[n_steps] = u_term
        lam = nu * dt / dx ** 2
        for k in range(n_steps - 1, -1, -1):
            nxt = u[k + 1]
            grad_face = np.diff(nxt) / dx
            g2 = np.zeros(n)
            g2[1:-1] = 0.25 * (grad_face[:-1] ** 2 + grad_face[1:] ** 2)  # cell-centred |u_x|^2 from face gradients
            g2[0] = 0.5 * grad_face[0] ** 2
            g2[-1] = 0.5 * grad_face[-1] ** 2
            forcing = v_pot + coupling * m_path[k]
            u[k] = _tridiag_solve(lam, nxt + dt * (forcing - 0.5 * g2))
        return u

    def fokker_planck(u: np.ndarray) -> np.ndarray:
        m = np.empty((n_steps + 1, n))
        m[0] = m_init
        for k in range(n_steps):
            b = -np.diff(u[k]) / dx                      # optimal drift at faces: -u_x
            cfl = dt * (np.max(np.abs(b)) / dx + 2.0 * nu / dx ** 2)
            if cfl > 1.0:
                raise RuntimeError(f"FP step violates the CFL bound ({cfl:.3f} > 1); increase n_steps.")
            cur = m[k]
            upwind = np.where(b > 0.0, cur[:-1], cur[1:])
            flux = np.zeros(n + 1)
            flux[1:-1] = b * upwind - nu * np.diff(cur) / dx
            m[k + 1] = cur - dt / dx * (flux[1:] - flux[:-1])
        return m

    m_bar = fokker_planck(hjb(np.tile(m_init, (n_steps + 1, 1))))   # best response to the frozen initial density
    history: list[float] = []
    mass_error = 0.0
    u = hjb(m_bar)
    m_br = fokker_planck(u)
    converged = False
    for k in range(1, max_iterations + 1):
        u = hjb(m_bar)
        m_br = fokker_planck(u)
        mass_error = max(mass_error, float(np.max(np.abs(m_br.sum(axis=1) * dx - 1.0))))
        if np.min(m_br) < -1e-12:
            raise RuntimeError("negative density produced by the FP step.")
        residual = float(dx * dt * np.abs(m_br - m_bar).sum())
        history.append(residual)
        if residual <= tol:
            converged = True
            break
        step = damping if damping is not None else 1.0 / (k + 1)
        m_bar = (1.0 - step) * m_bar + step * m_br
    return {
        "x": (np.arange(n) + 0.5) * dx,
        "t": np.linspace(0.0, horizon, n_steps + 1),
        "u": u,
        "m": m_br,
        "residual_history": history,
        "converged": converged,
        "iterations": len(history),
        "max_mass_error": mass_error,
        "label": "T/research (Lasry-Lions 2007); parameters U; not part of G1-G3",
    }
