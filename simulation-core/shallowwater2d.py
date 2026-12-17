"""MOD-SHALLOWWATER-2D: conservative 2-D Saint-Venant dam-break prototype.

Finite-volume, dimensionally split Rusanov fluxes on a uniform rectangular
grid with closed (reflective/no-flux) outer boundaries. The time integrator
uses an adaptive CFL step and records the *actual* simulation time. State is
water depth h [m] and unit-width discharges hu, hv [m2/s].

This remains a flat-bed, synthetic benchmark: no terrain source term, rainfall,
infiltration, drainage, or calibrated wet/dry front model. It is not a city
flood solver. The full depth grid is returned for downstream visualization.
"""

from __future__ import annotations

import math
from typing import Any

G = 9.81
H_MIN = 1e-4


def _finite_positive(name: str, value: float) -> float:
    value = float(value)
    if not math.isfinite(value) or value <= 0.0:
        raise ValueError(f"{name} must be finite and positive.")
    return value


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
    """Run a 2-D dam-break with adaptive CFL stepping and closed boundaries."""
    if isinstance(nx, bool) or isinstance(ny, bool) or int(nx) != nx or int(ny) != ny or nx < 4 or ny < 4:
        raise ValueError("nx and ny must be integers >= 4.")
    if isinstance(sample_every, bool) or int(sample_every) != sample_every or sample_every < 1:
        raise ValueError("sample_every must be an integer >= 1.")
    dx = _finite_positive("dx", dx)
    dy = _finite_positive("dy", dy)
    t_end = _finite_positive("t_end", t_end)
    h_left = float(h_left)
    h_right = float(h_right)
    split_x = float(split_x)
    cfl = float(cfl)
    if not math.isfinite(h_left) or not math.isfinite(h_right) or h_left <= 0 or h_right <= 0:
        raise ValueError("Initial depths must be finite and positive.")
    if not math.isfinite(split_x) or not 0.0 < split_x < 1.0:
        raise ValueError("split_x must lie strictly between zero and one.")
    if not math.isfinite(cfl) or not 0.0 < cfl <= 0.5:
        raise ValueError("cfl must be in (0, 0.5].")

    nx, ny = int(nx), int(ny)
    n = nx * ny
    h = [h_left if (i / nx) < split_x else h_right for _j in range(ny) for i in range(nx)]
    hu = [0.0] * n
    hv = [0.0] * n

    def idx(i: int, j: int) -> int:
        return j * nx + i

    def snapshot(step: int, elapsed: float) -> dict[str, Any]:
        return {
            "step": step,
            "t_s": round(elapsed, 9),
            "t": round(elapsed, 9),
            "max_depth": max(h),
            "max_depth_m": max(h),
            "total_volume_m3": math.fsum(h) * dx * dy,
            "depths_m": [round(value, 8) for value in h],
        }

    mass0 = math.fsum(h) * dx * dy
    snapshots = [snapshot(0, 0.0)]
    elapsed = 0.0
    step = 0
    min_dt = math.inf
    max_dt = 0.0
    max_cfl_observed = 0.0

    while elapsed < t_end - 1e-12:
        wave_max = 0.0
        for k in range(n):
            depth = max(h[k], H_MIN)
            u = hu[k] / depth
            v = hv[k] / depth
            wave_max = max(wave_max, abs(u) + math.sqrt(G * depth), abs(v) + math.sqrt(G * depth))
        dt_cfl = cfl * min(dx, dy) / max(wave_max, 1e-12)
        dt = min(dt_cfl, t_end - elapsed)
        if not math.isfinite(dt) or dt <= 0.0:
            raise RuntimeError("Adaptive SWE timestep became invalid.")
        min_dt = min(min_dt, dt)
        max_dt = max(max_dt, dt)
        max_cfl_observed = max(max_cfl_observed, wave_max * dt / min(dx, dy))

        # X sweep: equal and opposite interface fluxes; closed outer boundaries.
        h0, hu0, hv0 = h[:], hu[:], hv[:]
        for j in range(ny):
            for i in range(nx - 1):
                a, b = idx(i, j), idx(i + 1, j)
                ha, hb = max(h0[a], H_MIN), max(h0[b], H_MIN)
                ua, ub = hu0[a] / ha, hu0[b] / hb
                sa = abs(ua) + math.sqrt(G * ha)
                sb = abs(ub) + math.sqrt(G * hb)
                speed = max(sa, sb)
                f_h = 0.5 * (hu0[a] + hu0[b]) - 0.5 * speed * (h0[b] - h0[a])
                f_m = 0.5 * (hu0[a] * ua + 0.5 * G * ha * ha + hu0[b] * ub + 0.5 * G * hb * hb) - 0.5 * speed * (hu0[b] - hu0[a])
                h[a] -= dt / dx * f_h
                h[b] += dt / dx * f_h
                hu[a] -= dt / dx * f_m
                hu[b] += dt / dx * f_m

        # Y sweep from the post-X state.
        h0, hu0, hv0 = h[:], hu[:], hv[:]
        for j in range(ny - 1):
            for i in range(nx):
                a, b = idx(i, j), idx(i, j + 1)
                ha, hb = max(h0[a], H_MIN), max(h0[b], H_MIN)
                va, vb = hv0[a] / ha, hv0[b] / hb
                speed = max(abs(va) + math.sqrt(G * ha), abs(vb) + math.sqrt(G * hb))
                f_h = 0.5 * (hv0[a] + hv0[b]) - 0.5 * speed * (h0[b] - h0[a])
                f_m = 0.5 * (hv0[a] * va + 0.5 * G * ha * ha + hv0[b] * vb + 0.5 * G * hb * hb) - 0.5 * speed * (hv0[b] - hv0[a])
                h[a] -= dt / dy * f_h
                h[b] += dt / dy * f_h
                hv[a] -= dt / dy * f_m
                hv[b] += dt / dy * f_m

        # Positivity is checked, not silently repaired: clipping would create
        # water and violate the finite-volume conservation contract.
        if any((not math.isfinite(value)) or value < -1e-10 for value in h):
            raise RuntimeError("SWE positivity invariant failed; reduce CFL or refine the grid.")
        h = [max(0.0, value) for value in h]
        elapsed += dt
        step += 1
        if step % int(sample_every) == 0 or elapsed >= t_end - 1e-12:
            snapshots.append(snapshot(step, min(elapsed, t_end)))

    mass1 = math.fsum(h) * dx * dy
    mass_error = abs(mass1 - mass0) / max(mass0, 1e-12)
    return {
        "model": "2d_saint_venant_split_rusanov_flat_bed",
        "grid": {"nx": nx, "ny": ny, "dx_m": dx, "dy_m": dy, "cell_order": "row-major-yx"},
        "time": {"requested_end_s": t_end, "actual_end_s": elapsed, "steps": step, "min_dt_s": min_dt, "max_dt_s": max_dt, "cfl": cfl, "max_cfl_observed": max_cfl_observed},
        "initial_volume_m3": mass0,
        "final_volume_m3": mass1,
        "mass_error_rel": mass_error,
        "max_depth_final": max(h),
        "max_depth_final_m": max(h),
        "dt_s": max_dt,
        "n_steps": step,
        "final_depths_m": [round(value, 8) for value in h],
        "snapshots": snapshots,
        "boundary_condition": "closed_no_flux",
        "limitations": ["flat bed", "synthetic dam-break", "no rainfall/infiltration/drainage", "no calibrated urban wet-dry front", "not georeferenced"],
    }


