"""MOD-HYD urban 2-D flood solvers (DOC-02 §7.5).

Implements two conservative depth-averaged models on a uniform row-major-yx
finite-volume grid:

* ``local_inertial``: Bates-Horritt-Fewtrell local-inertial face discharge;
* ``diffusive_wave``: the pairwise Manning diffusive-wave discharge specified
  in DOC-02 §7.5.

The solver accepts a bed-elevation grid, SCS-CN rainfall excess, optional
post-rain infiltration, lumped drainage and hysteretic pump stations. It is a
synthetic model unless supplied with a sourced DEM, hydraulic parameters and
boundary conditions. It is deliberately separate from the production
Flood-lite run until a calibrated terrain / drainage dataset is available.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Any

G = 9.81
DEFAULT_CFL = 0.7
DEFAULT_WET_DEPTH_M = 1.0e-3
DEFAULT_MIN_SLOPE = 1.0e-4
MASS_BALANCE_ATOL_M3 = 1.0e-8


def _number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


def _grid_values(value: Any, count: int, name: str, *, minimum: float | None = None,
                 maximum: float | None = None, strictly_positive: bool = False) -> list[float]:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        values = [_number(value, name)] * count
    elif isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        if len(value) != count:
            raise ValueError(f"{name} must have exactly nx*ny={count} values.")
        values = [_number(item, f"{name}[{i}]") for i, item in enumerate(value)]
    else:
        raise ValueError(f"{name} must be a number or a row-major grid array.")
    for i, item in enumerate(values):
        if strictly_positive and item <= 0:
            raise ValueError(f"{name}[{i}] must be > 0.")
        if minimum is not None and item < minimum:
            raise ValueError(f"{name}[{i}] must be >= {minimum}.")
        if maximum is not None and item > maximum:
            raise ValueError(f"{name}[{i}] must be <= {maximum}.")
    return values


def _pump_stations(raw: Any, count: int) -> list[dict[str, Any]]:
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("pump_stations must be a list.")
    stations: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, station in enumerate(raw):
        if not isinstance(station, dict):
            raise ValueError(f"pump_stations[{index}] must be an object.")
        station_id = str(station.get("id", f"pump-{index + 1}"))
        if not station_id or station_id in seen:
            raise ValueError("Pump station ids must be non-empty and unique.")
        seen.add(station_id)
        cell_index = station.get("cell_index")
        if isinstance(cell_index, bool) or not isinstance(cell_index, int) or not 0 <= cell_index < count:
            raise ValueError(f"{station_id}.cell_index must be in [0, {count - 1}].")
        capacity = _number(station.get("max_flow_m3_s"), f"{station_id}.max_flow_m3_s")
        h_on = _number(station.get("h_on_m"), f"{station_id}.h_on_m")
        h_off = _number(station.get("h_off_m"), f"{station_id}.h_off_m")
        if capacity < 0 or h_off < 0 or h_on <= h_off:
            raise ValueError(f"{station_id} requires capacity >= 0 and 0 <= h_off < h_on.")
        head = station.get("head_m")
        efficiency = station.get("efficiency")
        if (head is None) != (efficiency is None):
            raise ValueError(f"{station_id} must provide both head_m and efficiency for power accounting.")
        if head is not None:
            head = _number(head, f"{station_id}.head_m")
            efficiency = _number(efficiency, f"{station_id}.efficiency")
            if head <= 0 or not 0 < efficiency <= 1:
                raise ValueError(f"{station_id} requires head_m > 0 and 0 < efficiency <= 1.")
        stations.append({
            "id": station_id,
            "cell_index": cell_index,
            "max_flow_m3_s": capacity,
            "h_on_m": h_on,
            "h_off_m": h_off,
            "head_m": head,
            "efficiency": efficiency,
            "energy_j": 0.0,
            "active": bool(station.get("initially_active", False)),
        })
    return stations


def _drainage_pipes(raw: Any, count: int) -> list[dict[str, Any]]:
    """Normalize full-pipe Manning outlets and compute their nominal capacity."""
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ValueError("drainage_pipes must be a list.")
    from hydrology import full_pipe_manning_flow

    pipes: list[dict[str, Any]] = []
    for index, pipe in enumerate(raw):
        if not isinstance(pipe, dict):
            raise ValueError(f"drainage_pipes[{index}] must be an object.")
        cell_index = pipe.get("cell_index")
        if isinstance(cell_index, bool) or not isinstance(cell_index, int) or not 0 <= cell_index < count:
            raise ValueError(f"drainage_pipes[{index}].cell_index must be in [0, {count - 1}].")
        diameter = _number(pipe.get("diameter_m"), f"drainage_pipes[{index}].diameter_m")
        roughness = _number(pipe.get("manning_n"), f"drainage_pipes[{index}].manning_n")
        slope = _number(pipe.get("slope"), f"drainage_pipes[{index}].slope")
        blockage = _number(pipe.get("capacity_factor", 1.0), f"drainage_pipes[{index}].capacity_factor")
        if not 0 <= blockage <= 1:
            raise ValueError(f"drainage_pipes[{index}].capacity_factor must be in [0, 1].")
        velocity, discharge = full_pipe_manning_flow(diameter, roughness, slope)
        pipes.append({
            "id": str(pipe.get("id", f"drain-{index + 1}")),
            "cell_index": cell_index,
            "diameter_m": diameter,
            "manning_n": roughness,
            "slope": slope,
            "capacity_factor": blockage,
            "velocity_mps": velocity,
            "nominal_capacity_m3_s": discharge,
            "effective_capacity_m3_s": discharge * blockage,
        })
    return pipes


def _face_depths(
    h: list[float], bed: list[float], nx: int, ny: int,
) -> tuple[list[float], list[float]]:
    """Flow depth ``h_flow = max(eta) - max(z)`` on every x-face and y-face (DOC-02 §7.5)."""
    eta = [bed[i] + h[i] for i in range(nx * ny)]
    hx: list[float] = []
    for j in range(ny):
        row = j * nx
        for i in range(nx - 1):
            a, b = row + i, row + i + 1
            hx.append(max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b])))
    hy: list[float] = []
    for j in range(ny - 1):
        row_a, row_b = j * nx, (j + 1) * nx
        for i in range(nx):
            a, b = row_a + i, row_b + i
            hy.append(max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b])))
    return hx, hy


def _face_velocity(q: list[float], h_face: list[float], wet_depth: float) -> list[float]:
    """DAT-HYD-06: ``v_ij = q_ij / h_flow`` on wet faces, zero elsewhere."""
    return [(qq / hh if hh >= wet_depth else 0.0) for qq, hh in zip(q, h_face)]


def _max_face_froude(v: list[float], h_face: list[float], wet_depth: float) -> float:
    """Largest face Froude number ``|v| / sqrt(g h_flow)`` over wet faces."""
    best = 0.0
    for vv, hh in zip(v, h_face):
        if hh >= wet_depth:
            best = max(best, abs(vv) / math.sqrt(G * hh))
    return best


def _face_flow_local_inertial(
    h: list[float], bed: list[float], qx_old: list[float], qy_old: list[float],
    nx: int, ny: int, dx: float, dy: float, dt: float, manning: list[float],
    wet_depth: float,
) -> tuple[list[float], list[float]]:
    """Bates-Horritt-Fewtrell update; x-faces and y-faces keep their *own* discharge memory."""
    eta = [bed[i] + h[i] for i in range(nx * ny)]
    qx = [0.0] * (ny * max(0, nx - 1))
    qy = [0.0] * (max(0, ny - 1) * nx)
    kx = 0
    for j in range(ny):
        row = j * nx
        for i in range(nx - 1):
            a, b = row + i, row + i + 1
            h_flow = max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b]))
            q = qx_old[kx]
            if h_flow >= wet_depth:
                n_face = 0.5 * (manning[a] + manning[b])
                gradient = (eta[b] - eta[a]) / dx
                denominator = 1.0 + G * dt * n_face * n_face * abs(q) / (h_flow ** (7.0 / 3.0))
                q = (q - G * h_flow * dt * gradient) / denominator
            else:
                q = 0.0
            qx[kx] = q
            kx += 1
    ky = 0
    for j in range(ny - 1):
        row_a, row_b = j * nx, (j + 1) * nx
        for i in range(nx):
            a, b = row_a + i, row_b + i
            h_flow = max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b]))
            q = qy_old[ky]
            if h_flow >= wet_depth:
                n_face = 0.5 * (manning[a] + manning[b])
                gradient = (eta[b] - eta[a]) / dy
                denominator = 1.0 + G * dt * n_face * n_face * abs(q) / (h_flow ** (7.0 / 3.0))
                q = (q - G * h_flow * dt * gradient) / denominator
            else:
                q = 0.0
            qy[ky] = q
            ky += 1
    return qx, qy


def _face_flow_diffusive(
    h: list[float], bed: list[float], nx: int, ny: int, dx: float, dy: float,
    manning: list[float], wet_depth: float, min_slope: float,
) -> tuple[list[float], list[float], float]:
    eta = [bed[i] + h[i] for i in range(nx * ny)]
    qx = [0.0] * (ny * max(0, nx - 1))
    qy = [0.0] * (max(0, ny - 1) * nx)
    dmax = 0.0
    k = 0
    for j in range(ny):
        row = j * nx
        for i in range(nx - 1):
            a, b = row + i, row + i + 1
            delta = eta[a] - eta[b]
            h_flow = max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b]))
            if h_flow >= wet_depth and abs(delta) > 1e-14:
                # q = D * (eta_a - eta_b)/dx with D = h^(5/3) / (n sqrt(S)), S = max(|grad eta|, S_min).
                # For |grad eta| >= S_min this is h^(5/3)/n * sqrt(|grad eta|) * sgn (DOC-02 §7.5);
                # below S_min the flux stays linear in delta, so it vanishes with a flat surface.
                slope = max(min_slope, abs(delta) / dx)
                n_face = 0.5 * (manning[a] + manning[b])
                diffusivity = (h_flow ** (5.0 / 3.0)) / (n_face * math.sqrt(slope))
                qx[k] = diffusivity * delta / dx
                dmax = max(dmax, diffusivity)
            k += 1
    k = 0
    for j in range(ny - 1):
        row_a, row_b = j * nx, (j + 1) * nx
        for i in range(nx):
            a, b = row_a + i, row_b + i
            delta = eta[a] - eta[b]
            h_flow = max(0.0, max(eta[a], eta[b]) - max(bed[a], bed[b]))
            if h_flow >= wet_depth and abs(delta) > 1e-14:
                slope = max(min_slope, abs(delta) / dy)
                n_face = 0.5 * (manning[a] + manning[b])
                diffusivity = (h_flow ** (5.0 / 3.0)) / (n_face * math.sqrt(slope))
                qy[k] = diffusivity * delta / dy
                dmax = max(dmax, diffusivity)
            k += 1
    return qx, qy, dmax


def _limit_and_apply_fluxes(
    volumes: list[float], qx: list[float], qy: list[float], nx: int, ny: int,
    dx: float, dy: float, dt: float,
) -> tuple[list[float], list[float], list[float]]:
    """Apply antisymmetric face fluxes with a donor-cell positivity limiter."""
    outgoing = [0.0] * (nx * ny)
    k = 0
    for j in range(ny):
        row = j * nx
        for i in range(nx - 1):
            q = qx[k]
            donor = row + i if q >= 0 else row + i + 1
            outgoing[donor] += abs(q) * dy * dt
            k += 1
    k = 0
    for j in range(ny - 1):
        row_a, row_b = j * nx, (j + 1) * nx
        for i in range(nx):
            q = qy[k]
            donor = row_a + i if q >= 0 else row_b + i
            outgoing[donor] += abs(q) * dx * dt
            k += 1

    scale = [1.0] * (nx * ny)
    for i, required in enumerate(outgoing):
        if required > volumes[i] and required > 0.0:
            scale[i] = volumes[i] / required

    delta = [0.0] * (nx * ny)
    k = 0
    for j in range(ny):
        row = j * nx
        for i in range(nx - 1):
            a, b = row + i, row + i + 1
            q = qx[k]
            donor = a if q >= 0 else b
            qx[k] = q * scale[donor]
            moved = qx[k] * dy * dt
            delta[a] -= moved
            delta[b] += moved
            k += 1
    k = 0
    for j in range(ny - 1):
        row_a, row_b = j * nx, (j + 1) * nx
        for i in range(nx):
            a, b = row_a + i, row_b + i
            q = qy[k]
            donor = a if q >= 0 else b
            qy[k] = q * scale[donor]
            moved = qy[k] * dx * dt
            delta[a] -= moved
            delta[b] += moved
            k += 1

    updated = [volumes[i] + delta[i] for i in range(nx * ny)]
    if any(not math.isfinite(v) or v < -MASS_BALANCE_ATOL_M3 for v in updated):
        raise RuntimeError("Wet-dry positivity limiter failed; reduce CFL or refine the grid.")
    return [max(0.0, v) for v in updated], qx, qy


def simulate_urban_flood_2d(
    *,
    nx: int = 24,
    ny: int = 24,
    dx_m: float = 30.0,
    dy_m: float = 30.0,
    bed_elevation_m: Any = 0.0,
    initial_depth_m: Any = 0.0,
    rainfall_mm_per_hour: Any = 0.0,
    curve_number: Any = 90.0,
    manning_n: Any = 0.03,
    drainage_capacity_m3_s: Any = 0.0,
    post_rain_infiltration_mm_per_hour: Any = 0.0,
    rainfall_time_series_mm_per_hour: Any = None,
    drainage_pipes: Any = None,
    pump_stations: Any = None,
    t_end_s: float = 600.0,
    cfl: float = DEFAULT_CFL,
    method: str = "local_inertial",
    wet_depth_m: float = DEFAULT_WET_DEPTH_M,
    min_slope: float = DEFAULT_MIN_SLOPE,
    sample_every_steps: int = 10,
    max_steps: int = 200_000,
) -> dict[str, Any]:
    """Simulate a DEM-backed (or explicitly synthetic) 2-D flood grid.

    Rainfall is converted to incremental SCS-CN runoff. The optional
    post-rain infiltration term acts only on ponded water and defaults to
    zero, avoiding double-counting infiltration already represented by CN.
    Grid arrays are flattened in row-major-yx order.
    """
    if isinstance(nx, bool) or isinstance(ny, bool) or not isinstance(nx, int) or not isinstance(ny, int) or nx < 2 or ny < 2:
        raise ValueError("nx and ny must be integers >= 2.")
    count = nx * ny
    if count > 65_536:
        raise ValueError("nx*ny must not exceed 65,536 cells per analysis run.")
    dx = _number(dx_m, "dx_m")
    dy = _number(dy_m, "dy_m")
    t_end = _number(t_end_s, "t_end_s")
    cfl_value = _number(cfl, "cfl")
    wet = _number(wet_depth_m, "wet_depth_m")
    slope_floor = _number(min_slope, "min_slope")
    if dx <= 0 or dy <= 0 or t_end <= 0 or not 0 < cfl_value <= 0.7 or wet <= 0 or slope_floor <= 0:
        raise ValueError("Require dx_m, dy_m, t_end_s, wet_depth_m, min_slope > 0 and 0 < cfl <= 0.7.")
    if method not in {"local_inertial", "diffusive_wave"}:
        raise ValueError("method must be 'local_inertial' or 'diffusive_wave'.")
    if isinstance(sample_every_steps, bool) or not isinstance(sample_every_steps, int) or sample_every_steps < 1:
        raise ValueError("sample_every_steps must be an integer >= 1.")
    if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps < 1:
        raise ValueError("max_steps must be an integer >= 1.")

    bed = _grid_values(bed_elevation_m, count, "bed_elevation_m")
    h = _grid_values(initial_depth_m, count, "initial_depth_m", minimum=0.0)
    rain = _grid_values(rainfall_mm_per_hour, count, "rainfall_mm_per_hour", minimum=0.0)
    rain_series: list[float] | None = None
    if rainfall_time_series_mm_per_hour is not None:
        if not isinstance(rainfall_time_series_mm_per_hour, Sequence) or isinstance(rainfall_time_series_mm_per_hour, (str, bytes)):
            raise ValueError("rainfall_time_series_mm_per_hour must be a per-minute sequence.")
        if len(rainfall_time_series_mm_per_hour) != math.ceil(t_end / 60.0):
            raise ValueError("rainfall_time_series_mm_per_hour must contain one rate per minute of the simulation.")
        rain_series = [
            _number(value, f"rainfall_time_series_mm_per_hour[{index}]")
            for index, value in enumerate(rainfall_time_series_mm_per_hour)
        ]
        if any(value < 0 for value in rain_series):
            raise ValueError("Rainfall rates must be non-negative.")
    cn = _grid_values(curve_number, count, "curve_number", minimum=30.0, maximum=100.0)
    roughness = _grid_values(manning_n, count, "manning_n", strictly_positive=True)
    drainage = _grid_values(drainage_capacity_m3_s, count, "drainage_capacity_m3_s", minimum=0.0)
    pipes = _drainage_pipes(drainage_pipes, count)
    pipe_capacity_by_cell = [0.0] * count
    for pipe in pipes:
        pipe_capacity_by_cell[pipe["cell_index"]] += pipe["effective_capacity_m3_s"]
    drainage = [drainage[i] + pipe_capacity_by_cell[i] for i in range(count)]
    post_infiltration = _grid_values(
        post_rain_infiltration_mm_per_hour, count,
        "post_rain_infiltration_mm_per_hour", minimum=0.0,
    )
    pumps = _pump_stations(pump_stations, count)

    area = dx * dy
    volumes = [value * area for value in h]
    initial_volume = math.fsum(volumes)
    cumulative_rain = [0.0] * count
    qx = [0.0] * (ny * (nx - 1))
    qy = [0.0] * ((ny - 1) * nx)
    vx_face = [0.0] * len(qx)  # DAT-HYD-06 face velocities q/h_flow (m/s)
    vy_face = [0.0] * len(qy)
    froude_last_step = 0.0
    pump_by_cell: dict[int, list[int]] = {}
    for index, station in enumerate(pumps):
        pump_by_cell.setdefault(station["cell_index"], []).append(index)

    cumulative_runoff = 0.0
    cumulative_infiltration = 0.0
    cumulative_drainage = 0.0
    cumulative_pumped = 0.0
    pump_energy_j = {station["id"]: 0.0 for station in pumps}
    snapshots: list[dict[str, Any]] = []
    elapsed = 0.0
    step = 0
    min_dt = math.inf
    max_dt = 0.0
    max_cfl_observed = 0.0
    max_diffusivity = 0.0
    max_froude_observed = 0.0

    def depths_now() -> list[float]:
        return [v / area for v in volumes]

    def snapshot() -> dict[str, Any]:
        depth = depths_now()
        return {
            "step": step,
            "t_s": round(elapsed, 9),
            "max_depth_m": max(depth),
            "total_volume_m3": math.fsum(volumes),
            "cumulative_runoff_m3": cumulative_runoff,
            "cumulative_infiltration_m3": cumulative_infiltration,
            "cumulative_drainage_m3": cumulative_drainage,
            "cumulative_pumped_m3": cumulative_pumped,
            "depths_m": [round(v, 8) for v in depth],
            "velocity_x_mps": _cell_velocity_x(vx_face, nx, ny),
            "velocity_y_mps": _cell_velocity_y(vy_face, nx, ny),
        }

    snapshots.append(snapshot())
    while elapsed < t_end - 1e-10:
        if step >= max_steps:
            raise RuntimeError(f"Maximum SWE-2D step count ({max_steps}) exceeded.")
        depth = depths_now()
        max_depth = max(depth)
        active_rain = rain
        time_to_rain_boundary = t_end - elapsed
        if rain_series is not None:
            # The step is cut exactly on each minute boundary; the 1e-9 s guard stops
            # round-off (e.g. elapsed = 59.99999999999999) from picking the previous
            # minute's rate or from producing a ~1e-14 s step.
            minute = int((elapsed + 1.0e-9) // 60.0)
            rain_rate = rain_series[min(minute, len(rain_series) - 1)]
            active_rain = [rain_rate] * count
            time_to_rain_boundary = (minute + 1) * 60.0 - elapsed
        remaining = min(t_end - elapsed, time_to_rain_boundary)
        dt_trial = remaining
        if method == "local_inertial":
            # Include an upper bound on rain-driven depth growth when choosing
            # dt, so a dry grid does not take a large first step and then
            # violate the gravity-wave CFL immediately after rainfall enters.
            for _ in range(4):
                rain_depth_upper = max(active_rain, default=0.0) * dt_trial / 3_600_000.0
                predicted_max_depth = max(max_depth + rain_depth_upper, wet)
                wave = math.sqrt(G * predicted_max_depth)
                dt_cfl = cfl_value / (wave * math.sqrt(1.0 / (dx * dx) + 1.0 / (dy * dy)))
                next_trial = min(remaining, dt_cfl)
                if abs(next_trial - dt_trial) <= 1e-10:
                    break
                dt_trial = next_trial
        else:
            # Estimate diffusivity on a rain-predicted state. This avoids a
            # single full-duration step on an initially dry but raining grid.
            for _ in range(4):
                predicted = [depth[i] + active_rain[i] * dt_trial / 3_600_000.0 for i in range(count)]
                _, _, dmax = _face_flow_diffusive(
                    predicted, bed, nx, ny, dx, dy, roughness, wet, slope_floor
                )
                max_diffusivity = max(max_diffusivity, dmax)
                dt_cfl = (
                    cfl_value / (2.0 * dmax * (1.0 / (dx * dx) + 1.0 / (dy * dy)))
                    if dmax > 0 else remaining
                )
                next_trial = min(remaining, dt_cfl)
                if abs(next_trial - dt_trial) <= 1e-10:
                    break
                dt_trial = next_trial
        dt = dt_trial
        if not math.isfinite(dt) or dt <= 1e-10:
            raise RuntimeError("Adaptive flood timestep reached a non-physical minimum.")
        min_dt = min(min_dt, dt)
        max_dt = max(max_dt, dt)
        max_cfl_observed = max(max_cfl_observed, dt / max(dt_cfl, 1e-30) * cfl_value)

        # §7.3: cumulative rainfall -> incremental SCS-CN excess. The CN
        # runoff already accounts for infiltration; the optional f_post term
        # below is a separately identified post-rain sink only.
        from hydrology import scs_cn_runoff_increment_mm

        for i in range(count):
            increment_mm = active_rain[i] * dt / 3600.0
            next_cumulative = cumulative_rain[i] + increment_mm
            runoff_mm = scs_cn_runoff_increment_mm(
                cumulative_rain[i], next_cumulative, cn[i]
            )
            cumulative_rain[i] = next_cumulative
            source_m3 = area * runoff_mm / 1000.0
            volumes[i] += source_m3
            cumulative_runoff += source_m3

        # §7.6 lumped drainage and optional post-rain infiltration. Pump
        # stations use the hysteresis thresholds h_off < h_on.
        for i in range(count):
            infiltrated = min(volumes[i], area * post_infiltration[i] * dt / 3_600_000.0)
            volumes[i] -= infiltrated
            cumulative_infiltration += infiltrated
            drained = min(volumes[i], drainage[i] * dt)
            volumes[i] -= drained
            cumulative_drainage += drained
            # Evaluate hysteresis after the other cell-local sinks have acted.
            depth_after_sinks = volumes[i] / area
            for pump_index in pump_by_cell.get(i, []):
                station = pumps[pump_index]
                if not station["active"] and depth_after_sinks >= station["h_on_m"]:
                    station["active"] = True
                elif station["active"] and depth_after_sinks <= station["h_off_m"]:
                    station["active"] = False
                if station["active"]:
                    pumped = min(volumes[i], station["max_flow_m3_s"] * dt)
                    volumes[i] -= pumped
                    cumulative_pumped += pumped
                    if station["head_m"] is not None and pumped > 0:
                        from hydrology import pump_power_w
                        power_w = pump_power_w(
                            pumped / dt, station["head_m"], station["efficiency"]
                        )
                        station["energy_j"] += power_w * dt
                        pump_energy_j[station["id"]] += power_w * dt

        # Compute inter-cell discharges from a consistent state snapshot.
        depth = depths_now()
        if method == "local_inertial":
            qx, qy = _face_flow_local_inertial(
                depth, bed, qx, qy, nx, ny, dx, dy, dt, roughness, wet
            )
        else:
            qx, qy, _ = _face_flow_diffusive(
                depth, bed, nx, ny, dx, dy, roughness, wet, slope_floor
            )
        volumes, qx, qy = _limit_and_apply_fluxes(volumes, qx, qy, nx, ny, dx, dy, dt)
        # Face velocities and Froude numbers use the same h_flow that produced the fluxes.
        hx_face, hy_face = _face_depths(depth, bed, nx, ny)
        vx_face = _face_velocity(qx, hx_face, wet)
        vy_face = _face_velocity(qy, hy_face, wet)
        froude_last_step = max(
            _max_face_froude(vx_face, hx_face, wet),
            _max_face_froude(vy_face, hy_face, wet),
        )
        max_froude_observed = max(max_froude_observed, froude_last_step)

        elapsed += dt
        if t_end - elapsed <= 1e-10:
            elapsed = t_end
        step += 1
        if step % sample_every_steps == 0 or elapsed >= t_end:
            snapshots.append(snapshot())

    final_depths = depths_now()
    final_volume = math.fsum(volumes)
    expected_volume = (
        initial_volume + cumulative_runoff - cumulative_infiltration
        - cumulative_drainage - cumulative_pumped
    )
    mass_error = final_volume - expected_volume
    relative_mass_error = abs(mass_error) / max(abs(expected_volume), 1.0)
    if abs(mass_error) > max(MASS_BALANCE_ATOL_M3, 1e-10 * max(expected_volume, 1.0)):
        raise RuntimeError(f"Water-volume balance failed ({mass_error:.6g} m3).")

    speed_x = _cell_velocity_x(vx_face, nx, ny)
    speed_y = _cell_velocity_y(vy_face, nx, ny)
    speed = [math.hypot(speed_x[i], speed_y[i]) for i in range(count)]
    max_froude = froude_last_step
    max_froude_observed = max(max_froude_observed, max_froude)
    subcritical_valid = max_froude_observed < 1.0
    return {
        "model": f"urban_flood_2d_{method}",
        "method": method,
        "physics": "depth_averaged_2d_inertial_manning" if method == "local_inertial" else "depth_averaged_2d_diffusive_manning",
        "grid": {
            "nx": nx, "ny": ny, "dx_m": dx, "dy_m": dy,
            "cell_order": "row-major-yx", "crs": None,
            "georeferenced": False,
        },
        "rainfall_forcing": {
            "mode": "per_minute_series" if rain_series is not None else "spatial_rate_constant_in_time",
            "time_step_s": 60.0 if rain_series is not None else None,
            "rate_mm_per_hour": rain_series if rain_series is not None else rain,
            "note": "Time-series rate overrides rainfall_mm_per_hour; each series element applies over one minute.",
        },
        "units": {"depth": "m", "velocity": "m/s", "discharge_per_width": "m2/s", "volume": "m3", "time": "s"},
        "time": {
            "requested_end_s": t_end, "actual_end_s": elapsed, "steps": step,
            "min_dt_s": min_dt if math.isfinite(min_dt) else 0.0,
            "max_dt_s": max_dt, "cfl": cfl_value,
            "max_cfl_observed": max_cfl_observed,
        },
        "initial_volume_m3": initial_volume,
        "final_volume_m3": final_volume,
        "cumulative_runoff_m3": cumulative_runoff,
        "cumulative_infiltration_m3": cumulative_infiltration,
        "cumulative_drainage_m3": cumulative_drainage,
        "cumulative_pumped_m3": cumulative_pumped,
        "drainage_pipes": pipes,
        "boundary_outflow_m3": 0.0,
        "mass_balance_error_m3": mass_error,
        "mass_balance_error_rel": relative_mass_error,
        "max_diffusivity_m2_s": max_diffusivity,
        "max_froude_final": max_froude,
        "max_froude_observed": max_froude_observed,
        "max_depth_final_m": max(final_depths),
        "mean_depth_final_m": math.fsum(final_depths) / count,
        "final_depths_m": [round(v, 8) for v in final_depths],
        "bed_elevation_m": [round(v, 6) for v in bed],
        "velocity_x_mps": [round(v, 8) for v in speed_x],
        "velocity_y_mps": [round(v, 8) for v in speed_y],
        "velocity_mps": [round(v, 8) for v in speed],
        "snapshots": snapshots,
        "boundary_condition": "closed_no_flux",
        "wet_dry": {"threshold_m": wet, "positivity_limiter": "donor_cell_flux_scaling"},
        "pump_states": [
            {
                "id": p["id"], "cell_index": p["cell_index"], "active": p["active"],
                "cumulative_energy_j": p["energy_j"],
                "head_m": p["head_m"], "efficiency": p["efficiency"],
            }
            for p in pumps
        ],
        "pump_energy_j": pump_energy_j,
        "validity": {
            "status": "outside_model_validity" if not subcritical_valid else "synthetic_unverified",
            "message": (
                "§7.5 chỉ cho phép sử dụng mô hình trong dòng dưới tới hạn (Fr < 1); "
                "đã quan sát Fr >= 1, cần mô hình SWE đầy đủ cho chế độ dòng này."
                if not subcritical_valid else
                "Solver 2-D có bed elevation và các nguồn/sinks; kết quả chỉ là "
                "mô phỏng tổng hợp cho tới khi nạp DEM, biên thủy lực, cống, "
                "tham số và quan trắc đã kiểm chứng."
            ),
            "max_froude_final": max_froude,
            "max_froude_observed": max_froude_observed,
            "subcritical_check": subcritical_valid,
        },
        "limitations": [
            "uniform rectangular grid; no CRS transform",
            "closed outer boundaries; no river/tidal boundary forcing",
            "SCS-CN event excess; no continuous soil-moisture recovery",
            "lumped drainage and pump capacities; no pipe-network hydraulics",
            "local-inertial model is not valid for strongly supercritical flows",
            "synthetic parameters are not calibrated to Hanoi observations",
            "local-inertial subcritical validity requires Froude < 1",
        ],
    }


def _cell_velocity_x(vx_face: list[float], nx: int, ny: int) -> list[float]:
    """Cell x-velocity = mean of the adjacent x-face velocities ``q/h_flow`` (DAT-HYD-06)."""
    result = [0.0] * (nx * ny)
    for j in range(ny):
        for i in range(nx):
            values: list[float] = []
            if i > 0:
                values.append(vx_face[j * (nx - 1) + i - 1])
            if i < nx - 1:
                values.append(vx_face[j * (nx - 1) + i])
            result[j * nx + i] = math.fsum(values) / len(values) if values else 0.0
    return result


def _cell_velocity_y(vy_face: list[float], nx: int, ny: int) -> list[float]:
    """Cell y-velocity = mean of the adjacent y-face velocities ``q/h_flow`` (DAT-HYD-06)."""
    result = [0.0] * (nx * ny)
    for j in range(ny):
        for i in range(nx):
            values: list[float] = []
            if j > 0:
                values.append(vy_face[(j - 1) * nx + i])
            if j < ny - 1:
                values.append(vy_face[j * nx + i])
            result[j * nx + i] = math.fsum(values) / len(values) if values else 0.0
    return result
