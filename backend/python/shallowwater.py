"""MOD-SHALLOWWATER: 1-D Saint-Venant dam-break solver (§7.5, reduced).

Finite-volume update with Rusanov (local Lax-Friedrichs) fluxes on a
staggered-free uniform grid. State per cell: water depth h and discharge
q = h*u. Includes dry-bed handling (h floored at h_min), CFL check, and
mass conservation reporting. This is the reduced 1-D form of the spec's
shallow-water requirement — 2-D SWE remains deferred.

All parameters synthetic/U.
"""

from __future__ import annotations

import math
from typing import Any

G = 9.81
H_MIN = 1e-4


def _flux(h: float, q: float, bed_slope: float = 0.0) -> tuple[float, float]:
    """Physical fluxes (mass, momentum) for Saint-Venant."""
    h = max(h, H_MIN)
    u = q / h
    return q, q * u + 0.5 * G * h * h - bed_slope * h * h / 2.0


def _wavespeed(h: float, q: float) -> float:
    h = max(h, H_MIN)
    return abs(q / h) + math.sqrt(G * h)


def rusanov_step(
    h: list[float],
    q: list[float],
    dx: float,
    dt: float,
    bed: list[float] | None = None,
    friction_manning: float = 0.0,
) -> tuple[list[float], list[float]]:
    """One explicit finite-volume step with Rusanov numerical flux."""
    n = len(h)
    if bed is None:
        bed = [0.0] * n
    if not (len(h) == len(q) == len(bed)):
        raise ValueError("h, q, bed must have equal length.")
    new_h = list(h)
    new_q = list(q)
    for face in range(n + 1):
        il = max(0, min(n - 1, face - 1))
        ir = max(0, min(n - 1, face))
        hl, ql = max(h[il], H_MIN), q[il]
        hr, qr = max(h[ir], H_MIN), q[ir]
        fl_m, fl_p = _flux(hl, ql, bed[il])
        fr_m, fr_p = _flux(hr, qr, bed[ir])
        smax = max(_wavespeed(hl, ql), _wavespeed(hr, qr))
        # Rusanov flux at this face
        Fm = 0.5 * (fl_m + fr_m) - 0.5 * smax * (hr - hl)
        Fp = 0.5 * (fl_p + fr_p) - 0.5 * smax * (qr - ql)
        if face > 0:
            i = face - 1
            new_h[i] -= dt / dx * Fm
            new_q[i] -= dt / dx * Fp
        if face < n:
            i = face
            new_h[i] += dt / dx * Fm
            new_q[i] += dt / dx * Fp
    if friction_manning > 0.0:
        for i in range(n):
            hh = max(new_h[i], H_MIN)
            new_q[i] -= dt * friction_manning * new_q[i] * abs(new_q[i]) / (hh ** (7.0 / 3.0))
    for i in range(n):
        new_h[i] = max(new_h[i], 0.0)
    return new_h, new_q


def simulate_dam_break(
    length_m: float = 1000.0,
    nx: int = 100,
    h_left: float = 2.0,
    h_right: float = 0.5,
    t_end: float = 20.0,
    cfl: float = 0.4,
    sample_every: int = 20,
) -> dict[str, Any]:
    """Dam-break: left half at h_left, right half at h_right, flat bed."""
    if nx < 4:
        raise ValueError("nx >= 4 required.")
    dx = length_m / nx
    h = [h_left if i < nx // 2 else h_right for i in range(nx)]
    q = [0.0] * nx
    bed = [0.0] * nx
    # initial max wavespeed for CFL
    smax0 = math.sqrt(G * max(h_left, h_right))
    dt = cfl * dx / smax0
    n_steps = int(round(t_end / dt))
    dt = t_end / n_steps
    mass0 = sum(h) * dx
    snapshots: list[dict[str, Any]] = []
    for step in range(n_steps + 1):
        if step % sample_every == 0:
            snapshots.append(
                {
                    "step": step,
                    "t": step * dt,
                    "h": [round(v, 5) for v in h],
                    "q": [round(v, 4) for v in q],
                }
            )
        if step == n_steps:
            break
        h, q = rusanov_step(h, q, dx, dt, bed)
    mass1 = sum(h) * dx
    return {
        "dx_m": dx,
        "dt_s": dt,
        "n_steps": n_steps,
        "initial_mass_m2": mass0,
        "final_mass_m2": mass1,
        "mass_error_rel": abs(mass1 - mass0) / max(mass0, 1e-12),
        "max_depth_final": max(h),
        "min_depth_final": min(h),
        "snapshots": snapshots,
        "note": "1-D Saint-Venant dam-break, Rusanov flux, flat bed. U synthetic.",
    }
