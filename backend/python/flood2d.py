"""MOD-HYD (T2 simplified): 2-D flood diffusion on a shallow grid.

Implements a linear diffusion-wave style update for water depth h on a
rectangular grid (section 7.5 simplified):

    dh/dt = D * laplacian(h) + P(t) - L(h)

with explicit FTCS time stepping, zero-flux (Neumann) boundaries, and a
diffusion number stability check dt <= dx^2 / (4D). This is a reduced
model: it smooths and routes ponded water but does NOT solve the full
shallow-water equations (no momentum/advection terms). All inputs are
synthetic.
"""

from __future__ import annotations

import math
from typing import Any, Sequence


def simulate_diffusion(
    initial_depth_m: Sequence[Sequence[float]],
    *,
    cell_size_m: float,
    diffusion_m2_per_s: float,
    time_step_s: float,
    duration_s: float,
    rainfall_m_per_s: float | Sequence[Sequence[float]] = 0.0,
    infiltration_m_per_s: float = 0.0,
    drainage_m_per_s: float = 0.0,
    record_every: int = 1,
) -> dict[str, Any]:
    """Run the simplified 2-D diffusion model and return depth snapshots.

    Parameters
    ----------
    initial_depth_m : rows x cols grid of initial depths (m).
    cell_size_m     : grid spacing dx = dy (m).
    diffusion_m2_per_s : effective hydraulic diffusivity D (m^2/s).
    time_step_s     : explicit step dt (s); must satisfy dt <= dx^2/(4D).
    duration_s      : total simulated time (s).
    rainfall_m_per_s : uniform rate or per-step grid of rates (m/s).
    infiltration_m_per_s : loss rate applied where h > 0 (m/s).
    drainage_m_per_s    : linear drainage coefficient per unit depth (1/s).
    record_every    : store every Nth step.
    """
    grid = [[float(v) for v in row] for row in initial_depth_m]
    if not grid or not grid[0] or any(len(r) != len(grid[0]) for r in grid):
        raise ValueError("initial_depth_m must be a non-empty rectangular grid.")
    rows, cols = len(grid), len(grid[0])
    dx = float(cell_size_m)
    D = float(diffusion_m2_per_s)
    dt = float(time_step_s)
    total = float(duration_s)
    infil = float(infiltration_m_per_s)
    drain = float(drainage_m_per_s)
    if dx <= 0 or D < 0 or dt <= 0 or total < 0 or infil < 0 or drain < 0:
        raise ValueError("Invalid grid/physics parameters.")
    if D > 0 and dt > dx * dx / (4.0 * D):
        raise ValueError(
            f"Unstable step: dt={dt} exceeds dx^2/(4D)={dx*dx/(4*D):.6g}."
        )
    if record_every < 1:
        raise ValueError("record_every must be >= 1.")

    def rain_at(step_index: int) -> float | list[list[float]]:
        if isinstance(rainfall_m_per_s, (int, float)):
            return float(rainfall_m_per_s)
        return rainfall_m_per_s[min(step_index, len(rainfall_m_per_s) - 1)]

    steps = int(round(total / dt))
    snapshots: list[dict[str, Any]] = []
    total_volume0 = sum(sum(row) for row in grid) * dx * dx

    def snapshot(step: int, h: list[list[float]]) -> None:
        volume = sum(sum(row) for row in h) * dx * dx
        snapshots.append(
            {
                "step": step,
                "time_s": step * dt,
                "max_depth_m": max(max(row) for row in h),
                "mean_depth_m": volume / (rows * cols * dx * dx),
                "volume_m3": volume,
                "grid": [list(r) for r in h],
            }
        )

    snapshot(0, grid)
    for step in range(1, steps + 1):
        rain = rain_at(step - 1)
        new = [row[:] for row in grid]
        for i in range(rows):
            for j in range(cols):
                h = grid[i][j]
                # Neumann boundaries: missing neighbours mirror the centre.
                hc = grid[i][j]
                hl = grid[i][j - 1] if j > 0 else hc
                hr = grid[i][j + 1] if j < cols - 1 else hc
                hu = grid[i - 1][j] if i > 0 else hc
                hd = grid[i + 1][j] if i < rows - 1 else hc
                lap = (hl + hr + hu + hd - 4.0 * hc) / (dx * dx)
                source = rain[i][j] if isinstance(rain, list) else rain
                loss = 0.0
                if h > 0:
                    loss = infil + drain * h
                new[i][j] = h + dt * (D * lap + source - loss)
                if new[i][j] < 0:
                    new[i][j] = 0.0
        grid = new
        if step % record_every == 0 or step == steps:
            snapshot(step, grid)

    final_volume = snapshots[-1]["volume_m3"]
    return {
        "rows": rows,
        "cols": cols,
        "cell_size_m": dx,
        "diffusion_m2_per_s": D,
        "time_step_s": dt,
        "steps": steps,
        "initial_volume_m3": total_volume0,
        "final_volume_m3": final_volume,
        "volume_change_m3": final_volume - total_volume0,
        "snapshots": snapshots,
        "model": "linear_diffusion_wave_simplified",
        "limitations": (
            "Reduced 2-D diffusion model: no advection/momentum terms, "
            "no street-level coupling; synthetic parameters only."
        ),
    }


def steady_state_excess_check(
    grid: Sequence[Sequence[float]],
) -> dict[str, Any]:
    """Sanity metrics for a depth grid: non-negativity and mass stats."""
    flat = [float(v) for row in grid for v in row]
    if not flat or any(not math.isfinite(v) or v < 0 for v in flat):
        raise ValueError("Depth grid must contain finite non-negative values.")
    return {
        "cells": len(flat),
        "total_depth_m": sum(flat),
        "max_depth_m": max(flat),
        "wet_fraction": sum(1 for v in flat if v > 0) / len(flat),
    }