# ---------------------------------------------------------------------------
# Batch 21 (B43): corrected closed-boundary variant.  The legacy function above
# is kept byte-for-byte so that analysis.py keeps its behaviour; use this one
# for new work.
# ---------------------------------------------------------------------------

def _rusanov_face(hl: float, ml: float, tl: float, hr: float, mr: float, tr: float) -> tuple[float, float, float]:
    """Rusanov flux across one face for the state (h, m, t).

    ``m`` is the momentum component normal to the face and ``t`` the tangential
    one.  The flux of ``t`` is the transverse advection ``m*t/h`` that the legacy
    split scheme omitted.  The pressure term uses the true depth (no floor).
    """
    he_l = max(hl, H_MIN)
    he_r = max(hr, H_MIN)
    ul = ml / he_l
    ur = mr / he_r
    speed = max(abs(ul) + math.sqrt(G * he_l), abs(ur) + math.sqrt(G * he_r))
    f_h = 0.5 * (ml + mr) - 0.5 * speed * (hr - hl)
    f_m = 0.5 * (ml * ul + 0.5 * G * hl * hl + mr * ur + 0.5 * G * hr * hr) - 0.5 * speed * (mr - ml)
    f_t = 0.5 * (tl * ul + tr * ur) - 0.5 * speed * (tr - tl)
    return f_h, f_m, f_t


