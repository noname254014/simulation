"""Deterministic Cell Transmission Model for a small synthetic road corridor."""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Sequence

import invariants as invariants_mod
import ingest as ingest_mod
from contracts import validate_scenario_request
from hydrology import (
    BASIN,
    BASIN_BYTES,
    alternating_block_storm,
    run_flood_lite,
)
from impact import UNVERIFIED_VALIDITY_LABEL, compute_link_impact_schedule
from microbridge import (
    DEFAULT_IDM,
    advance_micro_bridge,
    idm_equilibrium_capacity,
    idm_jam_density,
)


ROOT = Path(__file__).resolve().parent
NETWORK_PATH = ROOT / "data" / "network.json"
_NETWORK_BYTES = NETWORK_PATH.read_bytes()
NETWORK = json.loads(_NETWORK_BYTES)
DATASET_BYTES = (
    b"network.json\0"
    + _NETWORK_BYTES
    + b"\0hydrology_basin.json\0"
    + BASIN_BYTES
)
DATASET_SHA256 = hashlib.sha256(DATASET_BYTES).hexdigest()
DATASET_ID = "hcos-synthetic-demo-v2"
CELL_LENGTH_M = float(NETWORK["cell_length_m"])
STEP_SECONDS = 5
MAX_REQUEST_BYTES = 64 * 1024
MIN_CTM_FREE_SPEED_MPS = 0.5
MAX_EFFECTIVE_CRITICAL_DENSITY_RATIO = 0.8
_CODE_FILES = (
    "analysis.py",
    "auth.py",
    "contracts.py",
    "database.py",
    "hydrology.py",
    "impact.py",
    "microbridge.py",
    "middleware.py",
    "simulator.py",
    "store.py",
    "server.py",
)
CODE_SHA256 = hashlib.sha256(
    b"".join(
        file_name.encode("utf-8") + b"\0" + (ROOT / file_name).read_bytes()
        for file_name in _CODE_FILES
    )
).hexdigest()

_LINKS = NETWORK["links"]
_LINK_INDEX = {link["id"]: index for index, link in enumerate(_LINKS)}
_LINK_IDS = tuple(link["id"] for link in _LINKS)
_NODE_APPROACH_LINKS = {
    node["id"]: tuple(
        link["id"] for link in _LINKS if link["to_node"] == node["id"]
    )
    for node in NETWORK["nodes"]
    if node["type"] == "junction"
}
_LINK_BOUNDARY_NODES = {
    link["id"]: (link["from_node"], link["to_node"]) for link in _LINKS
}
_CELL_IDS = tuple(cell["id"] for cell in BASIN["cells"])


def validate_request(payload: Any) -> dict[str, Any]:
    """Validate the public simulation request and return its normalized form."""
    return validate_scenario_request(
        payload, _LINK_INDEX, _NODE_APPROACH_LINKS, _LINK_BOUNDARY_NODES
    )


def _triangular_parameters(link: dict[str, Any]) -> tuple[float, float, float, float]:
    free_speed = float(link["free_speed_mps"])
    capacity = float(link["capacity_pcu_per_hour_per_lane"])
    jam_density = float(link["jam_density_pcu_per_km_per_lane"]) / 1000
    critical_density = (capacity / 3600) / free_speed
    backward_wave_speed = (capacity / 3600) / (jam_density - critical_density)
    return free_speed, critical_density, jam_density, backward_wave_speed


def _keyed_demand_factor(seed: int, step: int) -> float:
    """A small, repeatable demand pulse without runtime-dependent random state."""
    value = (seed * 1_103_515_245 + step * 12_345 + 12_345) & 0x7FFFFFFF
    return 0.9 + (value % 201) / 1000


def _effective_cell_waves(
    cell: dict[str, Any], capacity_factor: float, speed_factor: float
) -> tuple[float, float, float, bool]:
    """Return effective free/congested CFL, capacity factor, and clamp flag."""
    fd = _effective_cell_fd(cell, capacity_factor, speed_factor)
    if fd is None:
        # Compatibility for small unit-level CTM fixtures without FD metadata.
        return (
            float(cell["lambda"]) * speed_factor,
            float(cell["omega"]) * capacity_factor,
            capacity_factor,
            False,
        )

    base_free_speed = float(cell["free_speed"])
    base_wave_speed = float(cell["backward_wave_speed"])
    effective_free_speed = float(fd["free_speed_mps"])
    effective_wave_speed = float(fd["backward_wave_speed_mps"])
    eff_lambda = float(cell["lambda"]) * effective_free_speed / base_free_speed
    eff_omega = (
        float(cell["omega"]) * effective_wave_speed / base_wave_speed
        if effective_wave_speed > 0.0
        else 0.0
    )
    return (
        eff_lambda,
        eff_omega,
        float(fd["capacity_factor"]),
        bool(fd["critical_density_clamped"]),
    )


def _effective_cell_fd(
    cell: dict[str, Any], capacity_factor: float, speed_factor: float
) -> dict[str, float | bool] | None:
    """Build one consistent triangular FD using SI speed and density units."""
    if any(
        not math.isfinite(value) or not 0.0 <= value <= 1.0
        for value in (capacity_factor, speed_factor)
    ):
        raise ValueError("E-SIM-012: capacity/speed factors must be finite and within [0,1].")
    if capacity_factor > speed_factor + 1e-12:
        raise ValueError(
            "E-SIM-012: dynamic CTM requires capacity_factor <= speed_factor."
        )

    required = ("free_speed", "critical_density", "jam_density", "backward_wave_speed")
    if any(name not in cell for name in required):
        return None
    free_speed = float(cell["free_speed"])
    critical_density = float(cell["critical_density"])
    jam_density = float(cell["jam_density"])
    backward_wave_speed = float(cell["backward_wave_speed"])
    if (
        not all(math.isfinite(value) for value in (
            free_speed, critical_density, jam_density, backward_wave_speed
        ))
        or free_speed <= 0.0
        or critical_density <= 0.0
        or jam_density <= critical_density
        or backward_wave_speed <= 0.0
    ):
        raise ValueError("E-SIM-012: CTM base fundamental diagram is outside its valid domain.")

    effective_free_speed = max(
        MIN_CTM_FREE_SPEED_MPS, free_speed * speed_factor
    )
    base_capacity_per_lane = free_speed * critical_density
    requested_capacity_per_lane = base_capacity_per_lane * capacity_factor
    effective_critical_density = requested_capacity_per_lane / effective_free_speed
    max_critical_density = MAX_EFFECTIVE_CRITICAL_DENSITY_RATIO * jam_density
    clamped = effective_critical_density > max_critical_density
    if clamped:
        effective_critical_density = max_critical_density
        effective_capacity_per_lane = effective_free_speed * effective_critical_density
    else:
        effective_capacity_per_lane = requested_capacity_per_lane
    effective_capacity_factor = effective_capacity_per_lane / base_capacity_per_lane
    effective_wave_speed = (
        effective_capacity_per_lane / (jam_density - effective_critical_density)
        if effective_capacity_per_lane > 0.0
        else 0.0
    )
    return {
        "free_speed_mps": effective_free_speed,
        "critical_density": effective_critical_density,
        "jam_density": jam_density,
        "backward_wave_speed_mps": effective_wave_speed,
        "capacity_factor": effective_capacity_factor,
        "critical_density_clamped": clamped,
    }


def _green_measure_until(
    time_seconds: float,
    cycle_seconds: float,
    windows: Sequence[Sequence[float]],
) -> float:
    cycle_index = math.floor(time_seconds / cycle_seconds)
    phase_seconds = time_seconds - cycle_index * cycle_seconds
    green_per_cycle = math.fsum(end - start for start, end in windows)
    elapsed = cycle_index * green_per_cycle
    return elapsed + math.fsum(
        max(0.0, min(phase_seconds, end) - start) for start, end in windows
    )


def _node_control_factor(
    control: dict[str, Any] | None,
    incoming_link_id: str | None,
    time_start_seconds: float,
    step_seconds: float,
) -> float:
    if control is None:
        return 1.0
    mode = control["mode"]
    if mode == "stop":
        return float(control["stop_factor"])
    if control["signal_mode"] == "average":
        return float(control["green_ratio_by_link"][str(incoming_link_id)])
    cycle = float(control["cycle_seconds"])
    offset = float(control["offset_seconds"])
    windows = control["green_windows_by_link"][str(incoming_link_id)]
    green_seconds = (
        _green_measure_until(time_start_seconds + step_seconds - offset, cycle, windows)
        - _green_measure_until(time_start_seconds - offset, cycle, windows)
    )
    return min(1.0, max(0.0, green_seconds / step_seconds))


