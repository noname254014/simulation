"""2-D Saint-Venant solver on a small uniform grid (§7.5).

Dimensionally-split finite volumes use Rusanov fluxes with hydrostatic
reconstruction at bed steps. The reconstruction balances bed-slope source
terms for lake-at-rest states. Dry cells retain non-negative water depth and
carry zero discharge. Closed-domain mass balance includes optional rainfall
and infiltration volumes, with residuals limited to numerical roundoff.

The solver can include static or piecewise-constant spatial rainfall/infiltration
forcing and scalar Manning friction. It remains reduced: no Coriolis,
georeferenced terrain, or validated wet/dry front benchmark. Inputs are U.
"""

from __future__ import annotations

import math
from typing import Any

G = 9.81
H_MIN = 1e-4
MAX_GRID_CELLS = 40_000
MAX_STEPS = 1_000_000
MAX_CELL_SWEEP_WORK = 20_000_000
MAX_DEPTH_EXPORT_VALUES = 250_000
MAX_FORCING_EVENTS = 512
MAX_FORCING_VALUES = 250_000


def _finite_number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(float(value))
    )


def _rate_field(value: Any, cell_count: int, name: str) -> list[float]:
    """Expand a scalar or validate a row-major non-negative mm/h field."""
    raw = value if isinstance(value, list) else [value] * cell_count
    if len(raw) != cell_count:
        raise ValueError(f"{name} list must contain exactly {cell_count} row-major values.")
    if any(not _finite_number(rate) or not 0 <= rate <= 1000 for rate in raw):
        raise ValueError(f"{name} values must be finite and within [0,1000] mm/h.")
    return [float(rate) / 3_600_000.0 for rate in raw]


def _rate_schedule(
    value: Any, cell_count: int, name: str, t_end: float
) -> list[dict[str, Any]] | None:
    """Validate piecewise-constant source events, each active from time_s onward."""
    if value is None:
        return None
    if not isinstance(value, list) or not value or len(value) > MAX_FORCING_EVENTS:
        raise ValueError(
            f"{name} must be a non-empty list with at most {MAX_FORCING_EVENTS} events."
        )
    if len(value) * cell_count > MAX_FORCING_VALUES:
        raise ValueError(
            f"{name} exceeds the {MAX_FORCING_VALUES}-value expanded schedule budget."
        )
    schedule: list[dict[str, Any]] = []
    previous_time = -1.0
    for event_index, event in enumerate(value):
        if not isinstance(event, dict) or "time_s" not in event or "mm_per_hour" not in event:
            raise ValueError(
                f"{name}[{event_index}] must contain time_s and mm_per_hour."
            )
        event_time = event["time_s"]
        if (
            not _finite_number(event_time)
            or not 0.0 <= float(event_time) <= t_end
            or float(event_time) <= previous_time
        ):
            raise ValueError(
                f"{name} event times must be strictly increasing within [0,t_end]."
            )
        rates = _rate_field(
            event["mm_per_hour"], cell_count,
            f"{name}[{event_index}].mm_per_hour",
        )
        schedule.append({"time_s": float(event_time), "rates_m_s": rates})
        previous_time = float(event_time)
    if schedule[0]["time_s"] != 0.0:
        raise ValueError(f"{name} must start with an event at time_s=0.")
    return schedule


def _cfl_rate(
    h: list[float], hu: list[float], hv: list[float], dx: float, dy: float
) -> float:
    """Maximum unsplit directional wave-rate sum, in s^-1."""
    rate = 0.0
    for depth, qx, qy in zip(h, hu, hv):
        if depth <= H_MIN:
            u = v = 0.0
            wave = math.sqrt(G * max(depth, 0.0))
        else:
            u = qx / depth
            v = qy / depth
            wave = math.sqrt(G * depth)
        rate = max(rate, (abs(u) + wave) / dx + (abs(v) + wave) / dy)
    return rate