def _sweep_closed(
    h: list[float],
    m: list[float],
    t: list[float],
    n_lines: int,
    length: int,
    line_stride: int,
    cell_stride: int,
    spacing: float,
    dt: float,
) -> None:
    """One 1-D Rusanov sweep along every line, with reflective wall ghost cells.

    The wall face uses the mirrored state ``(h, -m, t)``: zero mass flux, the
    full hydrostatic pressure ``g h^2 / 2`` on the normal momentum, zero
    tangential flux.  Omitting that pressure is exactly the legacy defect B43.
    """
    lam = dt / spacing
    for line in range(n_lines):
        base = line * line_stride
        faces: list[tuple[float, float, float]] = []
        k0 = base
        faces.append(_rusanov_face(h[k0], -m[k0], t[k0], h[k0], m[k0], t[k0]))
        for c in range(length - 1):
            a = base + c * cell_stride
            b = a + cell_stride
            faces.append(_rusanov_face(h[a], m[a], t[a], h[b], m[b], t[b]))
        kl = base + (length - 1) * cell_stride
        faces.append(_rusanov_face(h[kl], m[kl], t[kl], h[kl], -m[kl], t[kl]))
        for c in range(length):
            k = base + c * cell_stride
            h[k] -= lam * (faces[c + 1][0] - faces[c][0])
            m[k] -= lam * (faces[c + 1][1] - faces[c][1])
            t[k] -= lam * (faces[c + 1][2] - faces[c][2])