def _apply_node_control(
    junction: dict[str, Any],
    sending: Sequence[float],
    time_start_seconds: float,
    step_seconds: float,
) -> list[float]:
    control = junction.get("control")
    if control is None:
        return [float(value) for value in sending]
    incoming_ids = junction.get("incoming_link_ids")
    if not isinstance(incoming_ids, list) or len(incoming_ids) != len(sending):
        raise ValueError("Controlled CTM junctions require aligned incoming link ids.")
    factors = [
        _node_control_factor(control, link_id, time_start_seconds, step_seconds)
        for link_id in incoming_ids
    ]
    return [float(value) * factor for value, factor in zip(sending, factors)]


def _waterfill(
    caps: Sequence[float], weights: Sequence[float], total: float
) -> list[float]:
    """Allocate a constrained node capacity with weighted max-min water-filling."""
    if not caps or len(caps) != len(weights):
        raise ValueError("Water-fill caps and weights must be non-empty and aligned.")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or value < 0
        for value in caps
    ):
        raise ValueError("Water-fill caps must be finite and non-negative.")
    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(float(value))
        or value <= 0
        for value in weights
    ):
        raise ValueError("Water-fill weights must be finite and positive.")
    if (
        isinstance(total, bool)
        or not isinstance(total, (int, float))
        or not math.isfinite(float(total))
        or total < 0
    ):
        raise ValueError("Water-fill total must be finite and non-negative.")

    allocation = [0.0] * len(caps)
    remaining = float(total)
    active = [index for index, cap in enumerate(caps) if cap > 0]
    while active and remaining > 0:
        weight_sum = math.fsum(float(weights[index]) for index in active)
        shares = {
            index: remaining * float(weights[index]) / weight_sum
            for index in active
        }
        saturated = [index for index in active if caps[index] <= shares[index]]
        if not saturated:
            for index in active:
                allocation[index] = shares[index]
            break
        for index in saturated:
            allocation[index] = float(caps[index])
            remaining = max(0.0, remaining - allocation[index])
        active = [index for index in active if index not in set(saturated)]
    return allocation


def _node_flows(
    sending: Sequence[float],
    receiving: Sequence[float],
    turning_proportions: Sequence[Sequence[float]],
    priorities: Sequence[float],
) -> tuple[list[float], list[list[float]]]:
    """Return FIFO-constrained incoming and movement flows for one node."""
    incoming_count = len(sending)
    outgoing_count = len(receiving)
    if (
        incoming_count == 0
        or outgoing_count == 0
        or len(turning_proportions) != incoming_count
        or len(priorities) != incoming_count
    ):
        raise ValueError("Node inputs, movements, and priorities must be aligned.")

    for value in sending:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or value < 0
        ):
            raise ValueError("Node sending flows must be finite and non-negative.")
    for value in receiving:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or math.isnan(float(value))
            or value < 0
        ):
            raise ValueError("Node receiving flows must be non-negative.")
    for value in priorities:
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(float(value))
            or value <= 0
        ):
            raise ValueError("Node priorities must be finite and positive.")

    proportions: list[list[float]] = []
    for row in turning_proportions:
        if len(row) != outgoing_count:
            raise ValueError("Each turning row must match the outgoing movements.")
        if any(
            isinstance(value, bool) or not isinstance(value, (int, float))
            for value in row
        ):
            raise ValueError("Turning proportions must be numbers.")
        values = [float(value) for value in row]
        if any(not math.isfinite(value) or value < 0 for value in values):
            raise ValueError("Turning proportions must be finite and non-negative.")
        if abs(math.fsum(values) - 1.0) > 1e-12:
            raise ValueError("Each turning row must sum to one.")
        proportions.append(values)

    movement_demand = [
        [
            proportions[incoming][outgoing] * float(sending[incoming])
            for outgoing in range(outgoing_count)
        ]
        for incoming in range(incoming_count)
    ]
    allocated = [[0.0] * outgoing_count for _ in range(incoming_count)]
    for outgoing in range(outgoing_count):
        caps = [
            movement_demand[incoming][outgoing]
            for incoming in range(incoming_count)
        ]
        total_demand = math.fsum(caps)
        if total_demand <= receiving[outgoing]:
            for incoming, cap in enumerate(caps):
                allocated[incoming][outgoing] = cap
        else:
            shares = _waterfill(caps, priorities, float(receiving[outgoing]))
            for incoming, share in enumerate(shares):
                allocated[incoming][outgoing] = share

    incoming_flows = []
    for incoming in range(incoming_count):
        positive_movements = [
            outgoing
            for outgoing, proportion in enumerate(proportions[incoming])
            if proportion > 0
        ]
        if sending[incoming] == 0:
            incoming_flows.append(0.0)
            continue
        flow_fraction = min(
            allocated[incoming][outgoing]
            / movement_demand[incoming][outgoing]
            for outgoing in positive_movements
        )
        incoming_flows.append(float(sending[incoming]) * flow_fraction)

    movement_flows = [
        [
            proportions[incoming][outgoing] * incoming_flows[incoming]
            for outgoing in range(outgoing_count)
        ]
        for incoming in range(incoming_count)
    ]
    return incoming_flows, movement_flows


def _linear_ctm_topology(cell_count: int) -> dict[str, Any]:
    return {
        "origin_cells": [0],
        "origin_turning_proportions": [1.0],
        "internal_connections": [(index, index + 1) for index in range(cell_count - 1)],
        "junctions": [],
        "sink_cells": [cell_count - 1],
    }


def _validate_ctm_topology(
    topology: dict[str, Any], cell_count: int
) -> dict[str, Any]:
    """Validate cell-to-cell routing so each cell has one upstream and downstream node."""
    origin_cells = topology.get("origin_cells")
    sink_cells = topology.get("sink_cells")
    internal_connections = topology.get("internal_connections")
    junctions = topology.get("junctions")
    if (
        not isinstance(origin_cells, list)
        or not origin_cells
        or not isinstance(sink_cells, list)
        or not sink_cells
        or not isinstance(internal_connections, list)
        or not isinstance(junctions, list)
    ):
        raise ValueError("CTM topology requires origin, sink, and connection lists.")

    def checked_indexes(raw: Any, label: str) -> list[int]:
        if not isinstance(raw, list) or not raw:
            raise ValueError(f"CTM topology {label} must be a non-empty list.")
        indexes = []
        for value in raw:
            if isinstance(value, bool) or not isinstance(value, int):
                raise ValueError(f"CTM topology {label} must contain cell indexes.")
            if not 0 <= value < cell_count:
                raise ValueError(f"CTM topology {label} contains an out-of-range cell.")
            indexes.append(value)
        if len(set(indexes)) != len(indexes):
            raise ValueError(f"CTM topology {label} cannot repeat cells.")
        return indexes

    origin_cells = checked_indexes(origin_cells, "origin_cells")
    sink_cells = checked_indexes(sink_cells, "sink_cells")
    origin_turns = topology.get("origin_turning_proportions")
    if not isinstance(origin_turns, list) or len(origin_turns) != len(origin_cells):
        raise ValueError("CTM origin turning proportions must match origin cells.")
    _node_flows([0.0], [0.0] * len(origin_cells), [origin_turns], [1.0])

    normalized_connections = []
    for pair in internal_connections:
        if (
            not isinstance(pair, (list, tuple))
            or len(pair) != 2
            or any(isinstance(index, bool) or not isinstance(index, int) for index in pair)
        ):
            raise ValueError("CTM internal connections must be cell-index pairs.")
        source, target = pair
        if not (0 <= source < cell_count and 0 <= target < cell_count):
            raise ValueError("CTM internal connections contain an out-of-range cell.")
        normalized_connections.append((source, target))

    normalized_junctions = []
    for junction in junctions:
        if not isinstance(junction, dict):
            raise ValueError("CTM junction entries must be objects.")
        incoming_cells = checked_indexes(junction.get("incoming_cells"), "incoming_cells")
        outgoing_cells = checked_indexes(junction.get("outgoing_cells"), "outgoing_cells")
        turns = junction.get("turning_proportions")
        priorities = junction.get("priorities")
        if not isinstance(turns, list) or not isinstance(priorities, list):
            raise ValueError("CTM junction turns and priorities must be lists.")
        _node_flows(
            [0.0] * len(incoming_cells),
            [0.0] * len(outgoing_cells),
            turns,
            priorities,
        )
        normalized_junctions.append(
            {
                "incoming_cells": incoming_cells,
                "outgoing_cells": outgoing_cells,
                "turning_proportions": turns,
                "priorities": priorities,
                "node_id": junction.get("node_id"),
                "incoming_link_ids": junction.get("incoming_link_ids"),
                "control": junction.get("control"),
            }
        )

    upstream_assignments = origin_cells + [
        target for _, target in normalized_connections
    ] + [
        cell
        for junction in normalized_junctions
        for cell in junction["outgoing_cells"]
    ]
    downstream_assignments = [
        source for source, _ in normalized_connections
    ] + [
        cell
        for junction in normalized_junctions
        for cell in junction["incoming_cells"]
    ] + sink_cells
    if sorted(upstream_assignments) != list(range(cell_count)) or sorted(
        downstream_assignments
    ) != list(range(cell_count)):
        raise ValueError(
            "Every CTM cell must have exactly one upstream and downstream connection."
        )

    return {
        "origin_cells": origin_cells,
        "origin_turning_proportions": origin_turns,
        "internal_connections": normalized_connections,
        "junctions": normalized_junctions,
        "sink_cells": sink_cells,
    }


