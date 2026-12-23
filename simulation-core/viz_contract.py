"""DOC-02 section 18: simulation state -> 3-D visualisation contract (checker and mapping formulas).

The solver (``simulator.py``) owns the state; the API only validates and forwards it; the viewer only maps it
to meshes.  This module is the *executable* form of the contract so that payloads can be checked before
they reach a renderer, and so that the viewer-side formulas have a tested reference:

  18.2  ``cell_fill``, ``check_cell_states``, ``check_series``   per-cell PCU, density, occupancy; sum rule
  18.3  ``corridor_centres``, ``congestion_index``, ``marker_count``
  18.4  ``flood_display_height``, ``water_centre_y``, ``map_basin_depths``
  18.6  ``check_flood2d_payload``                                 row-major-yx grid, snapshots, finite, >= 0

Rules enforced (18.1): nothing is synthesised - a missing ``cell_states`` is reported as missing, a size
mismatch is an error, and no depth/flow/vehicle is interpolated or clipped here.  Problems are returned as
``{"code", "where", "message"}`` dicts so a UI can show them; ``ok`` is True only for an empty list.
Labels: the layout is synthetic (no CRS/DEM); ``s_h`` and the marker count are visual encodings only.
"""

from __future__ import annotations

import math
from typing import Any, Mapping, Sequence

RTOL_SUM = 1e-9                 # 18.2: |sum n_j - N| <= 1e-9 max(1, N)
MAX_MARKERS_PER_CELL = 6        # 18.3
VERTICAL_EXAGGERATION = 40.0    # 18.4 demo value s_h [world units / m]
CELL_SPACING_WORLD = 30.0       # 18.3 demo value l_v [world units] for a 150 m cell

REQUIRED_CELL_FIELDS = (
    "id", "link_id", "cell_index", "position_m", "length_m", "count_pcu", "storage_pcu",
    "density_pcu_per_km_per_lane", "critical_density_pcu_per_km_per_lane", "jam_density_pcu_per_km_per_lane",
    "speed_kmh", "capacity_factor", "speed_factor", "occupancy_ratio",
)
_NUMERIC = tuple(f for f in REQUIRED_CELL_FIELDS if f not in ("id", "link_id", "cell_index"))


def _problem(code: str, where: str, message: str) -> dict[str, str]:
    return {"code": code, "where": where, "message": message}


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


# ------------------------------------------------------------------------------------------------ 18.2
def cell_fill(count_pcu: float, lanes: int, length_m: float, jam_density_pcu_per_km_per_lane: float) -> dict[str, float]:
    """rho = 1000 n/(m L); N = m rho_jam L / 1000; theta = clip(n/N, 0, 1)."""
    if isinstance(lanes, bool) or not isinstance(lanes, int) or lanes < 1:
        raise ValueError("lanes must be an integer >= 1.")
    for name, v in (("count_pcu", count_pcu), ("length_m", length_m), ("jam_density", jam_density_pcu_per_km_per_lane)):
        if not _is_number(v):
            raise ValueError(f"{name} must be a finite number.")
    if count_pcu < 0 or length_m <= 0 or jam_density_pcu_per_km_per_lane <= 0:
        raise ValueError("count >= 0, length > 0 and jam density > 0 are required.")
    storage = lanes * jam_density_pcu_per_km_per_lane / 1000.0 * length_m
    return {
        "density_pcu_per_km_per_lane": 1000.0 * count_pcu / (lanes * length_m),
        "storage_pcu": storage,
        "occupancy_ratio": min(1.0, max(0.0, count_pcu / storage)),
    }


