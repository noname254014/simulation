"""Checked front door for ``multirate_coupling.run_two_rate_scenario`` (Batch 21).

``multirate_coupling.py`` is one of the eleven files covered by ``CODE_SHA256``
so it must not be edited.  This module wraps it without touching it and closes
the gaps found in the audit (PROGRESS B45-B47):

* B45  the aggregate ``invariants.all_passed`` is the constant ``True``; the CTM
       raises inside a minute, but the cross-minute vehicle balance, CFL and
       minimum count are never compared with a tolerance.  ``recompute_invariants``
       does the comparison and ``run_two_rate_checked`` overwrites the flag with
       the computed value (original kept as ``all_passed_legacy_constant``).
* B46  ``runoff_per_vehicle_mm`` is not validated: a negative value is silently
       clamped (``max(0, depth + extra)``) and erases all rain.  Its unit is also
       mislabelled - the formula ``veh * r / area_m2 * 1000`` is a depth in mm only
       if ``r`` is a *volume in m3 per vehicle*; see ``traffic_runoff_depth_mm``.
* B47  a ``rainfall_profile`` override of ``idf_alternating_block`` is silently
       ignored when the scenario carries no IDF parameters, the reported profile
       label is the scenario's rather than the applied one, and the metrics dict
       lacks ``congested_length_m`` that the one-shot runner provides.

All coefficients stay synthetic / label U.
"""

from __future__ import annotations

import math
from typing import Any

import contracts
import multirate_coupling as _mr

MASS_RTOL = 1e-9          # same tolerance family as invariants.check_metro_conservation
CFL_MAX = 1.0
MIN_COUNT_TOL = 1e-9


def traffic_runoff_depth_mm(vehicles: float, runoff_m3_per_vehicle: float, basin_area_m2: float) -> float:
    """Extra rain depth [mm] from ``vehicles`` each shedding ``runoff_m3_per_vehicle`` [m3].

    depth_mm = 1000 * vehicles * V_veh / A.  This is the quantity the legacy code
    computes under the (misleading) name ``runoff_per_vehicle_mm``.  U coefficient.
    """
    for name, value in (("vehicles", vehicles), ("runoff_m3_per_vehicle", runoff_m3_per_vehicle),
                        ("basin_area_m2", basin_area_m2)):
        if isinstance(value, bool) or not math.isfinite(float(value)):
            raise ValueError(f"{name} must be a finite number.")
    if vehicles < 0 or runoff_m3_per_vehicle < 0:
        raise ValueError("vehicles and runoff_m3_per_vehicle must be non-negative.")
    if basin_area_m2 <= 0:
        raise ValueError("basin_area_m2 must be positive.")
    return 1000.0 * float(vehicles) * float(runoff_m3_per_vehicle) / float(basin_area_m2)


def recompute_invariants(
    result: dict[str, Any],
    *,
    mass_rtol: float = MASS_RTOL,
    cfl_max: float = CFL_MAX,
    min_count_tol: float = MIN_COUNT_TOL,
) -> dict[str, Any]:
    """Compare the reported multirate invariants with tolerances (fail-closed).

    Missing or non-finite entries count as failures.
    """
    metrics = result.get("baseline", {}).get("metrics", {})
    inv = result.get("baseline", {}).get("invariants", {})

    def number(source: dict[str, Any], key: str) -> float | None:
        value = source.get(key)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            return None
        return float(value)

    requested = number(metrics, "requested_pcu")
    balance = number(metrics, "mass_balance_error_pcu")
    rel_mass = None
    if requested is not None and balance is not None:
        rel_mass = abs(balance) / max(1.0, abs(requested))
    cfl = number(inv, "inv_02_max_cfl")
    min_count = number(inv, "inv_09_min_cell_count_pcu")
    remaining = number(metrics, "remaining_pcu")
    queue = number(metrics, "origin_queue_pcu")
    checks = {
        "inv_01_mass_balance": {"value": rel_mass, "limit": mass_rtol, "ok": rel_mass is not None and rel_mass <= mass_rtol},
        "inv_02_cfl": {"value": cfl, "limit": cfl_max, "ok": cfl is not None and cfl <= cfl_max},
        "inv_09_non_negative": {"value": min_count, "limit": -min_count_tol, "ok": min_count is not None and min_count >= -min_count_tol},
        "state_non_negative": {
            "value": None if remaining is None or queue is None else min(remaining, queue),
            "limit": -min_count_tol,
            "ok": remaining is not None and queue is not None and min(remaining, queue) >= -min_count_tol,
        },
    }
    return {"checks": checks, "all_passed": all(c["ok"] for c in checks.values())}


def run_two_rate_checked(
    payload: Any,
    *,
    couple_flood: bool = True,
    rainfall_profile: str | None = None,
    traffic_to_hydrology: bool = False,
    runoff_per_vehicle_mm: float = 0.0,
) -> dict[str, Any]:
    """Validated wrapper around ``run_two_rate_scenario`` (same arguments)."""
    if not isinstance(couple_flood, bool) or not isinstance(traffic_to_hydrology, bool):
        raise ValueError("couple_flood and traffic_to_hydrology must be booleans.")
    if isinstance(runoff_per_vehicle_mm, bool) or not isinstance(runoff_per_vehicle_mm, (int, float)):
        raise ValueError("runoff_per_vehicle_mm must be a number.")
    if not math.isfinite(runoff_per_vehicle_mm) or runoff_per_vehicle_mm < 0:
        raise ValueError("runoff_per_vehicle_mm must be finite and >= 0 (a negative value would erase rain).")
    if rainfall_profile is not None and rainfall_profile not in contracts.VALID_RAINFALL_PROFILES:
        raise ValueError(f"rainfall_profile must be one of {', '.join(contracts.VALID_RAINFALL_PROFILES)}.")
    scenario = _mr.validate_request(payload)
    if rainfall_profile == "idf_alternating_block" and scenario["idf_parameters"] is None:
        raise ValueError("rainfall_profile override 'idf_alternating_block' needs idf_parameters in the payload.")

    result = _mr.run_two_rate_scenario(
        payload,
        couple_flood=couple_flood,
        rainfall_profile=rainfall_profile,
        traffic_to_hydrology=traffic_to_hydrology,
        runoff_per_vehicle_mm=float(runoff_per_vehicle_mm),
    )
    applied = rainfall_profile or scenario["rainfall_profile"]
    result["flood_lite"]["rainfall_profile_applied"] = applied
    metrics = result["baseline"]["metrics"]
    metrics.setdefault("congested_length_m", None)
    metrics.setdefault("congested_length_status", "U_not_computed")
    verdict = recompute_invariants(result)
    invariants = result["baseline"]["invariants"]
    invariants["all_passed_legacy_constant"] = invariants.get("all_passed")
    invariants["all_passed"] = verdict["all_passed"]
    invariants["checks"] = verdict["checks"]
    if traffic_to_hydrology:
        result["coupling"]["runoff_unit_note"] = (
            "runoff_per_vehicle_mm acts as m3 of runoff per vehicle: "
            "depth_mm = 1000 * vehicles * value / basin_area_m2 (U)."
        )
    return result