def _network_ctm_topology(
    cells: list[dict[str, Any]],
    micro_link_index: int | None = None,
    node_controls: dict[str, dict[str, Any]] | None = None,
) -> dict[str, Any]:
    node_by_id = {node["id"]: node for node in NETWORK["nodes"]}
    links_by_node = {
        node_id: {
            "incoming": [],
            "outgoing": [],
        }
        for node_id in node_by_id
    }
    link_cells: dict[int, list[int]] = {index: [] for index in range(len(_LINKS))}
    for cell_index, cell in enumerate(cells):
        link_cells[int(cell["link_index"])].append(cell_index)
    internal_connections = []
    for link_index, link in enumerate(_LINKS):
        if link["from_node"] not in node_by_id or link["to_node"] not in node_by_id:
            raise ValueError(f"Network link {link['id']} references an unknown node.")
        cell_indexes = link_cells[link_index]
        if not cell_indexes and link_index != micro_link_index:
            raise ValueError(f"Network link {link['id']} contains no CTM cells.")
        links_by_node[link["from_node"]]["outgoing"].append(link_index)
        links_by_node[link["to_node"]]["incoming"].append(link_index)
        internal_connections.extend(zip(cell_indexes, cell_indexes[1:]))

    origin_nodes = [node for node in NETWORK["nodes"] if node["type"] == "origin"]
    if len(origin_nodes) != 1:
        raise ValueError("The simulation currently requires exactly one origin node.")
    origin = origin_nodes[0]
    origin_links = links_by_node[origin["id"]]["outgoing"]
    topology = {
        "origin_cells": [link_cells[index][0] for index in origin_links],
        "origin_turning_proportions": origin.get(
            "turning_proportions", [1.0] * len(origin_links)
        ),
        "internal_connections": list(internal_connections),
        "junctions": [],
        "sink_cells": [],
    }
    for node in NETWORK["nodes"]:
        links = links_by_node[node["id"]]
        if node["type"] == "junction":
            incoming_cells = [
                link_cells[index][-1]
                for index in links["incoming"]
                if link_cells[index]
            ]
            outgoing_cells = [
                link_cells[index][0]
                for index in links["outgoing"]
                if link_cells[index]
            ]
            if not incoming_cells or not outgoing_cells:
                boundary_nodes = (
                    {
                        _LINKS[micro_link_index]["from_node"],
                        _LINKS[micro_link_index]["to_node"],
                    }
                    if micro_link_index is not None
                    else set()
                )
                if node["id"] not in boundary_nodes:
                    raise ValueError("Micro bridge can only replace an interior corridor link.")
                continue
            topology["junctions"].append(
                {
                    "incoming_cells": incoming_cells,
                    "outgoing_cells": outgoing_cells,
                    "turning_proportions": node.get("turning_proportions"),
                    "priorities": node.get("priorities"),
                    "node_id": node["id"],
                    "incoming_link_ids": [
                        _LINKS[index]["id"]
                        for index in links["incoming"]
                        if link_cells[index]
                    ],
                    "control": (node_controls or {}).get(node["id"]),
                }
            )
        elif node["type"] == "sink":
            topology["sink_cells"].extend(
                link_cells[index][-1] for index in links["incoming"]
            )
        elif node["type"] != "origin":
            raise ValueError(f"Unknown network node type: {node['type']}.")
    if micro_link_index is not None:
        micro_link = _LINKS[micro_link_index]
        predecessors = [
            index for index, link in enumerate(_LINKS)
            if link["to_node"] == micro_link["from_node"]
        ]
        successors = [
            index for index, link in enumerate(_LINKS)
            if link["from_node"] == micro_link["to_node"]
        ]
        if (
            len(predecessors) != 1
            or len(successors) != 1
            or not link_cells[predecessors[0]]
            or not link_cells[successors[0]]
        ):
            raise ValueError("Micro bridge requires one upstream and downstream CTM link.")
        topology["internal_connections"].append(
            (link_cells[predecessors[0]][-1], link_cells[successors[0]][0])
        )
    return _validate_ctm_topology(topology, len(cells))