def check_cell_states(
    cell_states: Any,
    vehicles_in_network: float | None = None,
    *,
    free_speed_kmh: Mapping[str, float] | None = None,
    rtol: float = RTOL_SUM,
) -> list[dict[str, str]]:
    """Validate one snapshot's ``cell_states`` against section 18.2.  Returns the list of problems."""
    problems: list[dict[str, str]] = []
    if not isinstance(cell_states, (list, tuple)):
        return [_problem("VIZ-MISSING-CELL-STATES", "cell_states", "cell_states is missing; detailed state is unavailable (not reconstructed).")]
    if not cell_states:
        return [_problem("VIZ-EMPTY", "cell_states", "cell_states is empty.")]
    seen: set[str] = set()
    last_link: str | None = None
    closed_links: set[str] = set()
    expected_index = 0
    total = 0.0
    for pos, cell in enumerate(cell_states):
        where = f"cell_states[{pos}]"
        if not isinstance(cell, Mapping):
            problems.append(_problem("VIZ-TYPE", where, "cell state must be an object."))
            continue
        missing = [f for f in REQUIRED_CELL_FIELDS if f not in cell]
        if missing:
            problems.append(_problem("VIZ-FIELDS", where, "missing field(s): " + ", ".join(missing)))
            continue
        bad = [f for f in _NUMERIC if not _is_number(cell[f])]
        idx = cell["cell_index"]
        if isinstance(idx, bool) or not isinstance(idx, int) or idx < 0:
            bad.append("cell_index")
        if not isinstance(cell["id"], str) or not cell["id"] or not isinstance(cell["link_id"], str) or not cell["link_id"]:
            bad.append("id/link_id")
        if bad:
            problems.append(_problem("VIZ-TYPE", where, "invalid type or non-finite value in: " + ", ".join(bad)))
            continue
        cid, link = cell["id"], cell["link_id"]
        if cid in seen:
            problems.append(_problem("VIZ-DUPLICATE-ID", where, f"duplicate id {cid}."))
        seen.add(cid)
        if link != last_link:                       # cells of one link are contiguous, indices ascending from 0
            if link in closed_links:
                problems.append(_problem("VIZ-ORDER", where, f"link {link} reappears; order must be link, then cell index."))
            if last_link is not None:
                closed_links.add(last_link)
            last_link, expected_index = link, 0
        if idx != expected_index:
            problems.append(_problem("VIZ-ORDER", where, f"cell_index {idx} where {expected_index} was expected."))
        expected_index = idx + 1
        if cid != f"{link}:{idx + 1:02d}":
            problems.append(_problem("VIZ-ID", where, f"id {cid} is not '{link}:{idx + 1:02d}'."))
        n, storage, length = float(cell["count_pcu"]), float(cell["storage_pcu"]), float(cell["length_m"])
        if n < 0 or storage <= 0 or length <= 0 or float(cell["jam_density_pcu_per_km_per_lane"]) <= 0:
            problems.append(_problem("VIZ-DOMAIN", where, "count >= 0, storage > 0, length > 0, jam density > 0 required."))
            continue
        if any(float(cell[f]) < 0 for f in ("speed_kmh", "capacity_factor", "speed_factor", "density_pcu_per_km_per_lane")):
            problems.append(_problem("VIZ-DOMAIN", where, "speed, factors and density must be >= 0."))
        if abs(float(cell["position_m"]) - (idx + 0.5) * length) > 1e-9 * max(1.0, length):
            problems.append(_problem("VIZ-GEOMETRY", where, "position_m is not the cell centre (cell_index + 1/2) * length_m."))
        theta = min(1.0, max(0.0, n / storage))
        if abs(float(cell["occupancy_ratio"]) - theta) > 1e-9:
            problems.append(_problem("VIZ-OCCUPANCY", where, f"occupancy_ratio {cell['occupancy_ratio']} != clip(n/N) = {theta}."))
        if not 0.0 <= float(cell["occupancy_ratio"]) <= 1.0:
            problems.append(_problem("VIZ-DOMAIN", where, "occupancy_ratio must lie in [0, 1]."))
        if float(cell["critical_density_pcu_per_km_per_lane"]) > float(cell["jam_density_pcu_per_km_per_lane"]):
            problems.append(_problem("VIZ-FD", where, "critical density exceeds jam density."))
        rho = float(cell["density_pcu_per_km_per_lane"])
        if n == 0.0:
            if rho != 0.0:
                problems.append(_problem("VIZ-DENSITY", where, "empty cell with non-zero density."))
        elif rho > 0.0:
            lanes = 1000.0 * n / (rho * length)
            if abs(lanes - round(lanes)) > 1e-6 * max(1.0, lanes) or round(lanes) < 1:
                problems.append(_problem("VIZ-DENSITY", where, f"density implies {lanes:.6g} lanes (not a positive integer)."))
            else:
                expected_storage = round(lanes) * float(cell["jam_density_pcu_per_km_per_lane"]) / 1000.0 * length
                if abs(expected_storage - storage) > 1e-9 * max(1.0, storage):
                    problems.append(_problem("VIZ-STORAGE", where, "storage_pcu != lanes * rho_jam * L / 1000."))
        else:
            problems.append(_problem("VIZ-DENSITY", where, "occupied cell with zero density."))
        if free_speed_kmh is not None and link in free_speed_kmh:
            cap = float(free_speed_kmh[link]) * float(cell["speed_factor"]) * (1.0 + 1e-9) + 1e-9
            if float(cell["speed_kmh"]) > cap:
                problems.append(_problem("VIZ-SPEED", where, "speed exceeds free speed times speed_factor."))
        total += n
    if vehicles_in_network is not None:
        if not _is_number(vehicles_in_network):
            problems.append(_problem("VIZ-SUM", "vehicles_in_network", "must be a finite number."))
        elif abs(total - vehicles_in_network) > rtol * max(1.0, abs(vehicles_in_network)):
            problems.append(_problem("VIZ-SUM", "vehicles_in_network", f"sum of cell counts {total} != vehicles_in_network {vehicles_in_network}."))
    return problems


