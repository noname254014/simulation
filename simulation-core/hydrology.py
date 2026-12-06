"""SCS-CN runoff and conservative one-way Flood-lite routing."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Sequence


ROOT = Path(__file__).resolve().parent
BASIN_PATH = ROOT / "data" / "hydrology_basin.json"
BASIN_BYTES = BASIN_PATH.read_bytes()
BASIN = json.loads(BASIN_BYTES)
DEFAULT_TIME_STEP_SECONDS = int(BASIN["time_step_seconds"])
MAX_HYDRO_SUBSTEPS = 16
SCS_LAMBDA = 0.2
VOLUME_TOLERANCE_M3 = 1e-9


@dataclass(frozen=True)
class HydrologyCell:
    id: str
    area_m2: float
    capacity_depth_m: float
    curve_number: float
    manning_roughness: float
    slope: float
    flow_length_m: float
    flow_width_m: float
    drainage_capacity_m3_per_s: float
    downstream_index: int | None


@dataclass(frozen=True)
class PumpStation:
    """Synthetic pump station controlled by water-depth hysteresis (section 7.6)."""

    id: str
    cell_index: int
    max_flow_m3_per_s: float
    h_on_m: float
    h_off_m: float
    head_m: float = 5.0
    efficiency: float = 0.6
    initially_active: bool = False


WATER_DENSITY_KG_PER_M3 = 1000.0
GRAVITY_MPS2 = 9.81
DEFAULT_SYNTHETIC_PUMPS = (
    PumpStation(
        id="pump-hyd-03",
        cell_index=2,
        max_flow_m3_per_s=0.006,
        h_on_m=0.035,
        h_off_m=0.015,
        head_m=5.0,
        efficiency=0.6,
        initially_active=False,
    ),
)


def _finite_number(value: Any, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"{name} must be a finite number.")
    return result


def scs_cn_runoff_mm(
    cumulative_rain_mm: float,
    curve_number: float,
    initial_abstraction_ratio: float = SCS_LAMBDA,
) -> float:
    """Return event-cumulative SCS-CN runoff in mm."""
    rain = _finite_number(cumulative_rain_mm, "cumulative_rain_mm")
    cn = _finite_number(curve_number, "curve_number")
    abstraction_ratio = _finite_number(
        initial_abstraction_ratio, "initial_abstraction_ratio"
    )
    if rain < 0:
        raise ValueError("cumulative_rain_mm must be non-negative.")
    if not 30 <= cn <= 100:
        raise ValueError("curve_number must be between 30 and 100.")
    if not 0.05 <= abstraction_ratio <= 0.3:
        raise ValueError("initial_abstraction_ratio must be between 0.05 and 0.3.")

    potential_retention_mm = 25400 / cn - 254
    initial_abstraction_mm = abstraction_ratio * potential_retention_mm
    if rain <= initial_abstraction_mm:
        return 0.0
    denominator = rain + (1 - abstraction_ratio) * potential_retention_mm
    return (rain - initial_abstraction_mm) ** 2 / denominator


def scs_cn_runoff_increment_mm(
    previous_rain_mm: float,
    current_rain_mm: float,
    curve_number: float,
    initial_abstraction_ratio: float = SCS_LAMBDA,
) -> float:
    """Convert cumulative SCS-CN runoff to an incremental, mass-bounded source."""
    previous = _finite_number(previous_rain_mm, "previous_rain_mm")
    current = _finite_number(current_rain_mm, "current_rain_mm")
    if current < previous:
        raise ValueError("Cumulative rainfall cannot decrease during an event.")
    increment = scs_cn_runoff_mm(
        current, curve_number, initial_abstraction_ratio
    ) - scs_cn_runoff_mm(previous, curve_number, initial_abstraction_ratio)
    rain_increment = current - previous
    if increment < -1e-12 or increment > rain_increment + 1e-10:
        raise ArithmeticError("SCS-CN runoff increment violates the rainfall bound.")
    return max(0.0, increment)


def mixed_scs_cn_runoff_increment_mm(
    previous_rain_mm: float,
    current_rain_mm: float,
    impervious_fraction: float,
    impervious_curve_number: float,
    pervious_curve_number: float,
    initial_abstraction_ratio: float = SCS_LAMBDA,
) -> float:
    """Area-weight runoff from impervious/pervious surfaces; do not average CN."""
    fraction = _finite_number(impervious_fraction, "impervious_fraction")
    if not 0 <= fraction <= 1:
        raise ValueError("impervious_fraction must be between 0 and 1.")
    impervious_increment = scs_cn_runoff_increment_mm(
        previous_rain_mm,
        current_rain_mm,
        impervious_curve_number,
        initial_abstraction_ratio,
    )
    pervious_increment = scs_cn_runoff_increment_mm(
        previous_rain_mm,
        current_rain_mm,
        pervious_curve_number,
        initial_abstraction_ratio,
    )
    return (
        fraction * impervious_increment
        + (1 - fraction) * pervious_increment
    )


def alternating_block_storm(
    a: float,
    b: float,
    c: float,
    total_minutes: int,
    block_minutes: int,
) -> list[float]:
    """Return per-minute rainfall depths from an IDF alternating-block storm."""
    a_value = _finite_number(a, "a")
    b_value = _finite_number(b, "b")
    c_value = _finite_number(c, "c")
    if a_value <= 0 or b_value < 0 or c_value <= 0:
        raise ValueError("IDF coefficients require a > 0, b >= 0, and c > 0.")
    if (
        isinstance(total_minutes, bool)
        or isinstance(block_minutes, bool)
        or not isinstance(total_minutes, int)
        or not isinstance(block_minutes, int)
        or total_minutes <= 0
        or block_minutes <= 0
        or total_minutes % block_minutes != 0
    ):
        raise ValueError("Storm duration must be a positive multiple of block duration.")

    block_count = total_minutes // block_minutes

    def cumulative_depth(duration: float) -> float:
        if duration == 0:
            return 0.0
        intensity_mm_per_hour = a_value / ((duration + b_value) ** c_value)
        return intensity_mm_per_hour * duration / 60

    block_depths = [
        cumulative_depth(index * block_minutes)
        - cumulative_depth((index - 1) * block_minutes)
        for index in range(1, block_count + 1)
    ]
    ordered_depths = sorted(block_depths, reverse=True)
    center = (block_count - 1) // 2
    placement = [center]
    distance = 1
    while len(placement) < block_count:
        right = center + distance
        left = center - distance
        if right < block_count:
            placement.append(right)
        if left >= 0 and len(placement) < block_count:
            placement.append(left)
        distance += 1

    time_blocks = [0.0] * block_count
    for depth, index in zip(ordered_depths, placement):
        time_blocks[index] = depth

    per_minute_depths: list[float] = []
    for block_depth in time_blocks:
        per_minute_depths.extend(
            [block_depth / block_minutes] * block_minutes
        )
    return per_minute_depths


def full_pipe_manning_flow(
    diameter_m: float, roughness: float, slope: float
) -> tuple[float, float]:
    """Return full-flow velocity (m/s) and discharge (m3/s) for a circular pipe."""
    diameter = _finite_number(diameter_m, "diameter_m")
    manning_n = _finite_number(roughness, "roughness")
    bed_slope = _finite_number(slope, "slope")
    if diameter <= 0:
        raise ValueError("diameter_m must be positive.")
    if not 0.01 <= manning_n <= 0.15:
        raise ValueError("roughness must be between 0.01 and 0.15.")
    if bed_slope <= 0:
        raise ValueError("slope must be positive.")

    area = math.pi * diameter**2 / 4
    hydraulic_radius = diameter / 4
    velocity = (
        hydraulic_radius ** (2 / 3) * math.sqrt(bed_slope) / manning_n
    )
    return velocity, area * velocity


def pump_power_w(
    flow_m3_per_s: float,
    head_m: float,
    efficiency: float,
    *,
    density_kg_per_m3: float = WATER_DENSITY_KG_PER_M3,
    gravity_mps2: float = GRAVITY_MPS2,
) -> float:
    """Return electrical pump power in Watts from P_el = rho * g * H * Q / eta."""
    q = _finite_number(flow_m3_per_s, "flow_m3_per_s")
    head = _finite_number(head_m, "head_m")
    eta = _finite_number(efficiency, "efficiency")
    if q < 0:
        raise ValueError("flow_m3_per_s must be non-negative.")
    if head <= 0:
        raise ValueError("head_m must be positive.")
    if not 0 < eta <= 1:
        raise ValueError("efficiency must be in (0, 1].")
    return density_kg_per_m3 * gravity_mps2 * head * q / eta


def steady_state_excess_depth_m(
    discharge_m3_per_s: float,
    flow_width_m: float,
    manning_roughness: float,
    slope: float,
) -> float:
    """Return steady-state kinematic Manning excess depth h_ex = (n*Q / (w*sqrt(S)))^(3/5)."""
    q = _finite_number(discharge_m3_per_s, "discharge_m3_per_s")
    width = _finite_number(flow_width_m, "flow_width_m")
    manning_n = _finite_number(manning_roughness, "manning_roughness")
    bed_slope = _finite_number(slope, "slope")
    if q < 0:
        raise ValueError("discharge_m3_per_s must be non-negative.")
    if width <= 0 or bed_slope <= 0 or not 0.01 <= manning_n <= 0.15:
        raise ValueError("Invalid channel geometry or roughness.")
    if q == 0:
        return 0.0
    return (manning_n * q / (width * math.sqrt(bed_slope))) ** (3 / 5)


def _load_cells() -> tuple[HydrologyCell, ...]:
    parsed: list[HydrologyCell] = []
    for index, value in enumerate(BASIN["cells"]):
        downstream = value["downstream_index"]
        if downstream is not None and (
            isinstance(downstream, bool)
            or not isinstance(downstream, int)
            or not 0 <= downstream < len(BASIN["cells"])
            or downstream == index
        ):
            raise ValueError(f"Invalid downstream index for cell {value['id']}.")

        ground = _finite_number(value["ground_elevation_m"], "ground_elevation_m")
        filled = _finite_number(value["filled_elevation_m"], "filled_elevation_m")
        depression_storage = _finite_number(
            value["depression_storage_depth_m"], "depression_storage_depth_m"
        )
        if filled < ground or depression_storage < 0:
            raise ValueError(f"Invalid filled terrain or depression storage in {value['id']}.")

        parsed.append(
            HydrologyCell(
                id=value["id"],
                area_m2=_finite_number(value["area_m2"], "area_m2"),
                capacity_depth_m=depression_storage + filled - ground,
                curve_number=_finite_number(value["curve_number"], "curve_number"),
                manning_roughness=_finite_number(
                    value["manning_roughness"], "manning_roughness"
                ),
                slope=_finite_number(value["slope"], "slope"),
                flow_length_m=_finite_number(
                    value["flow_length_m"], "flow_length_m"
                ),
                flow_width_m=_finite_number(
                    value["flow_width_m"], "flow_width_m"
                ),
                drainage_capacity_m3_per_s=_finite_number(
                    value["drainage_capacity_m3_per_s"],
                    "drainage_capacity_m3_per_s",
                ),
                downstream_index=downstream,
            )
        )

    for cell in parsed:
        if (
            cell.area_m2 <= 0
            or not 30 <= cell.curve_number <= 100
            or not 0.01 <= cell.manning_roughness <= 0.15
            or cell.slope <= 0
            or cell.flow_length_m <= 0
            or cell.flow_width_m <= 0
            or cell.drainage_capacity_m3_per_s < 0
        ):
            raise ValueError(f"Invalid physical parameter in hydrology cell {cell.id}.")
    _validate_drainage_graph(parsed)
    return tuple(parsed)


def _validate_drainage_graph(cells: Sequence[HydrologyCell]) -> None:
    state = [0] * len(cells)

    def visit(index: int) -> None:
        if state[index] == 1:
            raise ValueError("Hydrology drainage graph contains a cycle.")
        if state[index] == 2:
            return
        state[index] = 1
        downstream = cells[index].downstream_index
        if downstream is not None:
            visit(downstream)
        state[index] = 2

    for index in range(len(cells)):
        visit(index)


_CELLS = _load_cells()


def _substep_count(volumes: Sequence[float], time_step_seconds: float) -> int:
    travel_times = []
    for cell, volume in zip(_CELLS, volumes):
        excess_depth = max(0.0, volume / cell.area_m2 - cell.capacity_depth_m)
        if excess_depth <= 0:
            continue
        wave_speed = (
            (5 / 3)
            * math.sqrt(cell.slope)
            * excess_depth ** (2 / 3)
            / cell.manning_roughness
        )
        travel_times.append(cell.flow_length_m / wave_speed)
    if not travel_times:
        return 1
    required = math.ceil(time_step_seconds / (0.9 * min(travel_times)))
    if required > MAX_HYDRO_SUBSTEPS:
        raise RuntimeError(
            f"Flood-lite requires {required} substeps; limit is {MAX_HYDRO_SUBSTEPS}."
        )
    return max(1, required)


def _route_excess(
    start_volumes: Sequence[float], time_step_seconds: float
) -> tuple[list[float], float, int]:
    substeps = _substep_count(start_volumes, time_step_seconds)
    substep_seconds = time_step_seconds / substeps
    volumes = list(start_volumes)
    boundary_outflow = 0.0

    for _ in range(substeps):
        snapshot = volumes
        excess_depths = [
            max(0.0, volume / cell.area_m2 - cell.capacity_depth_m)
            for cell, volume in zip(_CELLS, snapshot)
        ]
        fluxes: list[float] = []
        for cell, excess_depth in zip(_CELLS, excess_depths):
            wave_speed = (
                (5 / 3)
                * math.sqrt(cell.slope)
                * excess_depth ** (2 / 3)
                / cell.manning_roughness
            )
            if wave_speed * substep_seconds / cell.flow_length_m > 0.9 + 1e-12:
                raise RuntimeError("Flood-lite Manning routing violated its CFL limit.")
            potential_flux = (
                (cell.flow_width_m / cell.manning_roughness)
                * excess_depth ** (5 / 3)
                * math.sqrt(cell.slope)
                * substep_seconds
            )
            fluxes.append(min(potential_flux, cell.area_m2 * excess_depth))

        next_volumes = [
            snapshot[index] - fluxes[index] for index in range(len(_CELLS))
        ]
        for index, cell in enumerate(_CELLS):
            if cell.downstream_index is None:
                boundary_outflow += fluxes[index]
            else:
                next_volumes[cell.downstream_index] += fluxes[index]
        if any(volume < -VOLUME_TOLERANCE_M3 for volume in next_volumes):
            raise RuntimeError("Flood-lite routing produced negative water storage.")
        volumes = [max(0.0, volume) for volume in next_volumes]

    return volumes, boundary_outflow, substeps


def _validate_pumps(pumps: Sequence[PumpStation]) -> tuple[PumpStation, ...]:
    seen_ids: set[str] = set()
    validated: list[PumpStation] = []
    for pump in pumps:
        if not isinstance(pump.id, str) or not pump.id or pump.id in seen_ids:
            raise ValueError("Each pump station must have a unique non-empty id.")
        seen_ids.add(pump.id)
        if (
            isinstance(pump.cell_index, bool)
            or not isinstance(pump.cell_index, int)
            or not 0 <= pump.cell_index < len(_CELLS)
        ):
            raise ValueError(f"Invalid cell_index for pump {pump.id}.")
        max_flow = _finite_number(pump.max_flow_m3_per_s, "max_flow_m3_per_s")
        h_on = _finite_number(pump.h_on_m, "h_on_m")
        h_off = _finite_number(pump.h_off_m, "h_off_m")
        head = _finite_number(pump.head_m, "head_m")
        efficiency = _finite_number(pump.efficiency, "efficiency")
        if not isinstance(pump.initially_active, bool):
            raise ValueError(f"initially_active must be a boolean for pump {pump.id}.")
        if max_flow < 0 or h_off < 0 or h_on <= h_off or head <= 0 or not 0 < efficiency <= 1:
            raise ValueError(f"Invalid hysteresis or hydraulic parameter for pump {pump.id}.")
        validated.append(
            PumpStation(
                id=pump.id,
                cell_index=pump.cell_index,
                max_flow_m3_per_s=max_flow,
                h_on_m=h_on,
                h_off_m=h_off,
                head_m=head,
                efficiency=efficiency,
                initially_active=pump.initially_active,
            )
        )
    return tuple(validated)


def run_flood_lite(
    rainfall_intensity_mm_per_hour: float,
    duration_minutes: int,
    *,
    curve_number: float | None = None,
    initial_abstraction_ratio: float = SCS_LAMBDA,
    rainfall_depths_mm_per_step: Sequence[float] | None = None,
    time_step_seconds: int = DEFAULT_TIME_STEP_SECONDS,
    pumps: Sequence[PumpStation] | None = None,
    enable_pumps: bool = False,
    initial_state: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Run the synthetic D8 basin and return a mass-balanced depth time series."""
    rain_intensity = _finite_number(
        rainfall_intensity_mm_per_hour, "rainfall_intensity_mm_per_hour"
    )
    cn = (
        None
        if curve_number is None
        else _finite_number(curve_number, "curve_number")
    )
    abstraction_ratio = _finite_number(
        initial_abstraction_ratio, "initial_abstraction_ratio"
    )
    if not 0 <= rain_intensity <= 500:
        raise ValueError("rainfall_intensity_mm_per_hour must be from 0 to 500.")
    if not isinstance(enable_pumps, bool):
        raise ValueError("enable_pumps must be a boolean.")
    if cn is not None and not 30 <= cn <= 100:
        raise ValueError("curve_number must be between 30 and 100.")
    if not 0.05 <= abstraction_ratio <= 0.3:
        raise ValueError("initial_abstraction_ratio must be between 0.05 and 0.3.")
    if isinstance(duration_minutes, bool) or not isinstance(duration_minutes, int):
        raise ValueError("duration_minutes must be an integer.")
    if not 1 <= duration_minutes <= 120:
        raise ValueError("duration_minutes must be between 1 and 120.")
    if (
        isinstance(time_step_seconds, bool)
        or not isinstance(time_step_seconds, int)
        or time_step_seconds <= 0
        or 60 % time_step_seconds != 0
    ):
        raise ValueError("time_step_seconds must be a positive divisor of 60.")

    active_pumps = _validate_pumps(
        pumps if pumps is not None else (DEFAULT_SYNTHETIC_PUMPS if enable_pumps else ())
    )
    pump_states = [pump.initially_active for pump in active_pumps]

    number_of_steps = duration_minutes * 60 // time_step_seconds
    if rainfall_depths_mm_per_step is None:
        rain_depths = [
            rain_intensity * time_step_seconds / 3600
        ] * number_of_steps
    else:
        if len(rainfall_depths_mm_per_step) != number_of_steps:
            raise ValueError("Rainfall profile length must match the simulation duration.")
        rain_depths = [
            _finite_number(depth, "rainfall_depth_mm")
            for depth in rainfall_depths_mm_per_step
        ]
        if any(depth < 0 for depth in rain_depths):
            raise ValueError("Rainfall depths must be non-negative.")

    if initial_state is not None:
        iv = initial_state.get("volumes")
        ir = initial_state.get("cumulative_rain")
        ips = initial_state.get("pump_states")
        if (
            not isinstance(iv, Sequence)
            or len(iv) != len(_CELLS)
            or not isinstance(ir, Sequence)
            or len(ir) != len(_CELLS)
            or any(not math.isfinite(float(v)) or float(v) < 0 for v in iv)
            or any(not math.isfinite(float(r)) or float(r) < 0 for r in ir)
        ):
            raise ValueError("initial_state volumes/cumulative_rain must match cells and be non-negative.")
        volumes = [float(v) for v in iv]
        cumulative_rain = [float(r) for r in ir]
        if ips is not None:
            if len(ips) != len(active_pumps) or not all(isinstance(b, bool) for b in ips):
                raise ValueError("initial_state pump_states must match active pumps.")
            pump_states = [bool(b) for b in ips]
    else:
        volumes = [0.0] * len(_CELLS)
        cumulative_rain = [0.0] * len(_CELLS)
    initial_total_volume = sum(volumes)
    cumulative_runoff = 0.0
    cumulative_drainage = 0.0
    cumulative_pumped = 0.0
    cumulative_pump_energy_kwh = 0.0
    cumulative_boundary_outflow = 0.0
    maximum_step_mass_error = 0.0
    peak_depths = [0.0] * len(_CELLS)
    series: list[dict[str, Any]] = []
    maximum_substeps = 1
    time_step = float(time_step_seconds)

    for step_index, rain_depth in enumerate(rain_depths):
        previous_total_volume = sum(volumes)
        step_runoff = 0.0
        for index, cell in enumerate(_CELLS):
            previous_rain = cumulative_rain[index]
            current_rain = previous_rain + rain_depth
            runoff_depth = scs_cn_runoff_increment_mm(
                previous_rain,
                current_rain,
                _CELLS[index].curve_number if cn is None else cn,
                abstraction_ratio,
            )
            runoff_volume = cell.area_m2 * runoff_depth / 1000
            volumes[index] += runoff_volume
            cumulative_rain[index] = current_rain
            step_runoff += runoff_volume

        step_drainage = 0.0
        for index, cell in enumerate(_CELLS):
            drained = min(volumes[index], cell.drainage_capacity_m3_per_s * time_step)
            volumes[index] -= drained
            step_drainage += drained

        step_pumped = 0.0
        step_pump_energy_kwh = 0.0
        for pump_index, pump in enumerate(active_pumps):
            cell_idx = pump.cell_index
            depth_before_pump = volumes[cell_idx] / _CELLS[cell_idx].area_m2
            if depth_before_pump >= pump.h_on_m:
                pump_states[pump_index] = True
            elif depth_before_pump <= pump.h_off_m:
                pump_states[pump_index] = False
            if pump_states[pump_index]:
                pumped = min(volumes[cell_idx], pump.max_flow_m3_per_s * time_step)
                volumes[cell_idx] -= pumped
                step_pumped += pumped
                if pumped > 0:
                    actual_flow = pumped / time_step
                    step_pump_energy_kwh += (
                        pump_power_w(actual_flow, pump.head_m, pump.efficiency)
                        * time_step
                        / 3_600_000.0
                    )

        volumes, step_boundary_outflow, substeps = _route_excess(
            volumes, time_step
        )
        maximum_substeps = max(maximum_substeps, substeps)
        cumulative_runoff += step_runoff
        cumulative_drainage += step_drainage
        cumulative_pumped += step_pumped
        cumulative_pump_energy_kwh += step_pump_energy_kwh
        cumulative_boundary_outflow += step_boundary_outflow
        step_mass_error = (
            sum(volumes)
            - previous_total_volume
            - step_runoff
            + step_drainage
            + step_pumped
            + step_boundary_outflow
        )
        maximum_step_mass_error = max(
            maximum_step_mass_error, abs(step_mass_error)
        )
        if abs(step_mass_error) > VOLUME_TOLERANCE_M3:
            raise RuntimeError("Flood-lite water-volume conservation invariant failed.")

        depths = [
            volume / cell.area_m2 for cell, volume in zip(_CELLS, volumes)
        ]
        peak_depths = [
            max(peak, depth) for peak, depth in zip(peak_depths, depths)
        ]
        series.append(
            {
                "minute": (step_index + 1) * time_step_seconds / 60,
                "rainfall_depth_mm": rain_depth,
                "runoff_volume_m3": step_runoff,
                "pumped_volume_m3": step_pumped,
                "storage_volume_m3": sum(volumes),
                "max_depth_m": max(depths),
                "depths_m": depths,
                "boundary_outflow_m3": step_boundary_outflow,
                "substeps": substeps,
            }
        )

    final_storage = sum(volumes)
    total_mass_error = (
        cumulative_runoff
        - cumulative_drainage
        - cumulative_pumped
        - cumulative_boundary_outflow
        - (final_storage - initial_total_volume)
    )
    if abs(total_mass_error) > VOLUME_TOLERANCE_M3:
        raise RuntimeError("Flood-lite total water-volume balance failed.")

    return {
        "basin_id": BASIN["basin_id"],
        "time_step_seconds": time_step_seconds,
        "curve_number": (
            _CELLS[0].curve_number if cn is None else cn
        ),
        "initial_abstraction_ratio": abstraction_ratio,
        "rainfall_intensity_mm_per_hour": rain_intensity,
        "total_rainfall_mm": sum(rain_depths),
        "cumulative_runoff_volume_m3": cumulative_runoff,
        "cumulative_drainage_volume_m3": cumulative_drainage,
        "pumping_enabled": bool(active_pumps),
        "cumulative_pumped_volume_m3": cumulative_pumped,
        "pump_energy_kwh": cumulative_pump_energy_kwh,
        "pumps": [
            {
                "id": pump.id,
                "cell_id": _CELLS[pump.cell_index].id,
                "max_flow_m3_per_s": pump.max_flow_m3_per_s,
                "h_on_m": pump.h_on_m,
                "h_off_m": pump.h_off_m,
                "final_active": pump_states[idx],
            }
            for idx, pump in enumerate(active_pumps)
        ],
        "cumulative_boundary_outflow_m3": cumulative_boundary_outflow,
        "final_storage_volume_m3": final_storage,
        "max_depth_m": max(peak_depths, default=0.0),
        "peak_depths_by_cell_m": {
            cell.id: peak for cell, peak in zip(_CELLS, peak_depths)
        },
        "mass_balance_error_m3": total_mass_error,
        "maximum_step_mass_error_m3": maximum_step_mass_error,
        "maximum_substeps": maximum_substeps,
        "series": series,
        "final_state": {
            "volumes": list(volumes),
            "cumulative_rain": list(cumulative_rain),
            "pump_states": list(pump_states),
        },
        "validity": {
            "status": "synthetic_proxy",
            "message": (
                "Mạng D8 3 ô tổng hợp; độ sâu là trung bình ô, chưa hiệu chuẩn; "
                "không mô hình nước dềnh ngược, nước sông hoặc mạng cống thủy lực."
            ),
        },
    }


def golden_three_cell_storm() -> list[float]:
    """Return the documented 60-minute example plus 30 dry minutes."""
    rainfall = alternating_block_storm(
        a=1500,
        b=15,
        c=0.75,
        total_minutes=60,
        block_minutes=10,
    )
    return rainfall + [0.0] * 30
