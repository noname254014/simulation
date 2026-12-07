"""MOD-SWE2D: 2-D shallow-water equations on terrain (doc 02 section 7.5, full version).

Finite-volume scheme on a uniform rectangular grid, vectorised with NumPy:

* unknowns per cell: depth ``h`` and discharges ``qx = h u``, ``qy = h v``; bed level ``z``
* **hydrostatic reconstruction** of Audusse et al. (2004) with a Rusanov (local
  Lax-Friedrichs) flux -> well balanced ("lake at rest" is preserved to round-off, also
  across partly dry bumps), positivity-preserving under the CFL limit
* wet/dry cells: velocity is zero below ``h_dry``; no depth is created by the scheme
* Manning friction treated semi-implicitly, rain and infiltration, point inflows
* wall (reflective) or open (free outflow, no inflow) boundaries, optional dike breach at a given time
* adaptive time step ``dt = cfl / max((|u|+c)/dx + (|v|+c)/dy)``; frames are written exactly at
  the requested times
* exact volume ledger: ``V_end - V_0 = rain + inflow - infiltration - boundary outflow``

All terrain data and parameters used by the demo scene are synthetic (label U).
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np

G = 9.81
H_DRY = 1e-4
SIDES = ("west", "east", "south", "north")


class SWE2DError(ValueError):
    """Invalid solver input or a failed run."""


def _velocity(q: np.ndarray, h: np.ndarray, h_dry: float) -> np.ndarray:
    return np.where(h > h_dry, q / np.maximum(h, h_dry), 0.0)


def _pad(h: np.ndarray, qx: np.ndarray, qy: np.ndarray, z: np.ndarray, bc: Sequence[str]):
    hp = np.pad(h, 1, mode="edge")
    qxp = np.pad(qx, 1, mode="edge")
    qyp = np.pad(qy, 1, mode="edge")
    zp = np.pad(z, 1, mode="edge")
    west, east, south, north = bc
    if west == "wall":
        qxp[:, 0] = -qxp[:, 1]
    if east == "wall":
        qxp[:, -1] = -qxp[:, -2]
    if south == "wall":
        qyp[0, :] = -qyp[1, :]
    if north == "wall":
        qyp[-1, :] = -qyp[-2, :]
    # "open" = free outflow, inflow blocked: the ghost copies the edge state when the flow leaves
    # the domain and mirrors it (wall) when it would enter, so a boundary never imports water.
    if west == "open":
        qxp[:, 0] = -np.abs(qxp[:, 1])
    if east == "open":
        qxp[:, -1] = np.abs(qxp[:, -2])
    if south == "open":
        qyp[0, :] = -np.abs(qyp[1, :])
    if north == "open":
        qyp[-1, :] = np.abs(qyp[-2, :])
    return hp, qxp, qyp, zp


def _directional_fluxes(hp, qn, qt, zp, h_dry):
    """Fluxes through the faces normal to axis 1 for the interior rows of padded arrays.

    Returns (F_h, F_normal_momentum, F_tangential_momentum, corr_left, corr_right, max_speed).
    """
    hl, hr = hp[1:-1, :-1], hp[1:-1, 1:]
    zl, zr = zp[1:-1, :-1], zp[1:-1, 1:]
    qnl, qnr = qn[1:-1, :-1], qn[1:-1, 1:]
    qtl, qtr = qt[1:-1, :-1], qt[1:-1, 1:]
    ul, ur = _velocity(qnl, hl, h_dry), _velocity(qnr, hr, h_dry)
    vl, vr = _velocity(qtl, hl, h_dry), _velocity(qtr, hr, h_dry)
    zm = np.maximum(zl, zr)
    hls = np.maximum(0.0, hl + zl - zm)  # hydrostatic reconstruction
    hrs = np.maximum(0.0, hr + zr - zm)
    qls, qrs = hls * ul, hrs * ur
    a = np.maximum(np.abs(ul) + np.sqrt(G * hls), np.abs(ur) + np.sqrt(G * hrs))
    f_h = 0.5 * (qls + qrs) - 0.5 * a * (hrs - hls)
    f_n = 0.5 * (qls * ul + 0.5 * G * hls ** 2 + qrs * ur + 0.5 * G * hrs ** 2) - 0.5 * a * (qrs - qls)
    f_t = 0.5 * (qls * vl + qrs * vr) - 0.5 * a * (hrs * vr - hls * vl)
    corr_l = 0.5 * G * (hl ** 2 - hls ** 2)  # added to the flux seen by the left cell
    corr_r = 0.5 * G * (hr ** 2 - hrs ** 2)  # added to the flux seen by the right cell
    return f_h, f_n, f_t, corr_l, corr_r


def clip_round_off_negatives(h: np.ndarray, area: float) -> tuple[np.ndarray, float]:
    """Remove round-off-sized negative depths and report the water that this *creates*.

    Returns ``(h_clipped, created_m3)`` with ``created_m3 >= 0``: the clip raises the stored volume by
    ``-sum(min(h, 0)) * area``, so the volume ledger must add it to the expected final volume.
    Callers must reject negatives that are not round-off *before* calling this (no silent repair).
    """
    return np.maximum(h, 0.0), -float(np.minimum(h, 0.0).sum()) * area


def apply_manning_friction(h: np.ndarray, qx: np.ndarray, qy: np.ndarray, dt: float, n_manning: np.ndarray | float, h_dry: float = H_DRY):
    """Semi-implicit Manning friction: q <- q / (1 + dt g n^2 |u| / h^(4/3)); zero below h_dry."""
    wet = h > h_dry
    hh = np.maximum(h, h_dry)
    speed = np.sqrt(qx ** 2 + qy ** 2) / hh
    factor = 1.0 / (1.0 + dt * G * np.asarray(n_manning) ** 2 * speed / hh ** (4.0 / 3.0))
    return np.where(wet, qx * factor, 0.0), np.where(wet, qy * factor, 0.0)


def simulate(
    z: np.ndarray,
    dx: float,
    dy: float,
    t_end: float,
    h0: np.ndarray | None = None,
    rain_mm_h: float = 0.0,
    infiltration_mm_h: float = 0.0,
    manning_n: float | np.ndarray = 0.03,
    bc: Sequence[str] = ("wall", "wall", "wall", "wall"),
    inflows: Sequence[tuple[int, int, float]] = (),
    cfl: float = 0.45,
    h_dry: float = H_DRY,
    dt_max: float = 5.0,
    frame_times: Sequence[float] = (),
    breach: dict[str, Any] | None = None,
    max_steps: int = 200000,
    rain_series_mm_h: Sequence[float] | None = None,
    rain_dt_s: float = 60.0,
) -> dict[str, Any]:
    """Run the solver; ``z`` and ``h0`` are arrays of shape ``(ny, nx)`` (row 0 = south).

    inflows: ``[(j, i, q_m3s)]``; breach: ``{"time_s", "cells": [(j, i)], "z_new": float}``.
    ``rain_series_mm_h``: piecewise-constant rain *excess* per ``rain_dt_s`` (zero after the series
    ends); it overrides ``rain_mm_h``. The step is cut at every interval boundary.
    Returns NumPy arrays (``h``, ``qx``, ``qy``, ``z``), the volume ledger and the frames.
    """
    z = np.array(z, dtype=float)
    if z.ndim != 2 or min(z.shape) < 3 or dx <= 0.0 or dy <= 0.0 or t_end < 0.0:
        raise SWE2DError("need a 2-D terrain with at least 3x3 cells, dx, dy > 0 and t_end >= 0")
    if len(bc) != 4 or any(b not in ("wall", "open") for b in bc):
        raise SWE2DError("bc must be four of 'wall'/'open' (west, east, south, north)")
    if not 0.0 < cfl <= 0.5:
        raise SWE2DError("cfl must be in (0, 0.5]")
    ny, nx = z.shape
    h = np.zeros_like(z) if h0 is None else np.array(h0, dtype=float)
    if h.shape != z.shape or np.any(h < 0.0) or not np.all(np.isfinite(h)) or not np.all(np.isfinite(z)):
        raise SWE2DError("h0 must match z, be finite and non-negative")
    n_arr = np.broadcast_to(np.asarray(manning_n, dtype=float), z.shape)
    qx = np.zeros_like(z)
    qy = np.zeros_like(z)
    area = dx * dy
    rain = rain_mm_h / 3.6e6
    infil = infiltration_mm_h / 3.6e6
    series = None
    if rain_series_mm_h is not None:
        series = [float(x) / 3.6e6 for x in rain_series_mm_h]
        if rain_dt_s <= 0.0 or any((not math.isfinite(x)) or x < 0.0 for x in series):
            raise SWE2DError("rain_series_mm_h must be finite, non-negative with rain_dt_s > 0")
    for j, i, _ in inflows:
        if not (0 <= j < ny and 0 <= i < nx):
            raise SWE2DError("inflow cell outside the grid")
    pending = sorted(float(t) for t in frame_times if 0.0 <= t <= t_end)
    frames: list[dict[str, Any]] = []
    ledger = {"rain_m3": 0.0, "inflow_m3": 0.0, "infiltration_m3": 0.0, "boundary_outflow_m3": 0.0, "clipped_m3": 0.0}
    v0 = float(h.sum() * area)
    breached = breach is None
    t = 0.0
    steps = 0
    max_courant = 0.0

    def snap(time: float) -> None:
        frames.append({"t_s": time, "h": h.copy(), "qx": qx.copy(), "qy": qy.copy()})

    while True:
        while pending and pending[0] <= t + 1e-9:
            snap(pending.pop(0))
        if t >= t_end - 1e-12:
            break
        if not breached and t + 1e-12 >= float(breach["time_s"]):  # type: ignore[index]
            for j, i in breach["cells"]:  # type: ignore[index]
                z[j, i] = min(z[j, i], float(breach["z_new"]))  # a breach only ever lowers the crest
            breached = True
        wet = h > h_dry
        if np.any(wet):
            u = np.abs(_velocity(qx, h, h_dry))
            v = np.abs(_velocity(qy, h, h_dry))
            c = np.sqrt(G * h)
            rate = float(np.max(np.where(wet, (u + c) / dx + (v + c) / dy, 0.0)))
            dt = min(dt_max, cfl / max(rate, 1e-12))
        else:
            dt = dt_max
        nxt = t_end
        if pending:
            nxt = min(nxt, pending[0])
        if not breached:
            nxt = min(nxt, float(breach["time_s"]))  # type: ignore[index]
        if series is not None:
            k_now = int(t / rain_dt_s + 1e-9)
            rain = series[k_now] if k_now < len(series) else 0.0
            nxt = min(nxt, (k_now + 1) * rain_dt_s)
        dt = min(dt, nxt - t)
        if dt <= 0.0:
            dt = max(nxt - t, 1e-9)
        hp, qxp, qyp, zp = _pad(h, qx, qy, z, bc)
        fh_x, fn_x, ft_x, cl_x, cr_x = _directional_fluxes(hp, qxp, qyp, zp, h_dry)
        fh_yt, fn_yt, ft_yt, cl_yt, cr_yt = _directional_fluxes(hp.T, qyp.T, qxp.T, zp.T, h_dry)
        fh_y, fn_y, ft_y, cl_y, cr_y = fh_yt.T, fn_yt.T, ft_yt.T, cl_yt.T, cr_yt.T
        dh = -(fh_x[:, 1:] - fh_x[:, :-1]) / dx - (fh_y[1:, :] - fh_y[:-1, :]) / dy
        dqx = -((fn_x[:, 1:] + cl_x[:, 1:]) - (fn_x[:, :-1] + cr_x[:, :-1])) / dx - (ft_y[1:, :] - ft_y[:-1, :]) / dy
        dqy = -((fn_y[1:, :] + cl_y[1:, :]) - (fn_y[:-1, :] + cr_y[:-1, :])) / dy - (ft_x[:, 1:] - ft_x[:, :-1]) / dx
        ledger["boundary_outflow_m3"] += dt * (
            dy * (float(fh_x[:, -1].sum()) - float(fh_x[:, 0].sum()))
            + dx * (float(fh_y[-1, :].sum()) - float(fh_y[0, :].sum()))
        )
        h = h + dt * dh
        qx = qx + dt * dqx
        qy = qy + dt * dqy
        if rain > 0.0 or infil > 0.0:
            gain = rain * dt
            lost = np.minimum(h + gain, infil * dt)
            h = h + gain - lost
            ledger["rain_m3"] += gain * nx * ny * area
            ledger["infiltration_m3"] += float(lost.sum() * area)
        for j, i, q_in in inflows:
            h[j, i] += q_in * dt / area
            ledger["inflow_m3"] += q_in * dt
        negative = float(np.minimum(h, 0.0).sum())
        if negative < -1e-9 * max(1.0, float(h.sum())):
            raise SWE2DError("negative depth beyond round-off; reduce cfl")
        h, created_m3 = clip_round_off_negatives(h, area)
        ledger["clipped_m3"] += created_m3  # >= 0: round-off water created by the clip, kept in the ledger
        qx, qy = apply_manning_friction(h, qx, qy, dt, n_arr, h_dry)
        t += dt
        steps += 1
        if steps > max_steps:
            raise SWE2DError("max_steps exceeded")
        if not (np.all(np.isfinite(h)) and np.all(np.isfinite(qx)) and np.all(np.isfinite(qy))):
            raise SWE2DError("non-finite state")
        max_courant = max(max_courant, dt * rate if np.any(wet) else 0.0)

    v1 = float(h.sum() * area)
    expected = v0 + ledger["rain_m3"] + ledger["inflow_m3"] - ledger["infiltration_m3"] - ledger["boundary_outflow_m3"] + ledger["clipped_m3"]
    scale = max(1.0, v0 + ledger["rain_m3"] + ledger["inflow_m3"])
    return {
        "h": h, "qx": qx, "qy": qy, "z": z,
        "grid": {"nx": nx, "ny": ny, "dx_m": dx, "dy_m": dy},
        "t_end_s": t, "steps": steps, "max_courant": max_courant,
        "frames": frames,
        "ledger": ledger,
        "volume_initial_m3": v0, "volume_final_m3": v1,
        "mass_balance_error_m3": v1 - expected,
        "mass_balance_rel_error": abs(v1 - expected) / scale,
    }


# ----------------------------------------------------------------------------- demo scene
def synthetic_river_plain(nx: int = 56, ny: int = 56, dx: float = 50.0, dy: float = 50.0,
                          breach_span: int = 1) -> dict[str, Any]:
    """Synthetic river corridor between two levees, with a polder (flood plain) behind the east levee.

    The river is a meandering channel held at rest at ``stage_m`` between two levees whose crest is
    ``stage_m + 1.5`` m, so an intact system is an exact lake at rest; the east levee can be breached
    near the middle of the reach. Four raised blocks stand in the polder as obstacles.
    Entirely synthetic (label U): not Hanoi topography.
    """
    lx, ly = nx * dx, ny * dy
    x = (np.arange(nx) + 0.5) * dx
    y = (np.arange(ny) + 0.5) * dy
    xx, yy = np.meshgrid(x, y)
    stage = 6.4
    crest = stage + 1.5
    plain = 5.0 - 1.0 * (yy / ly)  # gentle fall towards +y
    xc = 0.32 * lx + 0.04 * lx * np.sin(2.0 * np.pi * 1.2 * yy / ly)  # meandering river axis
    d = xx - xc
    half_levee = 0.12 * lx  # levee crest lines at d = +/- half_levee
    w_l = max(0.02 * lx, 2.5 * dx)  # >= 2.5 cells wide so every resolved crest cell stays above the stage
    z = plain - 4.0 * np.exp(-((d / (0.05 * lx)) ** 2))  # channel, 4 m deep at the axis
    for sign in (-1.0, 1.0):  # absolute-height levees: z = max(z, crest * profile)
        z = np.maximum(z, crest * np.exp(-(((d - sign * half_levee) / w_l) ** 2)))
    z = z - 1.2 * np.exp(-((((xx - 0.68 * lx) / (0.20 * lx)) ** 2) + (((yy - 0.62 * ly) / (0.22 * ly)) ** 2)))  # polder basin
    for bx, by, w, hgt in ((0.62, 0.30, 0.04, 3.0), (0.76, 0.48, 0.035, 4.0), (0.86, 0.72, 0.04, 3.5), (0.66, 0.80, 0.035, 3.0)):
        z = z + hgt * np.exp(-((((xx - bx * lx) / (w * lx)) ** 2) + (((yy - by * ly) / (w * ly)) ** 2)) ** 2)  # buildings
    between = np.abs(d) < half_levee  # strictly inside the levee crest lines
    h0 = np.where(between, np.maximum(0.0, stage - z), 0.0)
    j0 = int(0.5 * ny)
    x_crest = float(xc[j0, 0] + half_levee)
    crest_col = int(np.clip(round(x_crest / dx - 0.5), 1, nx - 2))
    # breach_span is the half-extent of the lowered crest patch: 1 -> 3x3 cells
    # (short breach), 2 -> 5x5, 3 -> 7x7 (a long breach tearing a bigger section).
    span = int(max(1, min(3, breach_span)))
    cells = [(j, crest_col + k)
             for j in range(max(0, j0 - span), min(ny, j0 + span + 1))
             for k in range(max(-crest_col, -span), min(nx - 1 - crest_col, span) + 1)]
    return {
        "z": z, "h0": h0, "stage_m": stage, "breach_cells": cells,
        "breach_z_new": float(plain[j0, crest_col] - 0.3),
        "levee_crest_m": crest,
    }


def _speed_fields(frame: dict[str, Any]) -> tuple[np.ndarray, np.ndarray]:
    h = frame["h"]
    return _velocity(frame["qx"], h, H_DRY), _velocity(frame["qy"], h, H_DRY)


def run_flood_scene(
    nx: int = 56,
    ny: int = 56,
    cell_m: float = 50.0,
    t_end_s: float = 1800.0,
    rain_excess_mm_h: float | Sequence[float] = 0.0,
    infiltration_mm_h: float = 0.0,
    manning_n: float = 0.04,
    breach_at_s: float | None = 480.0,
    n_frames: int = 31,
    bed_elevation_m: Sequence[float] | None = None,
    initial_depth_m: Sequence[float] | None = None,
    cfl: float = 0.45,
    breach_span: int = 1,
) -> dict[str, Any]:
    """Run the full SWE on a synthetic or user-supplied terrain and package it for the viewer.

    The default scene is the synthetic river plain of :func:`synthetic_river_plain` (river kept
    at rest by a dike that breaches at ``breach_at_s``). With ``bed_elevation_m`` (row-major-yx,
    ``nx*ny`` values) the supplied terrain and ``initial_depth_m`` are used instead, without breach.
    The package mirrors the ``urban_flood2d`` contract (``grid``, ``bed_elevation_m``,
    ``snapshots[].t_s/depths_m/velocity_*``) so the same renderer can show either solver.
    """
    if not (8 <= nx <= 160 and 8 <= ny <= 160) or not 0.5 <= cell_m <= 2000.0 or not 1.0 <= t_end_s <= 86400.0:
        raise SWE2DError("nx, ny in [8, 160], cell_m in [0.5, 2000] and t_end_s in [1, 86400]")
    if not 2 <= n_frames <= 120 or infiltration_mm_h < 0.0 or manning_n < 0.0:
        raise SWE2DError("n_frames in [2, 120], infiltration_mm_h >= 0 and manning_n >= 0")
    breach = None
    if bed_elevation_m is None:
        if initial_depth_m is not None:
            raise SWE2DError("initial_depth_m is only meaningful together with bed_elevation_m")
        scene = synthetic_river_plain(nx, ny, cell_m, cell_m, breach_span=breach_span)
        z0, h0 = scene["z"], scene["h0"]
        if breach_at_s is not None:
            breach = {"time_s": float(breach_at_s), "cells": scene["breach_cells"], "z_new": scene["breach_z_new"]}
        label = "river_plain_breach"
        bc = ("wall", "wall", "wall", "open")
    else:
        z0 = np.asarray(bed_elevation_m, dtype=float)
        if z0.size != nx * ny:
            raise SWE2DError(f"bed_elevation_m must have nx*ny={nx * ny} values (row-major-yx)")
        z0 = z0.reshape(ny, nx)
        h0 = np.zeros_like(z0) if initial_depth_m is None else np.asarray(initial_depth_m, dtype=float).reshape(ny, nx)
        label = "custom_dem"
        bc = ("wall", "wall", "wall", "wall")
    times = [t_end_s * k / (n_frames - 1) for k in range(n_frames)]
    if isinstance(rain_excess_mm_h, (int, float)):
        res = simulate(z0, cell_m, cell_m, t_end_s, h0=h0, rain_mm_h=float(rain_excess_mm_h), infiltration_mm_h=infiltration_mm_h,
                       manning_n=manning_n, bc=bc, frame_times=times, breach=breach, cfl=cfl)
    else:
        res = simulate(z0, cell_m, cell_m, t_end_s, h0=h0, infiltration_mm_h=infiltration_mm_h, manning_n=manning_n, bc=bc,
                       frame_times=times, breach=breach, cfl=cfl, rain_series_mm_h=list(rain_excess_mm_h), rain_dt_s=60.0)
    area = cell_m * cell_m
    snapshots = []
    max_fr = 0.0
    for step, fr in enumerate(res["frames"]):
        h = fr["h"]
        u, v = _speed_fields(fr)
        speed = np.hypot(u, v)
        deep = h > 0.05
        fr_num = float(np.max(np.where(deep, speed / np.sqrt(G * np.maximum(h, 1e-9)), 0.0)))
        max_fr = max(max_fr, fr_num)
        snapshots.append({
            "step": step,
            "t_s": round(fr["t_s"], 3),
            "max_depth_m": round(float(h.max()), 4),
            "total_volume_m3": round(float(h.sum() * area), 3),
            "flooded_area_ha": round(float((h > 0.1).sum() * area / 1e4), 3),
            "max_speed_mps": round(float(speed.max()), 3),
            "depths_m": np.round(h, 3).ravel().tolist(),
            "velocity_x_mps": np.round(u, 2).ravel().tolist(),
            "velocity_y_mps": np.round(v, 2).ravel().tolist(),
        })
    zf = res["z"]
    ledger = {k: float(v) for k, v in res["ledger"].items()}
    return {
        "model": "swe2d_hydrostatic_reconstruction_rusanov",
        "method": "shallow_water",
        "scene": label,
        "grid": {"nx": nx, "ny": ny, "dx_m": cell_m, "dy_m": cell_m, "cell_order": "row-major-yx", "georeferenced": False},
        "time": {"requested_end_s": float(t_end_s), "actual_end_s": float(res["t_end_s"]), "steps": int(res["steps"])},
        "bed_elevation_m": np.round(z0, 3).ravel().tolist(),
        "bed_elevation_final_m": np.round(zf, 3).ravel().tolist(),
        "breach": None if breach is None else {
            "time_s": breach["time_s"],
            "cell_indices": sorted({int(j) * nx + int(i) for j, i in breach["cells"]}),
        },
        "boundaries": {"west": bc[0], "east": bc[1], "south": bc[2], "north": bc[3]},
        "final_depths_m": np.round(res["h"], 3).ravel().tolist(),
        "max_depth_final_m": round(float(res["h"].max()), 4),
        "parameters": {"manning_n": manning_n, "infiltration_mm_per_h": infiltration_mm_h, "cfl": cfl},
        "ledger_m3": ledger,
        "volume_initial_m3": float(res["volume_initial_m3"]),
        "volume_final_m3": float(res["volume_final_m3"]),
        "mass_balance_error_m3": float(res["mass_balance_error_m3"]),
        "mass_balance_rel_error": float(res["mass_balance_rel_error"]),
        "snapshots": snapshots,
        "solver": {"steps": int(res["steps"]), "max_courant": float(res["max_courant"]), "scheme": "hydrostatic reconstruction (Audusse 2004) + Rusanov flux, Manning semi-implicit"},
        "invariants": {
            "volume_balance_ok": bool(res["mass_balance_rel_error"] < 1e-9),
            "depth_non_negative": bool(all(min(sn["depths_m"]) >= 0.0 for sn in snapshots)),
            "courant_ok": bool(res["max_courant"] <= cfl + 1e-9),
        },
        "validity": {
            "status": "synthetic_unverified",
            "message": "Địa hình, mực nước sông, vị trí vỡ đê và hệ số Manning là tổng hợp (nhãn U), chưa có DEM/CRS/quan trắc Hà Nội; solver đã kiểm chứng bằng nghiệm giải tích (lake-at-rest, Ritter, Stoker).",
            "max_froude_observed": round(max_fr, 3),
            "subcritical_check": bool(max_fr < 1.0),
        },
    }