def check_series(series: Any, **kwargs: Any) -> list[dict[str, str]]:
    """Validate every minute snapshot: increasing ``minute``, stable cell ids, origin queue outside the sum."""
    if not isinstance(series, (list, tuple)) or not series:
        return [_problem("VIZ-EMPTY", "series", "series must be a non-empty list of snapshots.")]
    problems: list[dict[str, str]] = []
    ids: list[str] | None = None
    last_minute = -math.inf
    for i, snap in enumerate(series):
        where = f"series[{i}]"
        if not isinstance(snap, Mapping):
            problems.append(_problem("VIZ-TYPE", where, "snapshot must be an object."))
            continue
        minute = snap.get("minute")
        if not _is_number(minute) or minute <= last_minute:
            problems.append(_problem("VIZ-TIME", where, "minute must be finite and strictly increasing."))
        else:
            last_minute = float(minute)
        queue = snap.get("origin_queue_pcu")
        if not _is_number(queue) or queue < 0:
            problems.append(_problem("VIZ-QUEUE", where, "origin_queue_pcu must be finite and >= 0."))
        cells = snap.get("cell_states")
        for p in check_cell_states(cells, snap.get("vehicles_in_network"), **kwargs):
            problems.append(_problem(p["code"], f"{where}.{p['where']}", p["message"]))
        if isinstance(cells, (list, tuple)) and all(isinstance(c, Mapping) and "id" in c for c in cells):
            current = [str(c["id"]) for c in cells]
            if ids is None:
                ids = current
            elif current != ids:
                problems.append(_problem("VIZ-IDS", where, "cell id sequence differs from the first snapshot."))
    return problems


# ------------------------------------------------------------------------------------------------ 18.3
def corridor_centres(n_cells: int, spacing: float = CELL_SPACING_WORLD) -> list[float]:
    """x_r = -K l_v / 2 + (r + 1/2) l_v, r = 0..K-1 (synthetic corridor, not geography)."""
    if isinstance(n_cells, bool) or not isinstance(n_cells, int) or n_cells < 1:
        raise ValueError("n_cells must be an integer >= 1.")
    if not _is_number(spacing) or spacing <= 0:
        raise ValueError("spacing must be positive and finite.")
    return [-n_cells * spacing / 2.0 + (r + 0.5) * spacing for r in range(n_cells)]


def congestion_index(speed_kmh: float, free_speed_kmh: float) -> float:
    """chi = clip(1 - v / v_f, 0, 1): visual congestion colour only, never a KPI."""
    if not _is_number(speed_kmh) or not _is_number(free_speed_kmh) or speed_kmh < 0 or free_speed_kmh <= 0:
        raise ValueError("speed >= 0 and free speed > 0 (finite) are required.")
    return min(1.0, max(0.0, 1.0 - speed_kmh / free_speed_kmh))


def marker_count(occupancy_ratio: float, count_pcu: float, max_markers: int = MAX_MARKERS_PER_CELL, eps: float = 1e-9) -> int:
    """Bounded visual encoding of theta, identical to ``Globe3DPage.tsx``: 0 if count <= eps, else max(1, round(theta * max)).

    ``round`` is JavaScript's ``Math.round`` (half rounds up).  The number of markers is not a vehicle count.
    """
    if not _is_number(occupancy_ratio) or not 0.0 <= occupancy_ratio <= 1.0:
        raise ValueError("occupancy_ratio must lie in [0, 1].")
    if not _is_number(count_pcu) or count_pcu < 0:
        raise ValueError("count_pcu must be finite and >= 0.")
    if isinstance(max_markers, bool) or not isinstance(max_markers, int) or max_markers < 1:
        raise ValueError("max_markers must be an integer >= 1.")
    if count_pcu <= eps:
        return 0
    return min(max_markers, max(1, math.floor(occupancy_ratio * max_markers + 0.5)))


# ------------------------------------------------------------------------------------------------ 18.4
def flood_display_height(depth_m: float, vertical_exaggeration: float = VERTICAL_EXAGGERATION) -> float:
    """h_display = s_h * h.  s_h is a visual factor only; the physical depth is never altered."""
    if not _is_number(depth_m) or depth_m < 0 or not _is_number(vertical_exaggeration) or vertical_exaggeration <= 0:
        raise ValueError("depth >= 0 and vertical exaggeration > 0 (finite) are required.")
    return vertical_exaggeration * depth_m


def water_centre_y(ground_y: float, depth_m: float, vertical_exaggeration: float = VERTICAL_EXAGGERATION) -> float:
    """y_water = y_ground + h_display / 2."""
    if not _is_number(ground_y):
        raise ValueError("ground_y must be finite.")
    return ground_y + 0.5 * flood_display_height(depth_m, vertical_exaggeration)


