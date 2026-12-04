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


def mpc_receding_horizon(
    depths: list[float],
    inflows_schedule: list[list[float]],
    areas: list[float],
    pump_capacity: float,
    dt: float,
    horizon: int = 6,
    n_controlled: int = 1,
    action_levels: tuple[float, ...] = (0.0, 1.0),
    max_depth: float = 1.0,
) -> dict[str, Any]:
    """Closed-loop MPC (spec 11.4): re-plan every control step, apply only
    the first action, advance one step, repeat for len(inflows_schedule).

    inflows_schedule[t] is the predicted per-cell inflow vector for step t
    (perfect-forecast demonstrator, U). Returns applied actions, realized
    depth trajectory and per-step objectives.
    """
    n = len(depths)
    if n_controlled > n:
        raise ValueError("n_controlled exceeds cells")
    if not inflows_schedule:
        raise ValueError("inflows_schedule must be non-empty.")
    if any(len(row) != n for row in inflows_schedule):
        raise ValueError("inflows_schedule rows must match n cells.")

    d = list(depths)
    traj = [list(d)]
    applied = []
    objectives = []
    for t, inflow_t in enumerate(inflows_schedule):
        # predicted inflows over the horizon starting at t
        future = [inflow_t] + [
            inflows_schedule[min(t + k, len(inflows_schedule) - 1)]
            for k in range(1, horizon)
        ]
        # evaluate each constant-action combo over the forecast directly
        # (constant action over horizon, first action applied each step)
        best = None
        for combo in itertools.product(action_levels, repeat=n_controlled):
            actions = [0.0] * n
            for i, frac in enumerate(combo):
                actions[i] = frac * pump_capacity
            dd = list(d)
            cost = 0.0
            for k, infl in enumerate(future):
                dd = [
                    max(0.0, dd[i] + (infl[i] - actions[i]) * dt / areas[i])
                    for i in range(n)
                ]
            cost = sum(dd[i] * areas[i] for i in range(n))
            cost += 1e6 * sum(
                max(0.0, dd[i] - max_depth) ** 2 * areas[i] for i in range(n)
            )
            if best is None or cost < best[0]:
                best = (cost, list(actions))
        act = best[1]
        applied.append(act)
        objectives.append(best[0])
        d = [
            max(0.0, d[i] + (inflow_t[i] - act[i]) * dt / areas[i])
            for i in range(n)
        ]
        traj.append(list(d))

    return {
        "actions_per_step": applied,
        "depth_trajectory": traj,
        "objectives": objectives,
        "final_depths": d,
        "note": ("Closed-loop MPC with perfect inflow forecast (U); constant "
                 "action over horizon, first action applied each step."),
    }
