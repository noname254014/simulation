"""MOD-SHALLOWWATER: 1-D Saint-Venant solver with hydrostatic reconstruction.

Finite-volume Rusanov solver for state (h, q) on a uniform grid. Bed
 elevation is a cell-centred field. Hydrostatic reconstruction and side-specific
pressure corrections preserve lake-at-rest states over non-flat beds.
The solver uses adaptive CFL stepping and reflective closed boundaries.
All default inputs are synthetic / uncalibrated.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

G = 9.81
H_DRY = 1.0e-8
NEGATIVE_DEPTH_TOL = 1.0e-10


def _finite(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be finite.")
    return result


def _physical_flux(h: float, q: float) -> tuple[float, float]:
    """Homogeneous Saint-Venant flux; bed source is handled well-balanced."""
    if h <= H_DRY:
        return 0.0, 0.0
    u = q / h
    return q, q * u + 0.5 * G * h * h


def _wavespeed(h: float, q: float) -> float:
    if h <= H_DRY:
        return 0.0
    return abs(q / h) + math.sqrt(G * h)


def _rusanov_hydrostatic_interface(
    h_left: float, q_left: float, z_left: float,
    h_right: float, q_right: float, z_right: float,
) -> tuple[float, float, float]:
    """Return mass flux, left momentum flux, right momentum flux.

    The hydrostatic reconstruction clips both free surfaces against the
    higher bed at the interface. Side-specific pressure corrections make
    the scheme exactly balanced for q=0 and constant free-surface elevation.
    """
    z_star = max(z_left, z_right)
    eta_left = z_left + h_left
    eta_right = z_right + h_right
    hs_left = max(0.0, eta_left - z_star)
    hs_right = max(0.0, eta_right - z_star)
    u_left = q_left / h_left if h_left > H_DRY else 0.0
    u_right = q_right / h_right if h_right > H_DRY else 0.0
    qs_left = u_left * hs_left
    qs_right = u_right * hs_right
    fl_h, fl_q = _physical_flux(hs_left, qs_left)
    fr_h, fr_q = _physical_flux(hs_right, qs_right)
    speed = max(_wavespeed(hs_left, qs_left), _wavespeed(hs_right, qs_right))
    mass_flux = 0.5 * (fl_h + fr_h) - 0.5 * speed * (hs_right - hs_left)
    momentum_flux = 0.5 * (fl_q + fr_q) - 0.5 * speed * (qs_right - qs_left)
    left_correction = 0.5 * G * (h_left * h_left - hs_left * hs_left)
    right_correction = 0.5 * G * (h_right * h_right - hs_right * hs_right)
    return mass_flux, momentum_flux + left_correction, momentum_flux + right_correction


def rusanov_step(
    h: list[float],
    q: list[float],
    dx: float,
    dt: float,
    bed: list[float] | None = None,
    friction_manning: float = 0.0,
) -> tuple[list[float], list[float]]:
    """Advance one conservative finite-volume step.

    ``h`` is water depth [m], ``q`` unit-width discharge [m2/s], ``bed``
    bed elevation [m], ``dx`` [m], ``dt`` [s]. Negative depths are rejected;
    they are never silently clipped to make an unstable update appear valid.
    """
    n = len(h)
    dx_value = _finite(dx, "dx")
    dt_value = _finite(dt, "dt")
    friction = _finite(friction_manning, "friction_manning")
    if n < 2 or len(q) != n:
        raise ValueError("h and q must have equal length >= 2.")
    if dx_value <= 0 or dt_value <= 0 or friction < 0:
        raise ValueError("dx and dt must be positive; friction_manning must be non-negative.")
    if bed is None:
        bed_values = [0.0] * n
    else:
        if len(bed) != n:
            raise ValueError("bed must have the same length as h and q.")
        bed_values = [_finite(v, f"bed[{i}]") for i, v in enumerate(bed)]
    depths = [_finite(v, f"h[{i}]") for i, v in enumerate(h)]
    discharges = [_finite(v, f"q[{i}]") for i, v in enumerate(q)]
    if any(v < 0 for v in depths):
        raise ValueError("Water depths must be non-negative.")

    new_h = list(depths)
    new_q = list(discharges)
    mass_flux = [0.0] * (n + 1)
    momentum_left = [0.0] * (n + 1)
    momentum_right = [0.0] * (n + 1)

    # Reflective ghost states at both closed boundaries.
    for face in range(n + 1):
        if face == 0:
            il, ir = 0, 0
            ql, qr = -discharges[0], discharges[0]
            zl = zr = bed_values[0]
        elif face == n:
            il, ir = n - 1, n - 1
            ql, qr = discharges[-1], -discharges[-1]
            zl = zr = bed_values[-1]
        else:
            il, ir = face - 1, face
            ql, qr = discharges[il], discharges[ir]
            zl, zr = bed_values[il], bed_values[ir]
        mf, ml, mr = _rusanov_hydrostatic_interface(
            depths[il], ql, zl, depths[ir], qr, zr
        )
        mass_flux[face] = mf
        momentum_left[face] = ml
        momentum_right[face] = mr

    for i in range(n):
        new_h[i] -= dt_value / dx_value * (mass_flux[i + 1] - mass_flux[i])
        new_q[i] -= dt_value / dx_value * (momentum_left[i + 1] - momentum_right[i])

    # Semi-implicit Manning friction source. n is the Manning roughness.
    if friction > 0.0:
        for i in range(n):
            if new_h[i] > H_DRY:
                denominator = 1.0 + G * dt_value * friction * friction * abs(new_q[i]) / (new_h[i] ** (7.0 / 3.0))
                new_q[i] /= denominator
            else:
                new_q[i] = 0.0

    if any(not math.isfinite(v) or v < -NEGATIVE_DEPTH_TOL for v in new_h):
        raise RuntimeError("SWE-1D positivity invariant failed; reduce timestep or refine grid.")
    new_h = [0.0 if -NEGATIVE_DEPTH_TOL <= v < 0 else v for v in new_h]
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
    """Flat-bed 1-D dam-break verification case with adaptive CFL stepping."""
    if isinstance(nx, bool) or not isinstance(nx, int) or nx < 4:
        raise ValueError("nx >= 4 required.")
    if isinstance(sample_every, bool) or not isinstance(sample_every, int) or sample_every < 1:
        raise ValueError("sample_every must be an integer >= 1.")
    length = _finite(length_m, "length_m")
    t_final = _finite(t_end, "t_end")
    cfl_value = _finite(cfl, "cfl")
    left = _finite(h_left, "h_left")
    right = _finite(h_right, "h_right")
    if length <= 0 or t_final <= 0 or not 0 < cfl_value <= 0.9 or left <= 0 or right <= 0:
        raise ValueError("Require positive length/time/depths and 0 < cfl <= 0.9.")

    dx = length / nx
    h = [left if i < nx // 2 else right for i in range(nx)]
    q = [0.0] * nx
    bed = [0.0] * nx
    initial_volume_per_width = math.fsum(h) * dx
    elapsed = 0.0
    step = 0
    min_dt = math.inf
    max_dt = 0.0
    snapshots: list[dict[str, Any]] = []

    def record() -> dict[str, Any]:
        return {
            "step": step,
            "t_s": round(elapsed, 9),
            "h": [round(v, 8) for v in h],
            "q": [round(v, 8) for v in q],
        }

    snapshots.append(record())
    while elapsed < t_final - 1e-10:
        wave = max((_wavespeed(h[i], q[i]) for i in range(nx)), default=0.0)
        dt_cfl = cfl_value * dx / max(wave, 1e-12)
        dt = min(dt_cfl, t_final - elapsed)
        if not math.isfinite(dt) or dt <= 1e-12:
            raise RuntimeError("SWE-1D adaptive timestep became invalid.")
        min_dt = min(min_dt, dt)
        max_dt = max(max_dt, dt)
        h, q = rusanov_step(h, q, dx, dt, bed)
        elapsed += dt
        if t_final - elapsed <= 1e-10:
            elapsed = t_final
        step += 1
        if step % sample_every == 0 or elapsed >= t_final:
            snapshots.append(record())

    final_volume_per_width = math.fsum(h) * dx
    return {
        "model": "1d_saint_venant_hydrostatic_rusanov_flat_bed",
        "dx_m": dx,
        "time": {"requested_end_s": t_final, "actual_end_s": elapsed, "steps": step, "min_dt_s": min_dt, "max_dt_s": max_dt, "cfl": cfl_value},
        "initial_volume_m2": initial_volume_per_width,
        "final_volume_m2": final_volume_per_width,
        "mass_error_rel": abs(final_volume_per_width - initial_volume_per_width) / max(initial_volume_per_width, 1e-12),
        "max_depth_final": max(h),
        "min_depth_final": min(h),
        "final_depths_m": [round(v, 8) for v in h],
        "final_discharge_m2_s": [round(v, 8) for v in q],
        "snapshots": snapshots,
        "boundary_condition": "reflective_closed",
        "limitations": ["flat-bed dam-break validation case", "synthetic parameters", "not a river or urban flood prediction"],
    }