def map_basin_depths(depths_m: Any, cells: Sequence[Mapping[str, Any]], vertical_exaggeration: float = VERTICAL_EXAGGERATION) -> list[dict[str, Any]]:
    """Map ``depths_m[i]`` to ``cells[i]`` in the same order.  Zero depth => no water layer (visible False)."""
    if not isinstance(depths_m, (list, tuple)) or not isinstance(cells, (list, tuple)):
        raise ValueError("depths_m and cells must be sequences.")
    if len(depths_m) != len(cells):
        raise ValueError(f"depths_m has {len(depths_m)} entries but the basin has {len(cells)} cells.")
    out = []
    for i, (h, cell) in enumerate(zip(depths_m, cells)):
        if not _is_number(h) or h < 0:
            raise ValueError(f"depths_m[{i}] must be finite and >= 0.")
        ground = cell.get("ground_elevation_m")
        if not _is_number(ground) or "id" not in cell:
            raise ValueError(f"cells[{i}] needs an id and a finite ground_elevation_m.")
        out.append({
            "id": cell["id"], "depth_m": float(h), "visible": h > 0.0,
            "display_height": flood_display_height(h, vertical_exaggeration),
            "ground_elevation_m": float(ground),
            "water_centre_offset": 0.5 * flood_display_height(h, vertical_exaggeration),
        })
    return out


# ------------------------------------------------------------------------------------------------ 18.6
def check_flood2d_payload(payload: Any) -> list[dict[str, str]]:
    """Validate a ``urban_flood2d`` result for the viewer: grid contract, snapshots, finite non-negative depths."""
    if not isinstance(payload, Mapping):
        return [_problem("VIZ-TYPE", "payload", "payload must be an object.")]
    problems: list[dict[str, str]] = []
    grid = payload.get("grid")
    if not isinstance(grid, Mapping):
        return [_problem("VIZ-GRID", "grid", "grid object is missing.")]
    nx, ny = grid.get("nx"), grid.get("ny")
    for name in ("nx", "ny"):
        v = grid.get(name)
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            problems.append(_problem("VIZ-GRID", f"grid.{name}", "must be an integer >= 1."))
    for name in ("dx_m", "dy_m"):
        if not _is_number(grid.get(name)) or grid.get(name) <= 0:
            problems.append(_problem("VIZ-GRID", f"grid.{name}", "must be positive and finite."))
    if grid.get("cell_order") != "row-major-yx":
        problems.append(_problem("VIZ-GRID", "grid.cell_order", "must be 'row-major-yx' (k = j nx + i)."))
    if problems:
        return problems
    n = nx * ny  # type: ignore[operator]

    def vector(name: str, value: Any, *, non_negative: bool) -> None:
        if not isinstance(value, (list, tuple)) or len(value) != n:
            problems.append(_problem("VIZ-SIZE", name, f"must be a list of nx*ny = {n} values."))
        elif any(not _is_number(v) or (non_negative and v < 0) for v in value):
            problems.append(_problem("VIZ-DOMAIN", name, "values must be finite" + (" and >= 0." if non_negative else ".")))

    vector("bed_elevation_m", payload.get("bed_elevation_m"), non_negative=False)
    snaps = payload.get("snapshots")
    if not isinstance(snaps, (list, tuple)) or not snaps:
        problems.append(_problem("VIZ-EMPTY", "snapshots", "snapshots must be a non-empty list."))
        return problems
    last_t = -math.inf
    for i, snap in enumerate(snaps):
        where = f"snapshots[{i}]"
        if not isinstance(snap, Mapping):
            problems.append(_problem("VIZ-TYPE", where, "snapshot must be an object."))
            continue
        t_s = snap.get("t_s")
        if not _is_number(t_s) or t_s < 0 or t_s <= last_t:
            problems.append(_problem("VIZ-TIME", f"{where}.t_s", "must be finite, >= 0 and strictly increasing (solver time)."))
        else:
            last_t = float(t_s)
        vector(f"{where}.depths_m", snap.get("depths_m"), non_negative=True)
        for name in ("velocity_x_mps", "velocity_y_mps"):
            if name in snap:
                vector(f"{where}.{name}", snap[name], non_negative=False)
    final = payload.get("final_depths_m")
    if final is not None:
        vector("final_depths_m", final, non_negative=True)
    validity = payload.get("validity")
    if not isinstance(validity, Mapping) or "synthetic" not in str(validity.get("status", "")):
        problems.append(_problem("VIZ-LABEL", "validity", "validity.status must keep the synthetic/unverified label until DEM, boundaries and gauges exist."))
    if grid.get("georeferenced") is True and grid.get("crs") is None:
        problems.append(_problem("VIZ-CRS", "grid", "georeferenced without a CRS."))
    return problems