def _simulate_ctm(
    cells: list[dict[str, Any]],
    demand_per_step: list[float],
    exit_capacity_per_step: list[float],
    step_seconds: float,
    cell_length_m: float,
    buffer_origin_demand: bool = False,
    initial_counts: list[float] | None = None,
    initial_origin_queue: float = 0.0,
    capacity_factor_schedule: Sequence[Sequence[float]] | None = None,
    speed_factor_schedule: Sequence[Sequence[float]] | None = None,
    receiving_enabled_schedule: Sequence[Sequence[bool]] | None = None,
    topology: dict[str, Any] | None = None,
    micro_bridge: dict[str, Any] | None = None,
    micro_schedule: Sequence[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    if (
        not cells
        or not demand_per_step
        or len(demand_per_step) != len(exit_capacity_per_step)
    ):
        raise ValueError("CTM cells and boundary schedules must be non-empty and aligned.")
    if capacity_factor_schedule is not None and len(capacity_factor_schedule) != len(demand_per_step):
        raise ValueError("capacity_factor_schedule length must match demand_per_step.")
    if speed_factor_schedule is not None and len(speed_factor_schedule) != len(demand_per_step):
        raise ValueError("speed_factor_schedule length must match demand_per_step.")
    if receiving_enabled_schedule is not None and len(receiving_enabled_schedule) != len(demand_per_step):
        raise ValueError("receiving_enabled_schedule length must match demand_per_step.")
    if micro_bridge is not None and (
        micro_schedule is None or len(micro_schedule) != len(demand_per_step)
    ):
        raise ValueError("micro_schedule must align with demand_per_step when enabled.")

    for schedule_name, schedule in (
        ("capacity_factor_schedule", capacity_factor_schedule),
        ("speed_factor_schedule", speed_factor_schedule),
        ("receiving_enabled_schedule", receiving_enabled_schedule),
    ):
        if schedule is not None and any(len(row) != len(cells) for row in schedule):
            raise ValueError(f"{schedule_name} rows must match the number of cells.")

    network = _validate_ctm_topology(
        topology if topology is not None else _linear_ctm_topology(len(cells)),
        len(cells),
    )
    counts = initial_counts.copy() if initial_counts is not None else [0.0] * len(cells)
    if len(counts) != len(cells) or any(
        not math.isfinite(count)
        or count < 0
        or count > float(cell["storage"])
        for count, cell in zip(counts, cells)
    ):
        raise ValueError("Initial CTM counts must fit each cell's storage.")
    if not math.isfinite(initial_origin_queue) or initial_origin_queue < 0:
        raise ValueError("initial_origin_queue must be a non-negative finite number.")
    micro_state: dict[str, Any] | None = (
        {"vehicles": [], "next_id": 1, "entry_queue_pcu": 0.0}
        if micro_bridge is not None else None
    )
    initial_inventory = sum(counts) + initial_origin_queue
    origin_queue = initial_origin_queue
    cumulative_demand = 0.0
    total_inflow = 0.0
    total_outflow = 0.0
    total_system_time_pcu_seconds = 0.0
    total_origin_queue_time_pcu_seconds = 0.0
    total_distance_pcu_m = 0.0
    max_cfl = 0.0
    max_relative_mass_error = 0.0
    max_storage_excess = 0.0
    max_micro_relative_mass_error = 0.0
    node_control_reduced_sending_pcu = 0.0
    fd_adjusted_cell_steps = 0
    min_cell_count = min(counts, default=0.0)
    states: list[dict[str, Any]] = []

    for step, (demand, exit_capacity) in enumerate(
        zip(demand_per_step, exit_capacity_per_step)
    ):
        if not math.isfinite(demand) or demand < 0:
            raise ValueError(f"Invalid CTM demand at step {step}.")
        if math.isnan(exit_capacity) or exit_capacity < 0:
            raise ValueError(f"Invalid CTM exit capacity at step {step}.")

        sending: list[float] = []
        receiving: list[float] = []
        effective_capacity_factors: list[float] = []
        for index, cell in enumerate(cells):
            capacity_factor = (
                float(capacity_factor_schedule[step][index])
                if capacity_factor_schedule is not None
                else float(cell.get("capacity_factor", 1.0))
            )
            speed_factor = (
                float(speed_factor_schedule[step][index])
                if speed_factor_schedule is not None
                else float(cell.get("speed_factor", 1.0))
            )
            eff_lambda, eff_omega, effective_capacity_factor, fd_clamped = _effective_cell_waves(
                cell, capacity_factor, speed_factor
            )
            if fd_clamped:
                fd_adjusted_cell_steps += 1
            effective_capacity_factors.append(effective_capacity_factor)
            cell_cfl = max(eff_lambda, eff_omega)
            max_cfl = max(max_cfl, cell_cfl)
            if cell_cfl > 1.0 + 1e-12:
                raise RuntimeError(f"CFL condition violated at step {step}, cell {index}.")
            sending.append(
                min(
                    eff_lambda * counts[index],
                    float(cell["capacity_per_step"]) * effective_capacity_factor,
                )
            )
            receiving_enabled = (
                receiving_enabled_schedule[step][index]
                if receiving_enabled_schedule is not None
                else True
            )
            receiving.append(
                min(
                    float(cell["capacity_per_step"]) * effective_capacity_factor,
                    eff_omega * max(0.0, float(cell["storage"]) - counts[index]),
                )
                if receiving_enabled
                else 0.0
            )

        cell_inflows = [0.0] * len(cells)
        cell_outflows = [0.0] * len(cells)
        available_demand = demand + (origin_queue if buffer_origin_demand else 0.0)
        _, source_movements = _node_flows(
            [available_demand],
            [receiving[index] for index in network["origin_cells"]],
            [network["origin_turning_proportions"]],
            [1.0],
        )
        for cell_index, flow in zip(network["origin_cells"], source_movements[0]):
            cell_inflows[cell_index] = flow
        inflow = sum(source_movements[0])
        next_origin_queue = (
            available_demand - inflow if buffer_origin_demand else 0.0
        )

        for source, target in network["internal_connections"]:
            if (
                micro_bridge is not None
                and source == micro_bridge["source_cell"]
                and target == micro_bridge["target_cell"]
            ):
                continue
            flows, _ = _node_flows(
                [sending[source]], [receiving[target]], [[1.0]], [1.0]
            )
            cell_outflows[source] = flows[0]
            cell_inflows[target] = flows[0]

        micro_step: dict[str, Any] | None = None
        if micro_bridge is not None and micro_state is not None and micro_schedule is not None:
            micro_link = _LINKS[int(micro_bridge["link_index"])]
            impact = micro_schedule[step]
            speed_factor = float(impact["speed_factor"])
            capacity_factor = float(impact["capacity_factor"])
            closed = bool(impact["closed"])
            idm_params = {**DEFAULT_IDM, "v0": float(micro_bridge["free_speed_mps"]) * max(0.05, speed_factor)}
            idm_capacity, _ = idm_equilibrium_capacity(idm_params)
            matched_capacity_per_lane = min(
                float(micro_bridge["macro_capacity_per_hour_per_lane"]) * capacity_factor,
                idm_capacity,
            )
            matched_capacity = matched_capacity_per_lane * int(micro_bridge["lanes"])
            capacity_pcu = matched_capacity * step_seconds / 3600
            exit_limit = math.floor(
                min(receiving[int(micro_bridge["target_cell"])], capacity_pcu) + 1e-12
            )
            inventory_before = len(micro_state["vehicles"]) + float(micro_state["entry_queue_pcu"])
            micro_step = advance_micro_bridge(
                micro_state,
                length_m=float(micro_bridge["length_m"]),
                lanes=int(micro_bridge["lanes"]),
                step_seconds=step_seconds,
                entry_offer_pcu=sending[int(micro_bridge["source_cell"])],
                entry_capacity_pcu=capacity_pcu,
                exit_limit=exit_limit,
                params=idm_params,
                allow_entry=not closed and capacity_factor > 0,
                allow_exit=not closed and capacity_factor > 0,
                pause_vehicles=closed,
            )
            cell_outflows[int(micro_bridge["source_cell"])] = float(micro_step["entry_flow_pcu"])
            cell_inflows[int(micro_bridge["target_cell"])] = float(micro_step["exits"])
            inventory_after = len(micro_state["vehicles"]) + float(micro_state["entry_queue_pcu"])
            micro_balance_error = (
                inventory_before
                + float(micro_step["entry_flow_pcu"])
                - float(micro_step["exits"])
                - inventory_after
            )
            max_micro_relative_mass_error = max(
                max_micro_relative_mass_error,
                abs(micro_balance_error) / max(1.0, inventory_before + float(micro_step["entry_flow_pcu"])),
            )
            if abs(micro_balance_error) > 1e-8 * max(1.0, inventory_before + float(micro_step["entry_flow_pcu"])):
                raise RuntimeError("Micro bridge vehicle conservation invariant failed.")
            micro_step.update(
                {
                    "capacity_factor": capacity_factor,
                    "speed_factor": speed_factor,
                    "closed": closed,
                    "matched_capacity_pcu_per_hour": matched_capacity,
                    "idm_capacity_pcu_per_hour_per_lane": idm_capacity,
                    "macro_capacity_pcu_per_hour_per_lane": float(micro_bridge["macro_capacity_per_hour_per_lane"]),
                }
            )

        for junction in network["junctions"]:
            node_sending = [
                sending[index] for index in junction["incoming_cells"]
            ]
            controlled_sending = _apply_node_control(
                junction,
                node_sending,
                step * step_seconds,
                step_seconds,
            )
            node_control_reduced_sending_pcu += math.fsum(
                raw - controlled
                for raw, controlled in zip(node_sending, controlled_sending)
            )
            incoming_flows, movement_flows = _node_flows(
                controlled_sending,
                [receiving[index] for index in junction["outgoing_cells"]],
                junction["turning_proportions"],
                junction["priorities"],
            )
            for cell_index, flow in zip(junction["incoming_cells"], incoming_flows):
                cell_outflows[cell_index] = flow
            for outgoing_index, cell_index in enumerate(junction["outgoing_cells"]):
                cell_inflows[cell_index] = sum(
                    row[outgoing_index] for row in movement_flows
                )

        sink_flows, _ = _node_flows(
            [sending[index] for index in network["sink_cells"]],
            [exit_capacity],
            [[1.0] for _ in network["sink_cells"]],
            [1.0] * len(network["sink_cells"]),
        )
        for cell_index, flow in zip(network["sink_cells"], sink_flows):
            cell_outflows[cell_index] = flow
        outflow = sum(sink_flows)

        next_counts = [
            count + inflow_to_cell - outflow_from_cell
            for count, inflow_to_cell, outflow_from_cell in zip(
                counts, cell_inflows, cell_outflows
            )
        ]
        for index, cell in enumerate(cells):
            if not math.isfinite(next_counts[index]):
                raise RuntimeError(f"Non-finite vehicle count in cell {index}.")
            min_cell_count = min(min_cell_count, next_counts[index])
            if next_counts[index] < -1e-10:
                raise RuntimeError(f"Negative vehicle count in cell {index}.")
            storage_excess = next_counts[index] - float(cell["storage"])
            max_storage_excess = max(max_storage_excess, storage_excess)
            if storage_excess > 1e-8:
                raise RuntimeError(f"Cell storage exceeded in cell {index}.")

        counts = [max(0.0, count) for count in next_counts]
        origin_queue = next_origin_queue
        cumulative_demand += demand
        total_inflow += inflow
        total_outflow += outflow
        micro_inventory = (
            len(micro_state["vehicles"]) + float(micro_state["entry_queue_pcu"])
            if micro_state is not None else 0.0
        )
        total_system_time_pcu_seconds += (sum(counts) + micro_inventory) * step_seconds
        total_origin_queue_time_pcu_seconds += origin_queue * step_seconds
        if micro_bridge is None:
            total_distance_pcu_m += sum(cell_outflows) * cell_length_m
        else:
            total_distance_pcu_m += (
                sum(cell_outflows) * cell_length_m
                + float(micro_step["distance_m"] if micro_step is not None else 0.0)
            )
        system_input = cumulative_demand if buffer_origin_demand else total_inflow
        mass_balance_error = (
            initial_inventory + system_input - total_outflow - sum(counts) - micro_inventory - origin_queue
        )
        rel_error = abs(mass_balance_error) / max(1.0, system_input)
        max_relative_mass_error = max(max_relative_mass_error, rel_error)
        if abs(mass_balance_error) > 1e-8 * max(1.0, system_input):
            raise RuntimeError("Vehicle conservation invariant failed.")
        states.append(
            {
                "counts": counts.copy(),
                "cell_outflows": cell_outflows.copy(),
                "effective_capacity_factors": effective_capacity_factors,
                "origin_queue": origin_queue,
                "cumulative_demand": cumulative_demand,
                "total_inflow": total_inflow,
                "total_outflow": total_outflow,
                "mass_balance_error": mass_balance_error,
                "micro": dict(micro_step) if micro_step is not None else None,
            }
        )

    return {
        "counts": counts,
        "origin_queue": origin_queue,
        "cumulative_demand": cumulative_demand,
        "total_inflow": total_inflow,
        "total_outflow": total_outflow,
        "total_system_time_pcu_seconds": total_system_time_pcu_seconds,
        "total_origin_queue_time_pcu_seconds": total_origin_queue_time_pcu_seconds,
        "total_distance_pcu_m": total_distance_pcu_m,
        "mass_balance_error": mass_balance_error,
        "invariants": {
            "inv_01_max_relative_mass_error": max_relative_mass_error,
            "inv_02_max_cfl": max_cfl,
            "inv_06_max_storage_excess_pcu": max_storage_excess,
            "inv_09_min_cell_count_pcu": min_cell_count,
            "inv_01_micro_bridge_max_relative_mass_error": max_micro_relative_mass_error,
            "inv_01_micro_bridge_mass_passed": max_micro_relative_mass_error <= 1e-8,
            "node_control_reduced_sending_pcu": node_control_reduced_sending_pcu,
            "inv_02_dynamic_fd_adjusted_cell_steps": fd_adjusted_cell_steps,
            "warning_codes": ["E-SIM-012"] if fd_adjusted_cell_steps else [],
            "all_passed": True,
        },
        "states": states,
    }


def _digest(value: Any) -> str:
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def _run_once(
    scenario: dict[str, Any],
    reduction_percent: float,
    *,
    impact_steps: Sequence[dict[str, dict[str, Any]]] | None = None,
) -> dict[str, Any]:
    cells: list[dict[str, float | int]] = []
    micro_link_index = (
        _LINK_INDEX[scenario["micro_link_id"]]
        if scenario.get("micro_link_id") is not None
        else None
    )
    for link_index, link in enumerate(_LINKS):
        if link_index == micro_link_index:
            continue
        free_speed, critical_density, jam_density, backward_wave_speed = (
            _triangular_parameters(link)
        )
        link_cell_count = round(link["length_m"] / CELL_LENGTH_M)
        lanes = int(link["lanes"])
        cell_capacity = float(link["capacity_pcu_per_hour_per_lane"]) * lanes
        cell_storage = jam_density * CELL_LENGTH_M * lanes
        capacity_per_step = cell_capacity * STEP_SECONDS / 3600
        lam = free_speed * STEP_SECONDS / CELL_LENGTH_M
        omega = backward_wave_speed * STEP_SECONDS / CELL_LENGTH_M
        if max(lam, omega) > 1:
            raise RuntimeError(f"CFL condition failed for {link['id']}.")

        for cell_offset in range(link_cell_count):
            cells.append(
                {
                    "link_index": link_index,
                    "is_link_entry": cell_offset == 0,
                    "count": 0.0,
                    "lanes": lanes,
                    "critical_density": critical_density,
                    "jam_density": jam_density,
                    "capacity_per_step": capacity_per_step,
                    "storage": cell_storage,
                    "lambda": lam,
                    "omega": omega,
                    "capacity_factor": 1.0,
                    "speed_factor": 1.0,
                    "free_speed": free_speed,
                    "backward_wave_speed": backward_wave_speed,
                }
            )

    number_of_steps = scenario["duration_minutes"] * 60 // STEP_SECONDS
    steps_per_minute = 60 // STEP_SECONDS
    cap_schedule: list[list[float]] | None = None
    spd_schedule: list[list[float]] | None = None
    receiving_enabled_schedule: list[list[bool]] | None = None
    if impact_steps or scenario["closed_link_id"] is not None:
        cap_schedule = []
        spd_schedule = []
        receiving_enabled_schedule = []
        for step in range(number_of_steps):
            step_impact = (
                impact_steps[
                    min(len(impact_steps) - 1, step // steps_per_minute)
                ]
                if impact_steps
                else None
            )
            step_caps: list[float] = []
            step_spds: list[float] = []
            step_receiving_enabled: list[bool] = []
            for cell in cells:
                link_id = _LINKS[int(cell["link_index"])]["id"]
                link_imp = step_impact[link_id] if step_impact is not None else None
                is_closed = (
                    link_id == scenario["closed_link_id"]
                    or (
                        link_imp is not None
                        and not link_imp["passable"]
                    )
                )
                step_caps.append(
                    float(link_imp["phi_q"]) if link_imp is not None else 1.0
                )
                step_spds.append(
                    float(link_imp["phi_v"]) if link_imp is not None else 1.0
                )
                step_receiving_enabled.append(
                    not (bool(cell["is_link_entry"]) and is_closed)
                )
            cap_schedule.append(step_caps)
            spd_schedule.append(step_spds)
            receiving_enabled_schedule.append(step_receiving_enabled)

    micro_bridge: dict[str, Any] | None = None
    micro_schedule: list[dict[str, Any]] | None = None
    if micro_link_index is not None:
        micro_link = _LINKS[micro_link_index]
        topology = _network_ctm_topology(
            cells, micro_link_index, scenario.get("node_controls")
        )
        predecessors = [
            index for index, link in enumerate(_LINKS)
            if link["to_node"] == micro_link["from_node"]
        ]
        successors = [
            index for index, link in enumerate(_LINKS)
            if link["from_node"] == micro_link["to_node"]
        ]
        upstream_cells = [
            index for index, cell in enumerate(cells)
            if int(cell["link_index"]) == predecessors[0]
        ]
        downstream_cells = [
            index for index, cell in enumerate(cells)
            if int(cell["link_index"]) == successors[0]
        ]
        macro_capacity = float(micro_link["capacity_pcu_per_hour_per_lane"])
        micro_params = {**DEFAULT_IDM, "v0": float(micro_link["free_speed_mps"])}
        idm_capacity, _ = idm_equilibrium_capacity(micro_params)
        relative_capacity_gap = abs(idm_capacity - macro_capacity) / max(macro_capacity, 1e-12)
        micro_bridge = {
            "link_index": micro_link_index,
            "source_cell": upstream_cells[-1],
            "target_cell": downstream_cells[0],
            "length_m": float(micro_link["length_m"]),
            "lanes": int(micro_link["lanes"]),
            "free_speed_mps": float(micro_link["free_speed_mps"]),
            "macro_capacity_per_hour_per_lane": macro_capacity,
            "macro_jam_density_per_km_per_lane": float(micro_link["jam_density_pcu_per_km_per_lane"]),
            "idm_jam_density_per_km_per_lane": idm_jam_density(micro_params),
            "base_idm_capacity_pcu_per_hour_per_lane": idm_capacity,
            "relative_capacity_gap": relative_capacity_gap,
        }
        micro_schedule = []
        for step in range(number_of_steps):
            step_impact = (
                impact_steps[min(len(impact_steps) - 1, step // steps_per_minute)]
                if impact_steps else None
            )
            link_impact = step_impact[micro_link["id"]] if step_impact is not None else None
            is_closed = micro_link["id"] == scenario["closed_link_id"] or (
                link_impact is not None and not bool(link_impact["passable"])
            )
            micro_schedule.append(
                {
                    "capacity_factor": float(link_impact["phi_q"]) if link_impact else 1.0,
                    "speed_factor": float(link_impact["phi_v"]) if link_impact else 1.0,
                    "closed": is_closed,
                }
            )
    else:
        topology = _network_ctm_topology(
            cells, node_controls=scenario.get("node_controls")
        )

    snapshots: list[dict[str, float]] = []
    link_snapshots: list[dict[str, Any]] = []
    closed_link_id = scenario["closed_link_id"]
    effective_demand = (
        scenario["demand_pcu_per_hour"] * (1 - reduction_percent / 100)
    )
    ctm = _simulate_ctm(
        cells,
        [
            effective_demand
            * _keyed_demand_factor(scenario["seed"], step)
            * STEP_SECONDS
            / 3600
            for step in range(number_of_steps)
        ],
        [math.inf] * number_of_steps,
        STEP_SECONDS,
        CELL_LENGTH_M,
        buffer_origin_demand=True,
        capacity_factor_schedule=cap_schedule,
        speed_factor_schedule=spd_schedule,
        receiving_enabled_schedule=receiving_enabled_schedule,
        topology=topology,
        micro_bridge=micro_bridge,
        micro_schedule=micro_schedule,
    )
    counts = ctm["counts"]
    total_inflow = ctm["total_inflow"]
    total_outflow = ctm["total_outflow"]
    total_system_time_pcu_seconds = ctm["total_system_time_pcu_seconds"]
    total_origin_queue_time_pcu_seconds = ctm[
        "total_origin_queue_time_pcu_seconds"
    ]
    total_distance_pcu_m = ctm["total_distance_pcu_m"]
    mass_balance_error = ctm["mass_balance_error"]

    link_cell_indexes_by_link = {
        link["id"]: [
            index for index, cell in enumerate(cells) if cell["link_index"] == link_index
        ]
        for link_index, link in enumerate(_LINKS)
    }

    for step, state in enumerate(ctm["states"]):
        if (step + 1) % steps_per_minute == 0 or step + 1 == number_of_steps:
            state_counts = state["counts"]
            step_cap_factors = state["effective_capacity_factors"]
            step_spd_factors = spd_schedule[step] if spd_schedule is not None else None
            step_micro = state.get("micro")
            link_speeds: dict[str, float] = {}
            for link in _LINKS:
                idxs = link_cell_indexes_by_link[link["id"]]
                if not idxs and micro_bridge is not None and link["id"] == _LINKS[micro_link_index]["id"]:
                    link_speeds[link["id"]] = round(float(step_micro["average_speed_mps"]) * 3.6, 3)
                    continue
                if sum(state_counts[i] for i in idxs) <= 1e-12:
                    link_speeds[link["id"]] = 0.0
                    continue
                link_cells = [cells[i] for i in idxs]
                link_counts = [state_counts[i] for i in idxs]
                link_speeds[link["id"]] = round(
                    _average_speed_kmh(
                        link_cells,
                        link_counts,
                        capacity_factors=(
                            [step_cap_factors[i] for i in idxs]
                            if step_cap_factors is not None
                            else None
                        ),
                        speed_factors=(
                            [step_spd_factors[i] for i in idxs]
                            if step_spd_factors is not None
                            else [1.0] * len(idxs)
                        ),
                    ),
                    3,
                )
            link_cells_counts = {
                link["id"]: [
                    round(state_counts[i], 3)
                    for i in link_cell_indexes_by_link[link["id"]]
                ]
                for link in _LINKS
            }
            if micro_bridge is not None and step_micro is not None:
                link_cells_counts[_LINKS[micro_link_index]["id"]] = [
                    round(float(step_micro["vehicle_count"]) + float(step_micro["entry_queue_pcu"]), 3)
                ]
            window_states = ctm["states"][
                max(0, step + 1 - steps_per_minute) : step + 1
            ]
            mean_cell_outflows = [
                sum(window["cell_outflows"][cell_index] for window in window_states)
                / len(window_states)
                for cell_index in range(len(cells))
            ]
            flow_rates_pcu_per_hour = [
                flow * 3600 / STEP_SECONDS for flow in mean_cell_outflows
            ]
            if micro_bridge is not None:
                micro_link_id = _LINKS[micro_link_index]["id"]
                micro_exits = [
                    float(window["micro"]["exits"]) if window.get("micro") else 0.0
                    for window in window_states
                ]
                micro_flow_rate = sum(micro_exits) / len(micro_exits) * 3600 / STEP_SECONDS
            else:
                micro_link_id = None
                micro_flow_rate = 0.0
            step_impact = (
                impact_steps[min(len(impact_steps) - 1, step // steps_per_minute)]
                if impact_steps
                else None
            )
            link_snapshots.append(
                {
                    "minute": (step + 1) * STEP_SECONDS / 60,
                    "links": _link_state_snapshot(
                        cells,
                        state_counts,
                        flow_rates_pcu_per_hour,
                        closed_link_id,
                        step_impact,
                        step_cap_factors,
                        step_spd_factors,
                        step_micro,
                        micro_flow_rate,
                        _LINKS[micro_link_index]["id"] if micro_bridge is not None else None,
                    ),
                }
            )
            snapshots.append(
                {
                    "minute": (step + 1) * STEP_SECONDS / 60,
                    "vehicles_in_network": sum(state_counts) + (
                        float(step_micro["vehicle_count"]) + float(step_micro["entry_queue_pcu"])
                        if step_micro is not None else 0.0
                    ),
                    "origin_queue_pcu": state["origin_queue"],
                    "average_speed_kmh": _combined_average_speed_kmh(
                        cells, state_counts, step_micro,
                        capacity_factors=step_cap_factors,
                        speed_factors=step_spd_factors,
                    ),
                    "link_speeds_kmh": link_speeds,
                    "link_cells_counts": link_cells_counts,
                }
            )

    final_cap_factors = ctm["states"][-1]["effective_capacity_factors"]
    final_spd_factors = spd_schedule[-1] if spd_schedule is not None else None
    final_impact = impact_steps[-1] if impact_steps else None

    link_results = []
    congested_length_m = 0.0
    for link_index, link in enumerate(_LINKS):
        link_cell_indexes = [
            index for index, cell in enumerate(cells) if cell["link_index"] == link_index
        ]
        link_micro = (
            ctm["states"][-1]["micro"]
            if micro_bridge is not None and link_index == micro_link_index
            else None
        )
        if not link_cell_indexes and link_micro is not None:
            link_imp = final_impact[link["id"]] if final_impact is not None else None
            link_closed = link["id"] == closed_link_id or (
                link_imp is not None and not link_imp["passable"]
            )
            clearance_capacity_factor = float(link_imp["phi_q"]) if link_imp else 1.0
            clearance_speed_factor = float(link_imp["phi_v"]) if link_imp else 1.0
            density = (
                float(link_micro["vehicle_count"]) + float(link_micro["entry_queue_pcu"])
            ) * 1000 / (int(link["lanes"]) * float(link["length_m"]))
            jam_density = float(link["jam_density_pcu_per_km_per_lane"])
            critical_density = (
                float(link["capacity_pcu_per_hour_per_lane"])
                / 3600.0
                / float(link["free_speed_mps"])
                * 1000.0
            )
            threshold = critical_density * clearance_capacity_factor / max(clearance_speed_factor, 1e-12)
            congested = density > threshold
            congested_length_m += float(link["length_m"]) if congested else 0.0
            link_results.append(
                {
                    "id": link["id"],
                    "name": link["name"],
                    "closed": link_closed,
                    "congestion_ratio": min(1.0, density / max(jam_density, 1e-12)),
                    "congested_length_m": float(link["length_m"]) if congested else 0.0,
                    "average_speed_kmh": float(link_micro["average_speed_mps"]) * 3.6,
                    "capacity_factor": 0.0 if link_closed else clearance_capacity_factor,
                    "speed_factor": 0.0 if link_closed else clearance_speed_factor,
                    "clearance_capacity_factor": clearance_capacity_factor,
                    "clearance_speed_factor": clearance_speed_factor,
                    "model": "IDM-MOBIL",
                }
            )
            continue
        densities = [
            counts[index] / (int(cells[index]["lanes"]) * CELL_LENGTH_M)
            for index in link_cell_indexes
        ]
        link_imp = final_impact[link["id"]] if final_impact is not None else None
        link_closed = link["id"] == closed_link_id or (
            link_imp is not None and not link_imp["passable"]
        )
        clearance_capacity_factor = (
            float(link_imp["phi_q"]) if link_imp is not None else 1.0
        )
        clearance_speed_factor = (
            float(link_imp["phi_v"]) if link_imp is not None else 1.0
        )
        effective_clearance_capacity_factor = final_cap_factors[
            link_cell_indexes[0]
        ]
        effective_fd = _effective_cell_fd(
            cells[link_cell_indexes[0]],
            effective_clearance_capacity_factor,
            clearance_speed_factor,
        )
        threshold = (
            float(effective_fd["critical_density"])
            if effective_fd is not None
            else float(cells[link_cell_indexes[0]]["critical_density"])
            * clearance_capacity_factor / max(clearance_speed_factor, 1e-12)
        )
        congested_cells = sum(density > threshold for density in densities)
        congested_length_m += congested_cells * CELL_LENGTH_M
        link_results.append(
            {
                "id": link["id"],
                "name": link["name"],
                "closed": link_closed,
                "congestion_ratio": min(
                    1.0,
                    sum(densities)
                    / max(1e-12, len(densities) * float(cells[link_cell_indexes[0]]["jam_density"])),
                ),
                "congested_length_m": congested_cells * CELL_LENGTH_M,
                "average_speed_kmh": (
                    _link_average_speed_kmh(
                        cells,
                        counts,
                        link_cell_indexes,
                        capacity_factor=effective_clearance_capacity_factor,
                        speed_factor=clearance_speed_factor,
                    )
                    if sum(counts[index] for index in link_cell_indexes) > 1e-12
                    else 0.0
                ),
                "capacity_factor": (
                    0.0 if link_closed else effective_clearance_capacity_factor
                ),
                "speed_factor": 0.0 if link_closed else clearance_speed_factor,
                "clearance_capacity_factor": clearance_capacity_factor,
                "clearance_speed_factor": clearance_speed_factor,
            }
        )

    manifest = {
        "code_sha256": CODE_SHA256,
        "dataset_id": DATASET_ID,
        "dataset_sha256": DATASET_SHA256,
        "seed": scenario["seed"],
    }
    run_inputs = {
        "scenario": scenario,
        "demand_reduction_percent": reduction_percent,
        "manifest": manifest,
    }
    run_id = _digest(run_inputs)[:24]
    in_network_delay_pcu_hours = max(
        0.0,
        (
            total_system_time_pcu_seconds
            - total_distance_pcu_m / _free_speed_mps()
        )
        / 3600,
    )
    origin_queue_wait_pcu_hours = total_origin_queue_time_pcu_seconds / 3600
    metrics = {
        "total_system_time_pcu_hours": (
            total_system_time_pcu_seconds + total_origin_queue_time_pcu_seconds
        )
        / 3600,
        "in_network_system_time_pcu_hours": total_system_time_pcu_seconds / 3600,
        "delay_pcu_hours": in_network_delay_pcu_hours + origin_queue_wait_pcu_hours,
        "in_network_delay_pcu_hours": in_network_delay_pcu_hours,
        "origin_queue_wait_pcu_hours": origin_queue_wait_pcu_hours,
        "total_distance_pcu_km": total_distance_pcu_m / 1000,
        "average_speed_kmh": _combined_average_speed_kmh(
            cells,
            counts,
            ctm["states"][-1].get("micro"),
            capacity_factors=final_cap_factors,
            speed_factors=final_spd_factors,
        ),
        "congested_length_m": congested_length_m,
        "requested_pcu": ctm["cumulative_demand"],
        "entered_pcu": total_inflow,
        "exited_pcu": total_outflow,
        "remaining_pcu": sum(counts) + (
            int(ctm["states"][-1]["micro"]["vehicle_count"])
            + float(ctm["states"][-1]["micro"]["entry_queue_pcu"])
            if ctm["states"][-1].get("micro") else 0.0
        ),
        "origin_queue_pcu": ctm["origin_queue"],
        "remaining_system_pcu": (
            sum(counts)
            + ctm["origin_queue"]
            + (
                int(ctm["states"][-1]["micro"]["vehicle_count"])
                + float(ctm["states"][-1]["micro"]["entry_queue_pcu"])
                if ctm["states"][-1].get("micro") else 0.0
            )
        ),
        "mass_balance_error_pcu": mass_balance_error,
    }
    validity = (
        UNVERIFIED_VALIDITY_LABEL
        if impact_steps is not None
        else {
            "status": "synthetic_demo",
            "message": (
                "Mạng và tham số tổng hợp, chưa hiệu chuẩn/đối chiếu với dữ liệu Hà Nội; "
                "không dùng cho quyết định vận hành."
            ),
        }
    )
    result = {
        "run_id": run_id,
        "manifest": manifest,
        "demand_reduction_percent": reduction_percent,
        "metrics": metrics,
        "links": link_results,
        "series": snapshots,
        "link_series": link_snapshots,
        "invariants": ctm["invariants"],
        "validity": validity,
    }
    if micro_bridge is not None:
        result["micro_coupling"] = {
            "link_id": _LINKS[micro_link_index]["id"],
            "method": "CTM sending/receiving ↔ IDM-MOBIL with CAR PCE=1",
            "vehicle_class": "CAR",
            "pce": 1.0,
            "matched_flux_rule": "min(macro capacity × impact factor, IDM equilibrium capacity)",
            "macro_capacity_pcu_per_hour_per_lane": micro_bridge["macro_capacity_per_hour_per_lane"],
            "idm_capacity_pcu_per_hour_per_lane": micro_bridge["base_idm_capacity_pcu_per_hour_per_lane"],
            "relative_capacity_gap": micro_bridge["relative_capacity_gap"],
            "macro_jam_density_pcu_per_km_per_lane": micro_bridge["macro_jam_density_per_km_per_lane"],
            "idm_jam_density_veh_per_km_per_lane": micro_bridge["idm_jam_density_per_km_per_lane"],
            "parameter_status": "U: synthetic defaults; requires local calibration",
            "mass_balance_error_pcu": ctm["mass_balance_error"],
        }
    result["output_sha256"] = _digest(result)
    return result


def _free_speed_mps() -> float:
    return min(float(link["free_speed_mps"]) for link in _LINKS)


def _cell_speed_kmh(
    cell: dict[str, Any],
    count: float,
    *,
    capacity_factor: float | None = None,
    speed_factor: float = 1.0,
) -> float:
    cap_factor = (
        float(cell.get("capacity_factor", 1.0))
        if capacity_factor is None
        else float(capacity_factor)
    )
    if cap_factor <= 0.0:
        return 0.0
    density = count / (int(cell["lanes"]) * CELL_LENGTH_M)
    fd = _effective_cell_fd(cell, cap_factor, speed_factor)
    if fd is None:
        eff_free_speed = float(cell["free_speed"]) * speed_factor
        eff_crit = float(cell["critical_density"]) * (
            cap_factor / max(speed_factor, 1e-12)
        )
        jam_d = float(cell["jam_density"])
        eff_wave = (
            float(cell["backward_wave_speed"])
            * cap_factor
            * (jam_d - float(cell["critical_density"]))
            / max(1e-12, jam_d - eff_crit)
        )
    else:
        eff_free_speed = float(fd["free_speed_mps"])
        eff_crit = float(fd["critical_density"])
        jam_d = float(fd["jam_density"])
        eff_wave = float(fd["backward_wave_speed_mps"])
    if density <= eff_crit:
        speed = eff_free_speed
    else:
        speed = max(0.5, eff_wave * (jam_d - density) / max(density, 1e-12))
    return speed * 3.6


def _average_speed_kmh(
    cells: list[dict[str, Any]],
    counts: list[float],
    *,
    capacity_factors: Sequence[float] | None = None,
    speed_factors: Sequence[float] | None = None,
) -> float:
    total_vehicles = sum(counts)
    if total_vehicles <= 1e-12:
        if speed_factors is not None or capacity_factors is not None:
            return min(
                _cell_speed_kmh(
                    cell,
                    0.0,
                    capacity_factor=(
                        float(capacity_factors[index])
                        if capacity_factors is not None else None
                    ),
                    speed_factor=(
                        float(speed_factors[index])
                        if speed_factors is not None else 1.0
                    ),
                )
                for index, cell in enumerate(cells)
            )
        return _free_speed_mps() * 3.6
    weighted_speed = sum(
        count
        * _cell_speed_kmh(
            cell,
            count,
            capacity_factor=(
                capacity_factors[idx] if capacity_factors is not None else None
            ),
            speed_factor=(
                float(speed_factors[idx]) if speed_factors is not None else 1.0
            ),
        )
        for idx, (cell, count) in enumerate(zip(cells, counts))
    )
    return weighted_speed / total_vehicles


def _combined_average_speed_kmh(
    cells: list[dict[str, Any]],
    counts: list[float],
    micro_state: dict[str, Any] | None,
    *,
    capacity_factors: Sequence[float] | None = None,
    speed_factors: Sequence[float] | None = None,
) -> float:
    ctm_count = sum(counts)
    ctm_speed = _average_speed_kmh(
        cells,
        counts,
        capacity_factors=capacity_factors,
        speed_factors=speed_factors,
    )
    if micro_state is None:
        return ctm_speed
    micro_count = int(micro_state["vehicle_count"])
    queue = float(micro_state["entry_queue_pcu"])
    micro_speed = float(micro_state["average_speed_mps"]) * 3.6
    total = ctm_count + micro_count + queue
    if total <= 1e-12:
        return ctm_speed
    return (ctm_count * ctm_speed + micro_count * micro_speed) / total


def _link_average_speed_kmh(
    cells: list[dict[str, Any]],
    counts: list[float],
    indexes: list[int],
    *,
    capacity_factor: float | None = None,
    speed_factor: float = 1.0,
) -> float:
    link_cells = [cells[index] for index in indexes]
    link_counts = [counts[index] for index in indexes]
    cap_list = (
        [capacity_factor] * len(indexes) if capacity_factor is not None else None
    )
    spd_list = [speed_factor] * len(indexes)
    return _average_speed_kmh(
        link_cells,
        link_counts,
        capacity_factors=cap_list,
        speed_factors=spd_list,
    )


def _link_state_snapshot(
    cells: list[dict[str, Any]],
    counts: Sequence[float],
    flow_rates_pcu_per_hour: Sequence[float],
    closed_link_id: str | None,
    impact_step: dict[str, dict[str, Any]] | None,
    capacity_factors: Sequence[float] | None,
    speed_factors: Sequence[float] | None,
    micro_state: dict[str, Any] | None = None,
    micro_flow_rate: float = 0.0,
    micro_link_id: str | None = None,
) -> list[dict[str, Any]]:
    """Build keyed link telemetry from CTM state and its boundary flows."""
    out: list[dict[str, Any]] = []
    for link_index, link in enumerate(_LINKS):
        indexes = [
            index for index, cell in enumerate(cells)
            if int(cell["link_index"]) == link_index
        ]
        impact = impact_step.get(link["id"]) if impact_step is not None else None
        is_closed = link["id"] == closed_link_id or (
            impact is not None and not bool(impact.get("passable", True))
        )
        capacity_factor = (
            float(capacity_factors[indexes[0]])
            if capacity_factors is not None and indexes
            else (float(impact.get("phi_q", 1.0)) if impact is not None else 1.0)
        )
        speed_factor = (
            float(speed_factors[indexes[0]])
            if speed_factors is not None and indexes
            else (float(impact.get("phi_v", 1.0)) if impact is not None else 1.0)
        )
        if not indexes:
            if micro_state is None or link["id"] != micro_link_id:
                continue
            lanes = int(link["lanes"])
            length_m = float(link["length_m"])
            occupancy = float(micro_state["vehicle_count"]) + float(micro_state["entry_queue_pcu"])
            density = occupancy * 1000 / max(lanes * length_m, 1e-12)
            jam_density = float(link["jam_density_pcu_per_km_per_lane"])
            critical_density = (
                float(link["capacity_pcu_per_hour_per_lane"])
                / 3600.0
                / float(link["free_speed_mps"])
                * 1000.0
            )
            threshold = critical_density * capacity_factor / max(speed_factor, 1e-12)
            out.append(
                {
                    "id": link["id"],
                    "closed": is_closed,
                    "density_pcu_per_km_per_lane": density,
                    "congestion_ratio": min(1.0, max(0.0, density / max(jam_density, 1e-12))),
                    "congested_length_m": length_m if density > threshold else 0.0,
                    "average_speed_kmh": float(micro_state["average_speed_mps"]) * 3.6,
                    "flow_pcu_per_hour": max(0.0, float(micro_flow_rate)),
                    "capacity_factor": 0.0 if is_closed else capacity_factor,
                    "speed_factor": 0.0 if is_closed else speed_factor,
                    "model": "IDM-MOBIL",
                }
            )
            continue
        lane_length_m = sum(int(cells[index]["lanes"]) * CELL_LENGTH_M for index in indexes)
        density_pcu_per_km_per_lane = (
            sum(float(counts[index]) for index in indexes) * 1000
            / max(lane_length_m, 1e-12)
        )
        jam_density_pcu_per_km_per_lane = float(cells[indexes[0]]["jam_density"]) * 1000
        effective_fd = _effective_cell_fd(
            cells[indexes[0]], capacity_factor, speed_factor
        )
        threshold = (
            float(effective_fd["critical_density"])
            if effective_fd is not None
            else float(cells[indexes[0]]["critical_density"])
            * capacity_factor / max(speed_factor, 1e-12)
        )
        congested_length_m = sum(
            CELL_LENGTH_M
            for index in indexes
            if float(counts[index])
            / (int(cells[index]["lanes"]) * CELL_LENGTH_M)
            > threshold
        )
        out.append(
            {
                "id": link["id"],
                "closed": is_closed,
                "density_pcu_per_km_per_lane": density_pcu_per_km_per_lane,
                "congestion_ratio": min(
                    1.0,
                    max(
                        0.0,
                        density_pcu_per_km_per_lane
                        / max(jam_density_pcu_per_km_per_lane, 1e-12),
                    ),
                ),
                "congested_length_m": congested_length_m,
                "average_speed_kmh": _link_average_speed_kmh(
                    cells,
                    list(counts),
                    indexes,
                    capacity_factor=capacity_factor,
                    speed_factor=speed_factor,
                ),
                "flow_pcu_per_hour": max(0.0, float(flow_rates_pcu_per_hour[indexes[-1]])),
                "capacity_factor": 0.0 if is_closed else capacity_factor,
                "speed_factor": 0.0 if is_closed else speed_factor,
            }
        )
    return out


def run_scenario(payload: Any) -> dict[str, Any]:
    """Run baseline and intervention with the same deterministic scenario inputs."""
    scenario = validate_request(payload)

    rainfall_depths_mm_per_step: list[float] | None = None
    rainfall_series_source: str | None = None
    if scenario["rainfall_profile"] == "idf_alternating_block":
        idf = scenario["idf_parameters"]
        rainfall_depths_mm_per_step = alternating_block_storm(
            a=float(idf["a"]),
            b=float(idf["b"]),
            c=float(idf["c"]),
            total_minutes=scenario["duration_minutes"],
            block_minutes=int(idf["block_minutes"]),
        )
    elif scenario["rainfall_profile"] == "custom_series":
        if scenario.get("rainfall_series") is not None:
            rainfall_depths_mm_per_step = [
                float(v) for v in scenario["rainfall_series"]
            ]
            rainfall_series_source = "inline"
        else:
            record = ingest_mod.load_ingest(scenario["rainfall_ingest_id"])
            if record is None:
                raise ValueError(
                    f"rainfall_ingest_id {scenario['rainfall_ingest_id']} not found "
                    "in data/inbox (ingest via POST /internal/v1/ingest first)."
                )
            try:
                rainfall_depths_mm_per_step = (
                    ingest_mod.precipitation_to_minute_depths(
                        record, scenario["duration_minutes"]
                    )
                )
            except ValueError as exc:
                raise ValueError(f"rainfall_ingest_id unusable: {exc}") from exc
            rainfall_series_source = f"ingest:{record.get('ingest_id')}"

    flood_lite = run_flood_lite(
        scenario["rainfall_intensity_mm_per_hour"],
        scenario["duration_minutes"],
        curve_number=scenario["curve_number"],
        rainfall_depths_mm_per_step=rainfall_depths_mm_per_step,
        enable_pumps=scenario["enable_pumps"],
    )
    flood_lite["rainfall_profile"] = scenario["rainfall_profile"]
    if scenario["rainfall_profile"] == "idf_alternating_block":
        flood_lite["idf_parameters"] = scenario["idf_parameters"]
    if rainfall_series_source is not None:
        flood_lite["rainfall_series_source"] = rainfall_series_source

    impact_report: dict[str, Any] | None = None
    impact_steps: Sequence[dict[str, dict[str, Any]]] | None = None
    if scenario["couple_flood_to_traffic"]:
        impact_report = compute_link_impact_schedule(
            flood_lite["series"],
            _CELL_IDS,
            _LINK_IDS,
            edge_depth_mode=scenario["edge_depth_mode"],
        )
        impact_steps = impact_report["per_step_links"]

    intervention_percent = scenario["demand_reduction_percent"]
    baseline = _run_once(scenario, 0.0, impact_steps=impact_steps)
    alternative = (
        _run_once(scenario, intervention_percent, impact_steps=impact_steps)
        if intervention_percent > 0
        else None
    )

    response: dict[str, Any] = {
        "scenario": scenario,
        "baseline": baseline,
        "alternative": alternative,
        "flood_lite": flood_lite,
        "intervention": {
            "type": "demand_reduction",
            "value_percent": intervention_percent,
            "description": "Giãn thời điểm khởi hành; chỉ là giả lập chính sách trong demo.",
        },
    }
    if impact_report is not None:
        response["impact"] = {
            key: value
            for key, value in impact_report.items()
            if key != "per_step_links"
        }
    try:
        response["invariant_gate"] = invariants_mod.check_run_extras(response)
    except Exception as exc:  # the gate must never fail a simulation run
        response["invariant_gate"] = {"ok": False, "error": str(exc)}
    return response
