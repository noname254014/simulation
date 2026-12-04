"""MOD-IMP: Depth-to-traffic impact curves and asymmetric hysteresis (section 8)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Mapping, Sequence


UNVERIFIED_VALIDITY_LABEL = {
    "status": "unverified_placeholder",
    "message": (
        "Cảnh báo (unverified placeholder): đường cong tác động ngập, ngưỡng đóng đường "
        "và ánh xạ ô thủy văn→đoạn đường đều là tham số giả định giữ chỗ, chưa hiệu chuẩn "
        "với dữ liệu Hà Nội; không dùng để kết luận ngập hay đóng đường thực tế."
    ),
}


@dataclass(frozen=True)
class VehicleImpactGroup:
    """Vehicle class depth-impact parameters (unverified placeholder values)."""

    id: str
    vehicle_share: float
    pce: float
    h_ok_m: float
    h_stop_m: float


DEFAULT_VEHICLE_GROUPS: tuple[VehicleImpactGroup, ...] = (
    VehicleImpactGroup(id="2W", vehicle_share=0.80, pce=0.3, h_ok_m=0.05, h_stop_m=0.20),
    VehicleImpactGroup(id="CAR", vehicle_share=0.15, pce=1.0, h_ok_m=0.10, h_stop_m=0.35),
    VehicleImpactGroup(id="HV", vehicle_share=0.05, pce=2.0, h_ok_m=0.15, h_stop_m=0.50),
)

DEFAULT_V_F_MIN = 0.2
DEFAULT_T_DWELL_STEPS = 2
DEFAULT_R_REC_PER_STEP = 0.10
DEFAULT_PHI_CLOSE = 0.05
DEFAULT_PHI_OPEN = 0.20
DEFAULT_DELTA_PHI_EVENT = 0.02
DEFAULT_FLOOD_THRESHOLD_M = 0.10

# Synthetic corridor-to-catchment overlap lengths (m) for optional prototype coupling.
DEFAULT_SYNTHETIC_LINK_CELL_WEIGHTS: dict[str, tuple[tuple[str, float], ...]] = {
    "edge-01": (("hyd-01", 600.0),),
    "edge-02": (("hyd-01", 300.0), ("hyd-02", 300.0)),
    "edge-03": (("hyd-02", 300.0), ("hyd-03", 300.0)),
    "edge-04": (("hyd-03", 600.0),),
}


def _finite_non_negative(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a finite number.")
    numeric = float(value)
    if not math.isfinite(numeric) or numeric < 0:
        raise ValueError(f"{name} must be a non-negative finite number.")
    return numeric


def raw_depth_impact_factors(
    depth_m: float,
    *,
    groups: Sequence[VehicleImpactGroup] = DEFAULT_VEHICLE_GROUPS,
    v_f_min: float = DEFAULT_V_F_MIN,
) -> tuple[float, float]:
    """Return raw (phi_q_star, phi_v_star) in [0, 1] for a given water depth (m)."""
    depth = _finite_non_negative(depth_m, "depth_m")
    if isinstance(v_f_min, bool) or not isinstance(v_f_min, (int, float)) or not 0 <= float(v_f_min) <= 1:
        raise ValueError("v_f_min must be in [0, 1].")
    v_min = float(v_f_min)
    if not groups:
        raise ValueError("Vehicle impact groups must be non-empty.")

    weighted_pce = 0.0
    for group in groups:
        if group.vehicle_share < 0 or group.pce <= 0 or not 0 <= group.h_ok_m < group.h_stop_m:
            raise ValueError(f"Invalid depth-impact configuration for group {group.id}.")
        weighted_pce += group.vehicle_share * group.pce
    if weighted_pce <= 0:
        raise ValueError("Total weighted PCE must be positive.")

    phi_q_raw = 0.0
    for group in groups:
        pi_g = (group.vehicle_share * group.pce) / weighted_pce
        if depth <= group.h_ok_m:
            r_g = 1.0
        elif depth >= group.h_stop_m:
            r_g = 0.0
        else:
            r_g = 1.0 - (depth - group.h_ok_m) / (group.h_stop_m - group.h_ok_m)
        phi_q_raw += pi_g * r_g

    phi_q_raw = min(1.0, max(0.0, phi_q_raw))
    phi_v_raw = v_min + (1.0 - v_min) * phi_q_raw
    return phi_q_raw, phi_v_raw


@dataclass
class ImpactFilterState:
    """Asymmetric hysteresis + Schmitt-trigger passability state for one road link."""

    phi_q: float = 1.0
    dwell_count: int = 0
    passable: bool = True


def step_impact_filter(
    state: ImpactFilterState,
    depth_m: float,
    *,
    groups: Sequence[VehicleImpactGroup] = DEFAULT_VEHICLE_GROUPS,
    v_f_min: float = DEFAULT_V_F_MIN,
    t_dwell: int = DEFAULT_T_DWELL_STEPS,
    r_rec: float = DEFAULT_R_REC_PER_STEP,
    phi_close: float = DEFAULT_PHI_CLOSE,
    phi_open: float = DEFAULT_PHI_OPEN,
    delta_phi: float = DEFAULT_DELTA_PHI_EVENT,
) -> dict[str, Any]:
    """Advance the asymmetric hysteresis filter by one sync step (60 s).

    Reduction is immediate when raw capacity factor drops below previous phi_q;
    recovery waits until raw capacity has stayed >= previous phi_q for t_dwell
    steps and then rises by at most r_rec per step. Passability uses a Schmitt
    trigger (phi_close < phi_open) to prevent flickering.
    """
    if not 0 <= phi_close < phi_open <= 1:
        raise ValueError("Schmitt thresholds require 0 <= phi_close < phi_open <= 1.")
    if t_dwell < 0 or r_rec <= 0:
        raise ValueError("t_dwell must be >= 0 and r_rec must be > 0.")

    phi_q_raw, phi_v_raw = raw_depth_impact_factors(
        depth_m, groups=groups, v_f_min=v_f_min
    )
    prev_phi_q = state.phi_q
    prev_passable = state.passable

    if phi_q_raw < prev_phi_q:
        next_phi_q = phi_q_raw
        next_dwell = 0
    else:
        next_dwell = state.dwell_count + 1
        if next_dwell < t_dwell:
            next_phi_q = prev_phi_q
        else:
            next_phi_q = min(phi_q_raw, prev_phi_q + r_rec)

    next_phi_v = float(v_f_min) + (1.0 - float(v_f_min)) * next_phi_q

    if prev_passable and next_phi_q <= phi_close:
        next_passable = False
    elif (not prev_passable) and next_phi_q >= phi_open:
        next_passable = True
    else:
        next_passable = prev_passable

    emit_event = (
        abs(next_phi_q - prev_phi_q) >= delta_phi
        or next_passable != prev_passable
    )

    state.phi_q = next_phi_q
    state.dwell_count = next_dwell
    state.passable = next_passable

    return {
        "depth_m": float(depth_m),
        "phi_q_raw": phi_q_raw,
        "phi_v_raw": phi_v_raw,
        "phi_q": next_phi_q,
        "phi_v": next_phi_v,
        "dwell_count": next_dwell,
        "passable": next_passable,
        "emit_event": emit_event,
    }


def edge_depth_from_cells(
    cell_depths_by_id: Mapping[str, float],
    overlap_weights: Sequence[tuple[str, float]],
    mode: str = "max",
) -> float:
    """Compute road-edge water depth (m) from overlapping hydrology cells (section 7.7)."""
    if mode not in ("max", "length_weighted"):
        raise ValueError(f"Unsupported edge_depth_mode: {mode}")
    if not overlap_weights:
        raise ValueError("Road edge must overlap at least one hydrology cell.")

    overlapping_depths: list[tuple[float, float]] = []
    for cell_id, overlap_length in overlap_weights:
        length = _finite_non_negative(overlap_length, "overlap_length_m")
        if length > 0:
            depth = _finite_non_negative(cell_depths_by_id[cell_id], "cell_depth_m")
            overlapping_depths.append((depth, length))

    if not overlapping_depths:
        raise ValueError("Total overlap length must be positive.")

    if mode == "max":
        return max(depth for depth, _ in overlapping_depths)

    total_length = sum(length for _, length in overlapping_depths)
    if not math.isfinite(total_length) or total_length <= 0:
        raise ValueError("Total overlap length must be positive and finite.")
    return sum(
        depth * length for depth, length in overlapping_depths
    ) / total_length


def compute_link_impact_schedule(
    flood_series: Sequence[Mapping[str, Any]],
    cell_ids: Sequence[str],
    link_ids: Sequence[str],
    *,
    edge_depth_mode: str = "max",
    link_cell_weights: Mapping[str, Sequence[tuple[str, float]]] = DEFAULT_SYNTHETIC_LINK_CELL_WEIGHTS,
    flood_threshold_m: float = DEFAULT_FLOOD_THRESHOLD_M,
) -> dict[str, Any]:
    """Compute per-sync-step MOD-IMP factors and KPI-07 flooded road length."""
    states = {link_id: ImpactFilterState() for link_id in link_ids}
    per_step_links: list[dict[str, dict[str, Any]]] = []
    min_phi_q_by_link = {link_id: 1.0 for link_id in link_ids}
    min_phi_v_by_link = {link_id: 1.0 for link_id in link_ids}
    max_depth_by_link = {link_id: 0.0 for link_id in link_ids}
    closed_steps_by_link = {link_id: 0 for link_id in link_ids}
    max_flooded_road_length_m = 0.0
    events_emitted = 0

    for step in flood_series:
        depths_m = step["depths_m"]
        cell_depths_by_id = {
            cell_id: float(depths_m[idx]) for idx, cell_id in enumerate(cell_ids)
        }
        step_links: dict[str, dict[str, Any]] = {}
        step_flooded_length_m = 0.0

        for link_id in link_ids:
            weights = link_cell_weights.get(link_id, ())
            edge_depth = edge_depth_from_cells(
                cell_depths_by_id, weights, mode=edge_depth_mode
            )
            step_result = step_impact_filter(states[link_id], edge_depth)
            step_links[link_id] = step_result
            min_phi_q_by_link[link_id] = min(
                min_phi_q_by_link[link_id], step_result["phi_q"]
            )
            min_phi_v_by_link[link_id] = min(
                min_phi_v_by_link[link_id], step_result["phi_v"]
            )
            max_depth_by_link[link_id] = max(
                max_depth_by_link[link_id], edge_depth
            )
            if not step_result["passable"]:
                closed_steps_by_link[link_id] += 1
            if step_result["emit_event"]:
                events_emitted += 1
            for cell_id, overlap_length_m in weights:
                if cell_depths_by_id[cell_id] >= flood_threshold_m:
                    step_flooded_length_m += overlap_length_m

        max_flooded_road_length_m = max(max_flooded_road_length_m, step_flooded_length_m)
        per_step_links.append(step_links)

    final_links = per_step_links[-1] if per_step_links else {
        link_id: {
            "depth_m": 0.0,
            "phi_q_raw": 1.0,
            "phi_v_raw": 1.0,
            "phi_q": 1.0,
            "phi_v": 1.0,
            "dwell_count": 0,
            "passable": True,
            "emit_event": False,
        }
        for link_id in link_ids
    }

    return {
        "edge_depth_mode": edge_depth_mode,
        "flood_threshold_m": flood_threshold_m,
        "parameters": {
            "t_dwell_steps": DEFAULT_T_DWELL_STEPS,
            "r_rec_per_step": DEFAULT_R_REC_PER_STEP,
            "phi_close": DEFAULT_PHI_CLOSE,
            "phi_open": DEFAULT_PHI_OPEN,
            "v_f_min": DEFAULT_V_F_MIN,
        },
        "max_flooded_road_length_km": max_flooded_road_length_m / 1000.0,
        "events_emitted": events_emitted,
        "links": {
            link_id: {
                "max_depth_m": max_depth_by_link[link_id],
                "min_phi_q": min_phi_q_by_link[link_id],
                "min_phi_v": min_phi_v_by_link[link_id],
                "final_phi_q": final_links[link_id]["phi_q"],
                "final_phi_v": final_links[link_id]["phi_v"],
                "final_passable": final_links[link_id]["passable"],
                "impassable_minutes": closed_steps_by_link[link_id],
            }
            for link_id in link_ids
        },
        "per_step_links": per_step_links,
        "validity": UNVERIFIED_VALIDITY_LABEL,
    }