def _cfl_limited_step(
    h: list[float],
    hu: list[float],
    hv: list[float],
    dx: float,
    dy: float,
    remaining_s: float,
    cfl: float,
    rainfall_rate_m_s: float,
) -> tuple[float, float]:
    """Return a safe step and its CFL bound, including the next rain source."""
    if rainfall_rate_m_s <= 0.0:
        rate = _cfl_rate(h, hu, hv, dx, dy)
        dt = min(remaining_s, cfl / rate if rate > 1e-12 else remaining_s)
        return dt, rate * dt

    max_depth = max(h, default=0.0)
    max_advective_rate = 0.0
    for depth, qx, qy in zip(h, hu, hv):
        if depth > H_MIN:
            max_advective_rate = max(
                max_advective_rate,
                abs(qx / depth) / dx + abs(qy / depth) / dy,
            )
    wave_factor = 1.0 / dx + 1.0 / dy

    def cfl_bound(dt: float) -> float:
        wave_depth = max_depth + rainfall_rate_m_s * dt
        return dt * (max_advective_rate + wave_factor * math.sqrt(G * wave_depth))

    if cfl_bound(remaining_s) <= cfl:
        return remaining_s, cfl_bound(remaining_s)
    low, high = 0.0, remaining_s
    for _ in range(48):
        midpoint = (low + high) * 0.5
        if cfl_bound(midpoint) <= cfl:
            low = midpoint
        else:
            high = midpoint
    return low, cfl_bound(low)


