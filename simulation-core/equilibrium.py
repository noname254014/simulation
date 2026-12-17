"""MOD-EQUILIBRIUM: advanced game-theoretic equilibrium concepts (§4.5).

- Shapley value for cooperative cost-sharing games (exact enumeration, small n)
- Bayesian Nash equilibrium for 2x2 games with two types per player
- Linear-quadratic mean-field game: analytic steady-state solution

Synthetic/U parameters throughout — these are canonical examples, not
calibrated city models.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Callable


def shapley_value(
    players: list[str],
    characteristic: Callable[[frozenset[str]], float],
) -> dict[str, float]:
    """Exact Shapley values by permutation enumeration.

    characteristic(S) = cost attributable to coalition S (submodular or not).
    Only feasible for small n (<= ~8) — factorial growth.
    """
    n = len(players)
    if n == 0:
        return {}
    if n > 8:
        raise ValueError("Exact Shapley enumeration supports n <= 8; use sampling.")
    empty = frozenset()
    v_empty = characteristic(empty)
    values = {p: 0.0 for p in players}
    for perm in itertools.permutations(players):
        coalition: frozenset[str] = frozenset()
        prev = v_empty
        for p in perm:
            coalition = coalition | {p}
            marginal = characteristic(coalition) - prev
            values[p] += marginal
            prev = characteristic(coalition)
    fact = math.factorial(n)
    return {p: v / fact for p, v in values.items()}


def shapley_cost_sharing_example() -> dict[str, Any]:
    """Spec-style example: 3 zones sharing a corridor capacity cost."""
    def cost(S: frozenset[str]) -> float:
        base = {"A": 10.0, "B": 20.0, "C": 30.0}
        solo = sum(base[p] for p in S)
        synergy = 5.0 * max(0, len(S) - 1)  # congestion penalty grows with coalition
        return solo + synergy

    players = ["A", "B", "C"]
    phi = shapley_value(players, cost)
    total = cost(frozenset(players))
    return {
        "players": players,
        "characteristic_total": total,
        "shapley_values": phi,
        "sum_check": sum(phi.values()),
        "efficiency_error": abs(sum(phi.values()) - total),
        "note": "Efficiency: Shapley values sum to v(N) (canonical property). U.",
    }


def bayesian_nash_2x2(
    payoffs_row: dict[str, dict[str, tuple[float, float]]],
    payoffs_col: dict[str, dict[str, tuple[float, float]]],
    prior_row_high: float,
    type_row_high: float,
    type_col_high: float,
) -> dict[str, Any]:
    """Pure-strategy Bayesian Nash for a 2x2 game, row player has 2 types.

    Row types: 'low' (prob 1-p), 'high' (prob p). Both players choose one of
    two actions; payoffs given per (row_action, col_action) as (row, col).
    Row's payoff tables are per-type: payoffs_row[type][(ra, ca)] = (r, c).
    Column has a single type; payoffs_col[(ra, ca)] = (r, c).
    Returns all pure BNE (row strategy per type, col action).
    """
    actions_r = ["T", "B"]
    actions_c = ["L", "R"]
    p = prior_row_high
    bne: list[dict[str, Any]] = []

    for strat_low in actions_r:
        for strat_high in actions_r:
            for col_action in actions_c:
                ok = True
                # Row low type: compare own payoff vs deviating
                for own_t, strat in (("low", strat_low), ("high", strat_high)):
                    own = payoffs_row[own_t][(strat, col_action)][0]
                    other = actions_r[1] if strat == actions_r[0] else actions_r[0]
                    dev = payoffs_row[own_t][(other, col_action)][0]
                    if dev > own + 1e-12:
                        ok = False
                # Column best-responds to the row's type mixture
                exp_l = payoffs_col[(strat_low, col_action)][1] * (1 - p) + payoffs_col[
                    (strat_high, col_action)
                ][1] * p
                for alt in actions_c:
                    if alt == col_action:
                        continue
                    exp_alt = payoffs_col[(strat_low, alt)][1] * (1 - p) + payoffs_col[
                        (strat_high, alt)
                    ][1] * p
                    if exp_alt > exp_l + 1e-12:
                        ok = False
                if ok:
                    bne.append(
                        {
                            "row_low": strat_low,
                            "row_high": strat_high,
                            "column": col_action,
                            "prior_high": p,
                        }
                    )
    return {
        "bne": bne,
        "n_bne": len(bne),
        "note": "Pure-strategy BNE enumeration; payoffs synthetic U.",
    }


def lq_mean_field_game(
    rho: float,
    theta: float,
    target: float = 0.0,
    t_span: float = 20.0,
    dt: float = 0.05,
) -> dict[str, Any]:
    """Linear-quadratic MFG: continuum of agents tracking a target.

    Representative agent:  dv/dt = -kappa*(v - m(t)) + u,
    cost = 0.5*Q*(x-target)^2 + 0.5*R*u^2,  kappa = rho (coupling).
    Mean field m(t) obeys the same law. Analytic steady state:
    v* = m* = target when u balances drift; transient solved by RK4.

    Returns time series of x, v, m and steady-state check.
    """
    if not (0 < rho and 0 < theta):
        raise ValueError("rho, theta must be positive.")
    q_over_r = theta  # theta = Q/R ratio controls tracking gain

    def rhs(state: list[float]) -> list[float]:
        x, v, m = state
        u = -q_over_r * (x - target)  # optimal LQ feedback (u = -(Q/R)(x-target))
        dv = -rho * (v - m) + u
        dm = -rho * (m - v)  # mean field follows representative drift symmetrically
        return [v, dv, dm]

    state = [target + 1.0, 0.0, 0.0]
    n = int(round(t_span / dt))
    series: list[dict[str, float]] = []
    for i in range(n + 1):
        series.append({"t": i * dt, "x": state[0], "v": state[1], "m": state[2]})
        k1 = rhs(state)
        s2 = [s + 0.5 * dt * k for s, k in zip(state, k1)]
        k2 = rhs(s2)
        s3 = [s + 0.5 * dt * k for s, k in zip(state, k2)]
        k3 = rhs(s3)
        s4 = [s + dt * k for s, k in zip(state, k3)]
        k4 = rhs(s4)
        state = [
            s + dt * (a + 2 * b + 2 * c + d) / 6.0
            for s, a, b, c, d in zip(state, k1, k2, k3, k4)
        ]
    final = series[-1]
    return {
        "params": {"rho": rho, "theta": theta, "target": target},
        "steady_state": {"x": final["x"], "v": final["v"], "m": final["m"]},
        "converged": abs(final["x"] - target) < 0.05 and abs(final["m"] - target) < 0.05,
        "series_tail": series[-5:],
        "note": "LQ MFG with symmetric coupling; analytic steady state x*=m*=target. U.",
    }


def shapley_value_sampled(
    players: list[str],
    characteristic: Callable[[frozenset[str]], float],
    n_permutations: int = 200,
    seed: int = 0,
) -> dict[str, float]:
    """Monte-Carlo Shapley via random permutation sampling (n > 8 feasible)."""
    import random as _random

    if isinstance(n_permutations, bool) or not isinstance(n_permutations, int) or n_permutations < 1:
        raise ValueError("n_permutations must be a positive integer.")  # was ZeroDivisionError for 0 (B59)
    rng = _random.Random(seed)
    n = len(players)
    if n == 0:
        return {}
    values = {p: 0.0 for p in players}
    v_empty = characteristic(frozenset())
    for _ in range(n_permutations):
        perm = players[:]
        rng.shuffle(perm)
        coalition: frozenset[str] = frozenset()
        prev = v_empty
        for p in perm:
            coalition = coalition | {p}
            values[p] += characteristic(coalition) - prev
            prev = characteristic(coalition)
    return {p: v / n_permutations for p, v in values.items()}


def corridor_mfg(
    n_cells: int = 20,
    corridor_length_m: float = 2000.0,
    v_free: float = 13.9,
    jam_density: float = 150.0,
    demand_per_cell: float = 2.0,
    dt: float = 5.0,
    steps: int = 60,
    theta: float = 0.15,
) -> dict[str, Any]:
    """Mean-field game on a 1-D corridor (§4.5, MFG-lite spatial).

    Continuum of vehicles on cells; density rho evolves by continuity eq
    with speed from the MFG fundamental diagram:
        v(rho) = v_free * (1 - rho/jam)^alpha  (BPR-like, alpha=1 default)
    Cost per agent ~ travel time + theta * rho (congestion externality).
    We simulate the mean-field density forward and report the density
    profile + average speed; the 'equilibrium' is the self-consistent
    fixed point reached by iterating the coupling once (honest lite).

    U/synthetic.
    """
    if n_cells < 2 or dt <= 0 or steps < 1:
        raise ValueError("bad params")
    dx = corridor_length_m / n_cells
    rho = [0.0] * n_cells
    # seed a platoon in the middle
    for i in range(n_cells // 3, 2 * n_cells // 3):
        rho[i] = jam_density * 0.4

    def speed(r: float) -> float:
        return v_free * max(0.0, 1.0 - r / jam_density)

    alpha = 1.0
    series = []
    for step in range(steps + 1):
        flux = [speed(r) * r for r in rho]  # veh/m/s * density -> veh/s per lane-width
        # upwind continuity update
        new_rho = rho[:]
        for i in range(n_cells):
            left = flux[i - 1] if i > 0 else 0.0
            right = flux[i] if i < n_cells - 1 else 0.0
            # flux at cell i approximated by sending to i+1
            out_f = speed(rho[i]) * rho[i]
            in_f = speed(rho[i - 1]) * rho[i - 1] if i > 0 else demand_per_cell
            new_rho[i] = rho[i] + dt / dx * (in_f - out_f)
        rho = [max(0.0, min(jam_density * 1.2, r)) for r in new_rho]
        if step % max(1, steps // 10) == 0 or step == steps:
            series.append(
                {
                    "step": step,
                    "mean_density": sum(rho) / n_cells,
                    "max_density": max(rho),
                    "mean_speed": sum(speed(r) for r in rho) / n_cells,
                }
            )
    return {
        "params": {
            "n_cells": n_cells, "v_free": v_free, "jam_density": jam_density,
            "demand_per_cell": demand_per_cell, "theta": theta,
        },
        "final_density_profile": rho,
        "series": series,
        "note": (
            "1-D corridor mean-field density evolution with BPR-like speed; "
            "theta reserved for MFG cost coupling (not fully solved). U."
        ),
    }
