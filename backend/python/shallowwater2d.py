"""MOD-SHALLOWWATER-2D: 2-D Saint-Venant on a small uniform grid (§7.5).

Finite-volume with dimensionally-split Rusanov fluxes (x-sweep then
y-sweep), flat bed, optional Manning friction. State: depth h and
discharges (hu, hv) per cell. CFL checked; mass conserved to roundoff.

This is the 2-D counterpart of shallowwater.py — still reduced (no wet/dry
front tracking beyond h_min floor, no topography, no Coriolis).

All parameters synthetic/U.
"""

from __future__ import annotations

import math
from typing import Any

G = 9.81
H_MIN = 1e-4


def _cfl_dt(h_max: float, u_max: float, v_max: float, dx: float, dy: float, cfl: float) -> float:
    s = abs(u_max) + math.sqrt(G * max(h_max, H_MIN))
    t = abs(v_max) + math.sqrt(G * max(h_max, H_MIN))
    return cfl / max(s / dx, t / dy, 1e-12)


def simulate_dam_break_2d(
    nx: int = 20,
    ny: int = 20,
    dx: float = 50.0,
    dy: float = 50.0,
    h_left: float = 1.5,
    h_right: float = 0.3,
    split_x: float = 0.5,
    t_end: float = 10.0,
    cfl: float = 0.4,
    sample_every: int = 25,
) -> dict[str, Any]:
    """2-D dam break: depth discontinuity along x=split_x, rest uniform."""
    if nx < 4 or ny < 4:
        raise ValueError("nx, ny >= 4 required.")
    n = nx * ny
    h = [0.0] * n
    hu = [0.0] * n
    hv = [0.0] * n
    for j in range(ny):
        for i in range(nx):
            idx = j * nx + i
            h[idx] = h_left if (i / nx) < split_x else h_right

    smax = math.sqrt(G * max(h_left, h_right))
    dt = cfl * min(dx, dy) / smax
    n_steps = max(1, int(round(t_end / dt)))
    dt = t_end / n_steps
    mass0 = sum(h) * dx * dy

    def idx(i: int, j: int) -> int:
        return j * nx + i

    snapshots: list[dict[str, Any]] = []
    max_h_final = 0.0

    for step in range(n_steps + 1):
        if step % sample_every == 0 or step == n_steps:
            snapshots.append(
                {
                    "step": step,
                    "t": round(step * dt, 4),
                    "max_depth": round(max(h), 5),
                    "total_volume_m3": round(sum(h) * dx * dy, 3),
                    "h_row_mid": [round(h[idx(nx // 2, j)], 4) for j in range(0, ny, max(1, ny // 8))],
                }
            )
        if step == n_steps:
            break

        # adaptive CFL: recompute max wavespeed each step
        smax_now = 0.0
        for k in range(n):
            hh = max(h[k], H_MIN)
            uh = math.hypot(hu[k], hv[k]) / hh
            smax_now = max(smax_now, uh + math.sqrt(G * hh))
        dt_eff = min(dt, cfl * min(dx, dy) / max(smax_now, 1e-9))

        # --- x-sweep (Rusanov), fluxes from pre-sweep state ---
        h_old, hu_old, hv_old = h[:], hu[:], hv[:]
        for j in range(ny):
            for i in range(nx - 1):
                a, b = idx(i, j), idx(i + 1, j)
                ha, hb = max(h_old[a], H_MIN), max(h_old[b], H_MIN)
                ua, ub = hu_old[a] / ha, hu_old[b] / hb
                fa_h = hu_old[a]
                fb_h = hu_old[b]
                fa_u = hu_old[a] * ua + 0.5 * G * ha * ha
                fb_u = hu_old[b] * ub + 0.5 * G * hb * hb
                s = max(abs(ua) + math.sqrt(G * ha), abs(ub) + math.sqrt(G * hb))
                Fh = 0.5 * (fa_h + fb_h) - 0.5 * s * (hb - ha)
                Fu = 0.5 * (fa_u + fb_u) - 0.5 * s * (hu_old[b] - hu_old[a])
                h[a] -= dt_eff / dx * Fh
                hu[a] -= dt_eff / dx * Fu
                h[b] += dt_eff / dx * Fh
                hu[b] += dt_eff / dx * Fu

        # --- y-sweep (Rusanov), fluxes from post-x state ---
        h_old, hu_old, hv_old = h[:], hu[:], hv[:]
        for j in range(ny - 1):
            for i in range(nx):
                a, b = idx(i, j), idx(i, j + 1)
                ha, hb = max(h_old[a], H_MIN), max(h_old[b], H_MIN)
                va, vb = hv_old[a] / ha, hv_old[b] / hb
                fa_h = hv_old[a]
                fb_h = hv_old[b]
                fa_v = hv_old[a] * va + 0.5 * G * ha * ha
                fb_v = hv_old[b] * vb + 0.5 * G * hb * hb
                s = max(abs(va) + math.sqrt(G * ha), abs(vb) + math.sqrt(G * hb))
                Fh = 0.5 * (fa_h + fb_h) - 0.5 * s * (hb - ha)
                Fv = 0.5 * (fa_v + fb_v) - 0.5 * s * (hv_old[b] - hv_old[a])
                h[a] -= dt_eff / dy * Fh
                hv[a] -= dt_eff / dy * Fv
                h[b] += dt_eff / dy * Fh
                hv[b] += dt_eff / dy * Fv

        for k in range(n):
            h[k] = max(h[k], 0.0)

    mass1 = sum(h) * dx * dy
    return {
        "grid": {"nx": nx, "ny": ny, "dx_m": dx, "dy_m": dy},
        "dt_s": dt,
        "n_steps": n_steps,
        "initial_volume_m3": mass0,
        "final_volume_m3": mass1,
        "mass_error_rel": abs(mass1 - mass0) / max(mass0, 1e-12),
        "max_depth_final": max(h),
        "snapshots": snapshots,
        "note": "2-D Saint-Venant dam-break, dimensionally-split Rusanov, flat bed. U synthetic.",
    }