def simulate_dam_break_2d_closed(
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
    """Flat-bed 2-D dam break with correct closed walls and no depth repair.

    Differences from :func:`simulate_dam_break_2d` (B43):

    * wall faces carry the hydrostatic pressure flux (reflective ghost cell), so
      a lake at rest stays at rest (legacy: h=1 m became 1.33 m near the walls);
    * both sweeps share one code path and advect the tangential momentum;
    * the sweep order alternates every step to remove a fixed directional bias;
    * a negative depth raises ``RuntimeError`` - nothing is clipped or snapped,
      and the result reports ``positivity.repaired_cells == 0``.

    For ``cfl <= 0.5`` the Rusanov depth update is a convex combination of
    non-negative states, so valid input never trips the positivity check.
    A y-uniform problem reproduces ``shallowwater.simulate_dam_break`` row by
    row (same dt law) up to round-off.
    """
    if isinstance(nx, bool) or isinstance(ny, bool) or int(nx) != nx or int(ny) != ny or nx < 4 or ny < 4:
        raise ValueError("nx and ny must be integers >= 4.")
    if isinstance(sample_every, bool) or int(sample_every) != sample_every or sample_every < 1:
        raise ValueError("sample_every must be an integer >= 1.")
    dx = _finite_positive("dx", dx)
    dy = _finite_positive("dy", dy)
    t_end = _finite_positive("t_end", t_end)
    h_left = float(h_left)
    h_right = float(h_right)
    split_x = float(split_x)
    cfl = float(cfl)
    if not math.isfinite(h_left) or not math.isfinite(h_right) or h_left <= 0 or h_right <= 0:
        raise ValueError("Initial depths must be finite and positive.")
    if not math.isfinite(split_x) or not 0.0 < split_x < 1.0:
        raise ValueError("split_x must lie strictly between zero and one.")
    if not math.isfinite(cfl) or not 0.0 < cfl <= 0.5:
        raise ValueError("cfl must be in (0, 0.5].")

    nx, ny = int(nx), int(ny)
    n = nx * ny
    h = [h_left if (i / nx) < split_x else h_right for _j in range(ny) for i in range(nx)]
    hu = [0.0] * n
    hv = [0.0] * n
    area = dx * dy
    mass0 = math.fsum(h) * area
    elapsed = 0.0
    step = 0
    min_dt = math.inf
    max_dt = 0.0
    max_cfl_observed = 0.0
    min_depth_seen = min(h)

    def snapshot(at_step: int, at_time: float) -> dict[str, Any]:
        return {
            "step": at_step,
            "t_s": round(at_time, 9),
            "t": round(at_time, 9),
            "max_depth": max(h),
            "max_depth_m": max(h),
            "total_volume_m3": math.fsum(h) * area,
            "depths_m": [round(value, 8) for value in h],
        }

    snapshots = [snapshot(0, 0.0)]
    while elapsed < t_end - 1e-12:
        wave_max = 0.0
        for k in range(n):
            depth = max(h[k], H_MIN)
            c = math.sqrt(G * depth)
            wave_max = max(wave_max, abs(hu[k] / depth) + c, abs(hv[k] / depth) + c)
        dt = min(cfl * min(dx, dy) / max(wave_max, 1e-12), t_end - elapsed)
        if not math.isfinite(dt) or dt <= 0.0:
            raise RuntimeError("Adaptive SWE timestep became invalid.")
        min_dt = min(min_dt, dt)
        max_dt = max(max_dt, dt)
        max_cfl_observed = max(max_cfl_observed, wave_max * dt / min(dx, dy))

        if step % 2 == 0:
            _sweep_closed(h, hu, hv, ny, nx, nx, 1, dx, dt)
            _sweep_closed(h, hv, hu, nx, ny, 1, nx, dy, dt)
        else:
            _sweep_closed(h, hv, hu, nx, ny, 1, nx, dy, dt)
            _sweep_closed(h, hu, hv, ny, nx, nx, 1, dx, dt)

        lowest = min(h)
        if (not all(math.isfinite(value) for value in h)) or lowest < 0.0:
            raise RuntimeError("SWE positivity invariant failed; reduce CFL or refine the grid.")
        min_depth_seen = min(min_depth_seen, lowest)
        elapsed += dt
        step += 1
        if step % int(sample_every) == 0 or elapsed >= t_end - 1e-12:
            snapshots.append(snapshot(step, min(elapsed, t_end)))

    mass1 = math.fsum(h) * area
    return {
        "model": "2d_saint_venant_split_rusanov_flat_bed_closed_walls",
        "grid": {"nx": nx, "ny": ny, "dx_m": dx, "dy_m": dy, "cell_order": "row-major-yx"},
        "time": {
            "requested_end_s": t_end,
            "actual_end_s": elapsed,
            "steps": step,
            "min_dt_s": min_dt,
            "max_dt_s": max_dt,
            "cfl": cfl,
            "max_cfl_observed": max_cfl_observed,
        },
        "initial_volume_m3": mass0,
        "final_volume_m3": mass1,
        "mass_error_rel": abs(mass1 - mass0) / max(mass0, 1e-12),
        "positivity": {"min_depth_seen_m": min_depth_seen, "repaired_cells": 0, "repaired_volume_m3": 0.0},
        "max_depth_final": max(h),
        "max_depth_final_m": max(h),
        "dt_s": max_dt,
        "n_steps": step,
        "final_depths_m": [round(value, 8) for value in h],
        "final_hu_m2_s": [round(value, 8) for value in hu],
        "final_hv_m2_s": [round(value, 8) for value in hv],
        "snapshots": snapshots,
        "boundary_condition": "closed_no_flux_with_wall_pressure",
        "limitations": [
            "flat bed",
            "synthetic dam-break",
            "no rainfall/infiltration/drainage",
            "no calibrated urban wet-dry front",
            "first-order in space, Lie-split in time",
            "not georeferenced",
        ],
    }