def _rusanov_x(
    h_l: float,
    hu_l: float,
    hv_l: float,
    z_l: float,
    h_r: float,
    hu_r: float,
    hv_r: float,
    z_r: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return left/right hydrostatic-corrected x fluxes for one face."""
    z_star = max(z_l, z_r)
    h_l_star = max(0.0, h_l + z_l - z_star)
    h_r_star = max(0.0, h_r + z_r - z_star)
    u_l = hu_l / h_l if h_l > H_MIN else 0.0
    v_l = hv_l / h_l if h_l > H_MIN else 0.0
    u_r = hu_r / h_r if h_r > H_MIN else 0.0
    v_r = hv_r / h_r if h_r > H_MIN else 0.0
    qx_l, qy_l = h_l_star * u_l, h_l_star * v_l
    qx_r, qy_r = h_r_star * u_r, h_r_star * v_r
    f_l = (
        qx_l,
        qx_l * u_l + 0.5 * G * h_l_star * h_l_star,
        qx_l * v_l,
    )
    f_r = (
        qx_r,
        qx_r * u_r + 0.5 * G * h_r_star * h_r_star,
        qx_r * v_r,
    )
    wave = max(
        abs(u_l) + math.sqrt(G * h_l_star),
        abs(u_r) + math.sqrt(G * h_r_star),
    )
    ul = (h_l_star, qx_l, qy_l)
    ur = (h_r_star, qx_r, qy_r)
    flux = tuple(
        0.5 * (f_l[k] + f_r[k]) - 0.5 * wave * (ur[k] - ul[k])
        for k in range(3)
    )
    left_flux = (flux[0], flux[1] + 0.5 * G * (h_l * h_l - h_l_star * h_l_star), flux[2])
    right_flux = (flux[0], flux[1] + 0.5 * G * (h_r * h_r - h_r_star * h_r_star), flux[2])
    return left_flux, right_flux


def _rusanov_y(
    h_l: float,
    hu_l: float,
    hv_l: float,
    z_l: float,
    h_r: float,
    hu_r: float,
    hv_r: float,
    z_r: float,
) -> tuple[tuple[float, float, float], tuple[float, float, float]]:
    """Return left/right hydrostatic-corrected y fluxes for one face."""
    z_star = max(z_l, z_r)
    h_l_star = max(0.0, h_l + z_l - z_star)
    h_r_star = max(0.0, h_r + z_r - z_star)
    u_l = hu_l / h_l if h_l > H_MIN else 0.0
    v_l = hv_l / h_l if h_l > H_MIN else 0.0
    u_r = hu_r / h_r if h_r > H_MIN else 0.0
    v_r = hv_r / h_r if h_r > H_MIN else 0.0
    qx_l, qy_l = h_l_star * u_l, h_l_star * v_l
    qx_r, qy_r = h_r_star * u_r, h_r_star * v_r
    f_l = (
        qy_l,
        qy_l * u_l,
        qy_l * v_l + 0.5 * G * h_l_star * h_l_star,
    )
    f_r = (
        qy_r,
        qy_r * u_r,
        qy_r * v_r + 0.5 * G * h_r_star * h_r_star,
    )
    wave = max(
        abs(v_l) + math.sqrt(G * h_l_star),
        abs(v_r) + math.sqrt(G * h_r_star),
    )
    ul = (h_l_star, qx_l, qy_l)
    ur = (h_r_star, qx_r, qy_r)
    flux = tuple(
        0.5 * (f_l[k] + f_r[k]) - 0.5 * wave * (ur[k] - ul[k])
        for k in range(3)
    )
    left_flux = (flux[0], flux[1], flux[2] + 0.5 * G * (h_l * h_l - h_l_star * h_l_star))
    right_flux = (flux[0], flux[1], flux[2] + 0.5 * G * (h_r * h_r - h_r_star * h_r_star))
    return left_flux, right_flux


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
    bed_elevation_m: list[float] | None = None,
    initial_surface_elevation_m: float | None = None,
    include_depth_snapshots: bool = False,
    manning_n: float | None = None,
    rainfall_mm_per_hour: float | list[float] = 0.0,
    infiltration_mm_per_hour: float | list[float] = 0.0,
    rainfall_schedule: list[dict[str, Any]] | None = None,
    infiltration_schedule: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Run a dam-break or lake-at-rest case on a closed rectangular grid.

    ``bed_elevation_m`` is a row-major list of ``nx * ny`` cell bed levels.
    If ``initial_surface_elevation_m`` is supplied, water is initialized at
    rest with h=max(eta-z, 0), which is the well-balanced topography case.
    Otherwise the dam-break depth discontinuity is initialized along x.
    """
    if (
        isinstance(nx, bool)
        or isinstance(ny, bool)
        or not isinstance(nx, int)
        or not isinstance(ny, int)
        or nx < 4
        or ny < 4
    ):
        raise ValueError("nx, ny must be integers >= 4.")
    n = nx * ny
    if n > MAX_GRID_CELLS:
        raise ValueError(f"Grid may contain at most {MAX_GRID_CELLS} cells.")
    if (
        not _finite_number(dx)
        or not _finite_number(dy)
        or dx < 1e-3
        or dy < 1e-3
        or not _finite_number(t_end)
        or t_end <= 0
        or t_end > 3600
        or not _finite_number(cfl)
        or not 0 < cfl <= 0.5
        or isinstance(sample_every, bool)
        or not isinstance(sample_every, int)
        or sample_every < 1
    ):
        raise ValueError("Require dx,dy>=0.001 m, 0<t_end<=3600 s, 0<CFL<=0.5, sample_every>=1.")
    if (
        not _finite_number(h_left)
        or not _finite_number(h_right)
        or h_left < 0
        or h_right < 0
        or h_left > 1000
        or h_right > 1000
        or not _finite_number(split_x)
        or not 0 <= split_x <= 1
    ):
        raise ValueError("Dam-break depths must be in [0,1000] m and split_x must be in [0,1].")
    if bed_elevation_m is None:
        bed = [0.0] * n
    else:
        if not isinstance(bed_elevation_m, list) or len(bed_elevation_m) != n:
            raise ValueError(f"bed_elevation_m must be a row-major list of {n} finite elevations.")
        if any(
            isinstance(z, bool)
            or not isinstance(z, (int, float))
            or not math.isfinite(float(z))
            or abs(float(z)) > 1000.0
            for z in bed_elevation_m
        ):
            raise ValueError("bed_elevation_m values must be finite elevations in [-1000,1000] m.")
        bed = [float(z) for z in bed_elevation_m]
    if initial_surface_elevation_m is not None and (
        not _finite_number(initial_surface_elevation_m)
        or abs(initial_surface_elevation_m) > 1000.0
    ):
        raise ValueError("initial_surface_elevation_m must be finite and within [-1000,1000] m.")
    if not isinstance(include_depth_snapshots, bool):
        raise ValueError("include_depth_snapshots must be a boolean.")
    if manning_n is not None and (
        not _finite_number(manning_n) or not 0.01 <= manning_n <= 0.15
    ):
        raise ValueError("manning_n must be omitted or within [0.01,0.15].")
    rainfall_static_rates_m_s = _rate_field(rainfall_mm_per_hour, n, "rainfall_mm_per_hour")
    infiltration_static_rates_m_s = _rate_field(
        infiltration_mm_per_hour, n, "infiltration_mm_per_hour"
    )
    rainfall_events = _rate_schedule(rainfall_schedule, n, "rainfall_schedule", t_end)
    infiltration_events = _rate_schedule(
        infiltration_schedule, n, "infiltration_schedule", t_end
    )
    rainfall_rates_m_s = (
        rainfall_events[0]["rates_m_s"] if rainfall_events else rainfall_static_rates_m_s
    )
    infiltration_rates_m_s = (
        infiltration_events[0]["rates_m_s"]
        if infiltration_events else infiltration_static_rates_m_s
    )
    max_rainfall_rate_m_s = max(rainfall_rates_m_s, default=0.0)
    cell_area_m2 = dx * dy
    domain_area_m2 = n * cell_area_m2
    if (
        not math.isfinite(cell_area_m2)
        or not math.isfinite(domain_area_m2)
        or not math.isfinite(domain_area_m2 * 1001.0)
    ):
        raise ValueError("Grid area is too large for finite volume accounting.")

    h = [0.0] * n
    hu = [0.0] * n
    hv = [0.0] * n
    for j in range(ny):
        for i in range(nx):
            idx = j * nx + i
            if initial_surface_elevation_m is not None:
                h[idx] = max(0.0, initial_surface_elevation_m - bed[idx])
                if h[idx] > 1000.0:
                    raise ValueError("Initial water depth derived from surface and bed must not exceed 1000 m.")
            else:
                h[idx] = h_left if (i / nx) < split_x else h_right
    mass0 = sum(h) * cell_area_m2
    t = 0.0
    step = 0
    rainfall_event_index = 0
    infiltration_event_index = 0
    dt_max, _ = _cfl_limited_step(
        h, hu, hv, dx, dy, t_end, cfl, max_rainfall_rate_m_s
    )
    dt_min = t_end
    max_cfl_seen = 0.0
    positivity_correction_m3 = 0.0
    rainfall_volume_m3 = 0.0
    infiltration_volume_m3 = 0.0
    lake_at_rest_max_speed_m_s = 0.0
    lake_at_rest = initial_surface_elevation_m is not None

    def idx(i: int, j: int) -> int:
        return j * nx + i

    snapshots: list[dict[str, Any]] = []
    def current_max_speed() -> float:
        speed = 0.0
        for depth, qx, qy in zip(h, hu, hv):
            if depth > H_MIN:
                speed = max(speed, math.hypot(qx, qy) / depth)
        return speed

    def add_snapshot() -> None:
        if include_depth_snapshots and (len(snapshots) + 1) * n > MAX_DEPTH_EXPORT_VALUES:
            raise ValueError(
                "Depth snapshot export exceeds its payload budget; reduce the grid or increase sample_every."
            )
        wet_surface = [
            z + depth for z, depth in zip(bed, h) if depth > H_MIN
        ]
        snapshot = {
            "step": step,
            "t": round(t, 6),
            "max_depth": round(max(h), 7),
            "total_volume_m3": round(sum(h) * dx * dy, 6),
            "h_row_mid": [round(h[idx(nx // 2, j)], 5) for j in range(0, ny, max(1, ny // 8))],
            "max_surface_elevation_m": (
                round(max(wet_surface), 7) if wet_surface else None
            ),
        }
        if include_depth_snapshots:
            snapshot["depths_m"] = [round(depth, 6) for depth in h]
        snapshots.append(snapshot)

    add_snapshot()
    while t < t_end - 1e-12:
        if step >= MAX_STEPS:
            raise RuntimeError(f"SWE 2-D exceeded the {MAX_STEPS}-step safety limit.")
        if (step + 1) * n * 2 > MAX_CELL_SWEEP_WORK:
            raise RuntimeError(
                "SWE 2-D exceeded the cell-sweep work budget; reduce the grid or duration."
            )
        if rainfall_events:
            while (
                rainfall_event_index + 1 < len(rainfall_events)
                and t >= rainfall_events[rainfall_event_index + 1]["time_s"] - 1e-12
            ):
                rainfall_event_index += 1
                rainfall_rates_m_s = rainfall_events[rainfall_event_index]["rates_m_s"]
                max_rainfall_rate_m_s = max(rainfall_rates_m_s, default=0.0)
        if infiltration_events:
            while (
                infiltration_event_index + 1 < len(infiltration_events)
                and t >= infiltration_events[infiltration_event_index + 1]["time_s"] - 1e-12
            ):
                infiltration_event_index += 1
                infiltration_rates_m_s = infiltration_events[infiltration_event_index]["rates_m_s"]

        next_event_time = t_end
        if rainfall_events and rainfall_event_index + 1 < len(rainfall_events):
            next_event_time = min(
                next_event_time, rainfall_events[rainfall_event_index + 1]["time_s"]
            )
        if infiltration_events and infiltration_event_index + 1 < len(infiltration_events):
            next_event_time = min(
                next_event_time, infiltration_events[infiltration_event_index + 1]["time_s"]
            )
        remaining_in_segment = next_event_time - t
        if remaining_in_segment <= 1e-12:
            # Move to the event boundary without taking a zero-length step.
            t = next_event_time
            continue
        dt_eff, cfl_bound = _cfl_limited_step(
            h, hu, hv, dx, dy, remaining_in_segment, cfl, max_rainfall_rate_m_s
        )
        if not math.isfinite(dt_eff) or dt_eff <= 0:
            raise RuntimeError("SWE 2-D produced an invalid adaptive time step.")
        dt_min = min(dt_min, dt_eff)
        max_cfl_seen = max(max_cfl_seen, cfl_bound)

        # --- x-sweep: hydrostatic Rusanov fluxes from one state snapshot ---
        h_old, hu_old, hv_old = h[:], hu[:], hv[:]
        h_new, hu_new, hv_new = h_old[:], hu_old[:], hv_old[:]
        # Reflective ghost states impose a closed wall: zero normal mass flux
        # and the pressure/momentum flux needed to reflect a moving wave.
        for j in range(ny):
            for i, sign in ((0, 1.0), (nx - 1, -1.0)):
                k = idx(i, j)
                if i == 0:
                    _, flux = _rusanov_x(
                        h_old[k], -hu_old[k], hv_old[k], bed[k],
                        h_old[k], hu_old[k], hv_old[k], bed[k],
                    )
                else:
                    flux, _ = _rusanov_x(
                        h_old[k], hu_old[k], hv_old[k], bed[k],
                        h_old[k], -hu_old[k], hv_old[k], bed[k],
                    )
                scale = sign * dt_eff / dx
                h_new[k] += scale * flux[0]
                hu_new[k] += scale * flux[1]
                hv_new[k] += scale * flux[2]
        for j in range(ny):
            for i in range(nx - 1):
                a, b = idx(i, j), idx(i + 1, j)
                flux_l, flux_r = _rusanov_x(
                    h_old[a], hu_old[a], hv_old[a], bed[a],
                    h_old[b], hu_old[b], hv_old[b], bed[b],
                )
                for q, flux in enumerate(flux_l):
                    if q == 0:
                        h_new[a] -= dt_eff / dx * flux
                    elif q == 1:
                        hu_new[a] -= dt_eff / dx * flux
                    else:
                        hv_new[a] -= dt_eff / dx * flux
                for q, flux in enumerate(flux_r):
                    if q == 0:
                        h_new[b] += dt_eff / dx * flux
                    elif q == 1:
                        hu_new[b] += dt_eff / dx * flux
                    else:
                        hv_new[b] += dt_eff / dx * flux
        h, hu, hv = h_new, hu_new, hv_new

        # --- y-sweep: use the post-x state, with the normal source correction ---
        h_old, hu_old, hv_old = h[:], hu[:], hv[:]
        h_new, hu_new, hv_new = h_old[:], hu_old[:], hv_old[:]
        for i in range(nx):
            for j, sign in ((0, 1.0), (ny - 1, -1.0)):
                k = idx(i, j)
                if j == 0:
                    _, flux = _rusanov_y(
                        h_old[k], hu_old[k], -hv_old[k], bed[k],
                        h_old[k], hu_old[k], hv_old[k], bed[k],
                    )
                else:
                    flux, _ = _rusanov_y(
                        h_old[k], hu_old[k], hv_old[k], bed[k],
                        h_old[k], hu_old[k], -hv_old[k], bed[k],
                    )
                scale = sign * dt_eff / dy
                h_new[k] += scale * flux[0]
                hu_new[k] += scale * flux[1]
                hv_new[k] += scale * flux[2]
        for j in range(ny - 1):
            for i in range(nx):
                a, b = idx(i, j), idx(i, j + 1)
                flux_l, flux_r = _rusanov_y(
                    h_old[a], hu_old[a], hv_old[a], bed[a],
                    h_old[b], hu_old[b], hv_old[b], bed[b],
                )
                for q, flux in enumerate(flux_l):
                    if q == 0:
                        h_new[a] -= dt_eff / dy * flux
                    elif q == 1:
                        hu_new[a] -= dt_eff / dy * flux
                    else:
                        hv_new[a] -= dt_eff / dy * flux
                for q, flux in enumerate(flux_r):
                    if q == 0:
                        h_new[b] += dt_eff / dy * flux
                    elif q == 1:
                        hu_new[b] += dt_eff / dy * flux
                    else:
                        hv_new[b] += dt_eff / dy * flux
        h, hu, hv = h_new, hu_new, hv_new

        for k, depth in enumerate(h):
            if not math.isfinite(depth) or not math.isfinite(hu[k]) or not math.isfinite(hv[k]):
                raise RuntimeError("SWE 2-D generated a non-finite state.")
            if depth < -1e-12:
                raise RuntimeError("SWE 2-D positivity condition failed; reduce CFL or refine grid.")
            if depth < 0.0:
                positivity_correction_m3 += -depth * dx * dy
                h[k] = 0.0
            if h[k] <= H_MIN:
                hu[k] = 0.0
                hv[k] = 0.0

        # Rainfall adds zero horizontal momentum. Infiltration removes water
        # at the cell velocity and is capped by available surface water.
        for k in range(n):
            rain_depth_m = rainfall_rates_m_s[k] * dt_eff
            infiltration_demand_m = infiltration_rates_m_s[k] * dt_eff
            depth_after_rain = h[k] + rain_depth_m
            removed = min(depth_after_rain, infiltration_demand_m)
            depth_after_sources = depth_after_rain - removed
            if depth_after_rain > H_MIN and removed > 0.0:
                momentum_scale = depth_after_sources / depth_after_rain
                hu[k] *= momentum_scale
                hv[k] *= momentum_scale
            h[k] = depth_after_sources
            rainfall_volume_m3 += rain_depth_m * cell_area_m2
            infiltration_volume_m3 += removed * cell_area_m2
            if h[k] <= H_MIN:
                hu[k] = 0.0
                hv[k] = 0.0
            elif manning_n is not None:
                discharge = math.hypot(hu[k], hv[k])
                denominator = 1.0 + (
                    G * manning_n * manning_n * discharge * dt_eff
                    / (h[k] ** (7.0 / 3.0))
                )
                hu[k] /= denominator
                hv[k] /= denominator

        t += dt_eff
        step += 1
        speed_now = current_max_speed()
        if lake_at_rest:
            lake_at_rest_max_speed_m_s = max(lake_at_rest_max_speed_m_s, speed_now)
        if step % sample_every == 0 or t >= t_end - 1e-12:
            add_snapshot()

    mass1 = sum(h) * cell_area_m2
    expected_final_volume_m3 = mass0 + rainfall_volume_m3 - infiltration_volume_m3
    mass_balance_error_m3 = mass1 - expected_final_volume_m3
    rainfall_rate_values = (
        (rate for event in rainfall_events for rate in event["rates_m_s"])
        if rainfall_events else iter(rainfall_static_rates_m_s)
    )
    infiltration_rate_values = (
        (rate for event in infiltration_events for rate in event["rates_m_s"])
        if infiltration_events else iter(infiltration_static_rates_m_s)
    )
    # Schedules are re-iterated rather than flattened so diagnostics do not
    # allocate another grid-sized copy of every event.
    rainfall_min_mm_h = min(rainfall_rate_values, default=0.0) * 3_600_000.0
    rainfall_rate_values = (
        (rate for event in rainfall_events for rate in event["rates_m_s"])
        if rainfall_events else iter(rainfall_static_rates_m_s)
    )
    rainfall_max_mm_h = max(rainfall_rate_values, default=0.0) * 3_600_000.0
    infiltration_min_mm_h = min(infiltration_rate_values, default=0.0) * 3_600_000.0
    infiltration_rate_values = (
        (rate for event in infiltration_events for rate in event["rates_m_s"])
        if infiltration_events else iter(infiltration_static_rates_m_s)
    )
    infiltration_max_mm_h = max(infiltration_rate_values, default=0.0) * 3_600_000.0
    rainfall_uniform_over_space = (
        all(min(event["rates_m_s"]) == max(event["rates_m_s"]) for event in rainfall_events)
        if rainfall_events else rainfall_min_mm_h == rainfall_max_mm_h
    )
    infiltration_uniform_over_space = (
        all(min(event["rates_m_s"]) == max(event["rates_m_s"]) for event in infiltration_events)
        if infiltration_events else infiltration_min_mm_h == infiltration_max_mm_h
    )
    speed_final = current_max_speed()
    surface = [depth + z for depth, z in zip(h, bed)]
    initial_condition = (
        "lake_at_rest" if lake_at_rest else "dam_break_depth_step"
    )
    return {
        "grid": {
            "nx": nx,
            "ny": ny,
            "dx_m": dx,
            "dy_m": dy,
            "cell_order": "row_major_y_then_x",
            "coordinate_reference": "local_cartesian_m; x_east_y_north; not georeferenced",
        },
        "time_step": {
            "cfl_target": cfl,
            "max_dt_s": dt_max,
            "min_dt_s": dt_min,
            "steps": step,
            "max_cfl_observed": max_cfl_seen,
        },
        "initial_condition": initial_condition,
        "topography": {
            "enabled": bed_elevation_m is not None,
            "provided": bed_elevation_m is not None,
            "layout": "row_major_y_then_x",
            "min_bed_elevation_m": min(bed),
            "max_bed_elevation_m": max(bed),
        },
        "initial_volume_m3": mass0,
        "final_volume_m3": mass1,
        "volume_change_m3": mass1 - mass0,
        "rainfall_volume_m3": rainfall_volume_m3,
        "infiltration_volume_m3": infiltration_volume_m3,
        "expected_final_volume_m3": expected_final_volume_m3,
        "mass_balance_error_m3": mass_balance_error_m3,
        "mass_error_m3": mass_balance_error_m3,
        "mass_error_rel": abs(mass_balance_error_m3) / max(mass0 + rainfall_volume_m3, 1e-12),
        "positivity_correction_m3": positivity_correction_m3,
        "forcing": {
            "rainfall_mm_per_hour_min": rainfall_min_mm_h,
            "rainfall_mm_per_hour_max": rainfall_max_mm_h,
            "infiltration_mm_per_hour_min": infiltration_min_mm_h,
            "infiltration_mm_per_hour_max": infiltration_max_mm_h,
            "manning_n": manning_n,
            "spatially_uniform": (
                rainfall_uniform_over_space and infiltration_uniform_over_space
            ),
            "time_varying": (
                bool(rainfall_events and len(rainfall_events) > 1)
                or bool(infiltration_events and len(infiltration_events) > 1)
            ),
            "rainfall_schedule_events": len(rainfall_events) if rainfall_events else 0,
            "infiltration_schedule_events": (
                len(infiltration_events) if infiltration_events else 0
            ),
            "layout": "row_major_y_then_x",
        },
        "minimum_depth_m": min(h),
        "wet_cell_count": sum(depth > H_MIN for depth in h),
        "max_speed_final_m_s": speed_final,
        "lake_at_rest_max_speed_m_s": lake_at_rest_max_speed_m_s if lake_at_rest else None,
        "max_depth_final": max(h),
        "max_surface_elevation_final_m": max(
            (surface[k] for k, depth in enumerate(h) if depth > H_MIN),
            default=None,
        ),
        "snapshots": snapshots,
        "note": (
            "2-D Saint-Venant, dimensionally split hydrostatic Rusanov; "
            "flat bed unless bed_elevation_m is supplied. Synthetic/U; "
            "closed reflective walls; depth snapshots are optional row-major local grids, "
            "not georeferenced; forcing fields are piecewise constant in time; "
            "no Coriolis or field validation."
        ),
    }
