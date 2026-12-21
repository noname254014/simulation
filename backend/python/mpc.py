"""MOD-OPT: receding-horizon MPC for a single pump/flood gate (§11.4, simplified).

Brute-force MPC: at each control step choose the binary/continuous action that
minimizes predicted flood volume/depth over horizon H, apply first action,
re-plan. State = list of cell water depths; action = pump on/off or gate
opening fraction.

This is a deliberately simple demonstrator (U): one controlled asset, linear
storage dynamics depth_next = depth + (inflow - outflow)*dt/area.
"""

from __future__ import annotations

import itertools
from typing import Any


def simulate_depths(
    depths: list[float],
    inflows: list[float],   # per-cell inflow m^3/s, len = n_cells
    areas: list[float],     # m^2
    actions: list[float],   # pump flow per cell (m^3/s), already includes on/off
    dt: float,
    steps: int,
) -> list[list[float]]:
    """Roll forward depths; returns trajectory including initial state."""
    if not (len(depths) == len(inflows) == len(areas) == len(actions)):
        raise ValueError("inconsistent dimensions")
    traj = [list(depths)]
    d = list(depths)
    for _ in range(steps):
        d = [
            max(0.0, d[i] + (inflows[i] - actions[i]) * dt / areas[i])
            for i in range(len(d))
        ]
        traj.append(list(d))
    return traj


def mpc_control(
    depths: list[float],
    inflows: list[float],
    areas: list[float],
    pump_capacity: float,   # m^3/s max per controlled cell
    dt: float,
    horizon: int = 6,
    n_controlled: int = 1,
    action_levels: tuple[float, ...] = (0.0, 1.0),
    max_depth: float = 1.0,
) -> dict[str, Any]:
    """One MPC step: choose actions for the first `n_controlled` cells.

    Objective: minimize total flooded volume (depth*area) at end of horizon,
    with quadratic penalty for exceeding max_depth.
    Returns chosen actions and predicted trajectory.
    """
    n = len(depths)
    if n_controlled > n:
        raise ValueError("n_controlled exceeds cells")
    best = None
    for combo in itertools.product(action_levels, repeat=n_controlled):
        actions = [0.0] * n
        for i, frac in enumerate(combo):
            actions[i] = frac * pump_capacity
        traj = simulate_depths(depths, inflows, areas, actions, dt, horizon)
        final = traj[-1]
        cost = sum(final[i] * areas[i] for i in range(n))
        cost += 1e6 * sum(max(0.0, final[i] - max_depth) ** 2 * areas[i] for i in range(n))
        if best is None or cost < best[0]:
            best = (cost, list(actions), traj)
    return {
        "actions": best[1],
        "predicted_final_depths": best[2][-1],
        "objective": best[0],
        "note": "Brute-force MPC, single-step; U simplification of §11.4.",
    }
