"""Shared request/response contracts and server-side validation for Hanoi City OS."""

from __future__ import annotations

import math
from typing import Any, Collection


CONTRACT_VERSION = "CV-1-prototype"
MINUTES_MIN = 5
MINUTES_MAX = 120
DEMAND_MAX_PCU_PER_HOUR = 5000
INTERVENTION_MAX_PERCENT = 30
RAINFALL_MAX_MM_PER_HOUR = 500
CURVE_NUMBER_MIN = 30
CURVE_NUMBER_MAX = 100
SEED_MAX = 2**31 - 1

VALID_RAINFALL_PROFILES = ("uniform", "idf_alternating_block")
VALID_EDGE_DEPTH_MODES = ("max", "length_weighted")

DEFAULT_IDF_PARAMETERS = {
    "a": 1500.0,
    "b": 15.0,
    "c": 0.75,
    "block_minutes": 10,
}

ALLOWED_REQUEST_FIELDS = frozenset(
    {
        "seed",
        "duration_minutes",
        "demand_pcu_per_hour",
        "closed_link_id",
        "demand_reduction_percent",
        "rainfall_intensity_mm_per_hour",
        "curve_number",
        "rainfall_profile",
        "idf_parameters",
        "couple_flood_to_traffic",
        "edge_depth_mode",
        "enable_pumps",
    }
)


def _require_finite_number(value: Any, field_name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field_name} must be a number.")
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{field_name} must be a finite number.")
    return numeric


def _require_int(value: Any, field_name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{field_name} must be an integer.")
    return value


def _validate_idf_parameters(raw: Any, duration_minutes: int) -> dict[str, float | int]:
    if raw is None:
        a_val = DEFAULT_IDF_PARAMETERS["a"]
        b_val = DEFAULT_IDF_PARAMETERS["b"]
        c_val = DEFAULT_IDF_PARAMETERS["c"]
        block_minutes = int(DEFAULT_IDF_PARAMETERS["block_minutes"])
    else:
        if not isinstance(raw, dict):
            raise ValueError("idf_parameters must be a JSON object or null.")
        allowed_idf = {"a", "b", "c", "block_minutes"}
        unknown = set(raw) - allowed_idf
        if unknown:
            raise ValueError(
                f"Unknown idf_parameters field(s): {', '.join(sorted(unknown))}."
            )
        a_val = _require_finite_number(
            raw.get("a", DEFAULT_IDF_PARAMETERS["a"]), "idf_parameters.a"
        )
        b_val = _require_finite_number(
            raw.get("b", DEFAULT_IDF_PARAMETERS["b"]), "idf_parameters.b"
        )
        c_val = _require_finite_number(
            raw.get("c", DEFAULT_IDF_PARAMETERS["c"]), "idf_parameters.c"
        )
        block_minutes = _require_int(
            raw.get("block_minutes", DEFAULT_IDF_PARAMETERS["block_minutes"]),
            "idf_parameters.block_minutes",
        )

    if a_val <= 0 or b_val < 0 or c_val <= 0:
        raise ValueError(
            "idf_parameters require a > 0, b >= 0, and c > 0."
        )
    if block_minutes <= 0 or duration_minutes % block_minutes != 0:
        raise ValueError(
            "idf_parameters.block_minutes must be a positive divisor of duration_minutes."
        )
    return {
        "a": a_val,
        "b": b_val,
        "c": c_val,
        "block_minutes": block_minutes,
    }


def validate_scenario_request(
    payload: Any, valid_link_ids: Collection[str]
) -> dict[str, Any]:
    """Validate and normalize a simulation request payload against the shared contract."""
    if not isinstance(payload, dict):
        raise ValueError("Request body must be a JSON object.")

    unknown = set(payload) - ALLOWED_REQUEST_FIELDS
    if unknown:
        raise ValueError(f"Unknown field(s): {', '.join(sorted(unknown))}.")

    seed = payload.get("seed")
    duration = payload.get("duration_minutes")
    demand = payload.get("demand_pcu_per_hour")
    reduction = payload.get("demand_reduction_percent", 0)
    closed_link_id = payload.get("closed_link_id")
    rainfall_intensity = payload.get("rainfall_intensity_mm_per_hour", 0)
    curve_number = payload.get("curve_number", 90)
    rainfall_profile = payload.get("rainfall_profile", "uniform")
    raw_idf = payload.get("idf_parameters")
    couple_flood_to_traffic = payload.get("couple_flood_to_traffic", False)
    edge_depth_mode = payload.get("edge_depth_mode", "max")
    enable_pumps = payload.get("enable_pumps", False)

    if isinstance(seed, bool) or not isinstance(seed, int) or not 0 <= seed <= SEED_MAX:
        raise ValueError(f"seed must be an integer from 0 to {SEED_MAX}.")

    duration_int = _require_int(duration, "duration_minutes")
    if not MINUTES_MIN <= duration_int <= MINUTES_MAX:
        raise ValueError(
            f"duration_minutes must be from {MINUTES_MIN} to {MINUTES_MAX}."
        )

    demand_num = _require_finite_number(demand, "demand_pcu_per_hour")
    if not 0 <= demand_num <= DEMAND_MAX_PCU_PER_HOUR:
        raise ValueError(
            f"demand_pcu_per_hour must be from 0 to {DEMAND_MAX_PCU_PER_HOUR}."
        )

    reduction_num = _require_finite_number(reduction, "demand_reduction_percent")
    if not 0 <= reduction_num <= INTERVENTION_MAX_PERCENT:
        raise ValueError(
            f"demand_reduction_percent must be from 0 to {INTERVENTION_MAX_PERCENT}."
        )

    rainfall_num = _require_finite_number(
        rainfall_intensity, "rainfall_intensity_mm_per_hour"
    )
    if not 0 <= rainfall_num <= RAINFALL_MAX_MM_PER_HOUR:
        raise ValueError(
            f"rainfall_intensity_mm_per_hour must be from 0 to {RAINFALL_MAX_MM_PER_HOUR}."
        )

    cn_num = _require_finite_number(curve_number, "curve_number")
    if not CURVE_NUMBER_MIN <= cn_num <= CURVE_NUMBER_MAX:
        raise ValueError(
            f"curve_number must be from {CURVE_NUMBER_MIN} to {CURVE_NUMBER_MAX}."
        )

    if closed_link_id is not None and (
        not isinstance(closed_link_id, str) or closed_link_id not in valid_link_ids
    ):
        raise ValueError(
            "closed_link_id must identify a link in the demo network or be null."
        )

    if not isinstance(rainfall_profile, str) or rainfall_profile not in VALID_RAINFALL_PROFILES:
        raise ValueError(
            f"rainfall_profile must be one of {', '.join(VALID_RAINFALL_PROFILES)}."
        )

    if not isinstance(couple_flood_to_traffic, bool):
        raise ValueError("couple_flood_to_traffic must be a boolean.")

    if not isinstance(edge_depth_mode, str) or edge_depth_mode not in VALID_EDGE_DEPTH_MODES:
        raise ValueError(
            f"edge_depth_mode must be one of {', '.join(VALID_EDGE_DEPTH_MODES)}."
        )

    if not isinstance(enable_pumps, bool):
        raise ValueError("enable_pumps must be a boolean.")

    normalized_idf: dict[str, float | int] | None = None
    if rainfall_profile == "idf_alternating_block":
        normalized_idf = _validate_idf_parameters(raw_idf, duration_int)
    elif raw_idf is not None:
        raise ValueError(
            "idf_parameters can only be provided when rainfall_profile is 'idf_alternating_block'."
        )

    return {
        "seed": seed,
        "duration_minutes": duration_int,
        "demand_pcu_per_hour": demand_num,
        "closed_link_id": closed_link_id,
        "demand_reduction_percent": reduction_num,
        "rainfall_intensity_mm_per_hour": rainfall_num,
        "curve_number": cn_num,
        "rainfall_profile": rainfall_profile,
        "idf_parameters": normalized_idf,
        "couple_flood_to_traffic": couple_flood_to_traffic,
        "edge_depth_mode": edge_depth_mode,
        "enable_pumps": enable_pumps,
    }


def get_contracts_document(valid_link_ids: Collection[str]) -> dict[str, Any]:
    """Return machine-readable JSON Schema contracts for API endpoints."""
    sorted_links = sorted(valid_link_ids)
    return {
        "contract_version": CONTRACT_VERSION,
        "units_convention": {
            "internal": "SI (m, s, m3, m/s, m3/s), PCU, mm for rainfall",
            "time": "UTC ISO-8601 (Z) for metadata; simulation time in minutes/seconds",
            "crs": "not_georeferenced (synthetic prototype)",
        },
        "endpoints": [
            {"method": "GET", "path": "/api/v1/health"},
            {"method": "POST", "path": "/api/v1/auth/register"},
            {"method": "POST", "path": "/api/v1/auth/login"},
            {"method": "POST", "path": "/api/v1/auth/logout"},
            {"method": "GET", "path": "/api/v1/auth/me"},
            {"method": "GET", "path": "/api/v1/network"},
            {"method": "GET", "path": "/api/v1/basin"},
            {"method": "GET", "path": "/api/v1/contracts"},
            {"method": "POST", "path": "/api/v1/simulations/validate"},
            {"method": "POST", "path": "/api/v1/simulations"},
            {"method": "GET", "path": "/api/v1/simulations"},
            {"method": "GET", "path": "/api/v1/simulations/{run_id}"},
            {"method": "POST", "path": "/api/v1/simulations/{run_id}/replay"},
            {"method": "GET", "path": "/api/v1/simulations/compare"},
        ],
        "schemas": {
            "AuthRegisterRequest": {
                "type": "object",
                "additionalProperties": False,
                "required": ["email", "password"],
                "properties": {
                    "email": {"type": "string", "format": "email", "maxLength": 254},
                    "password": {"type": "string", "minLength": 12, "maxLength": 128},
                    "display_name": {"type": "string", "minLength": 1, "maxLength": 80},
                },
            },
            "AuthLoginRequest": {
                "type": "object",
                "additionalProperties": False,
                "required": ["email", "password"],
                "properties": {
                    "email": {"type": "string", "maxLength": 254},
                    "password": {"type": "string", "maxLength": 128},
                },
            },
            "AuthenticatedUser": {
                "type": "object",
                "required": ["id", "email", "display_name", "role"],
                "properties": {
                    "id": {"type": "string"},
                    "email": {"type": "string", "format": "email"},
                    "display_name": {"type": "string"},
                    "role": {"type": "string", "enum": ["viewer", "analyst", "planner", "admin"]},
                },
            },
            "ScenarioRequest": {
                "$schema": "https://json-schema.org/draft/2020-12/schema",
                "type": "object",
                "additionalProperties": False,
                "required": ["seed", "duration_minutes", "demand_pcu_per_hour"],
                "properties": {
                    "seed": {
                        "type": "integer",
                        "minimum": 0,
                        "maximum": SEED_MAX,
                    },
                    "duration_minutes": {
                        "type": "integer",
                        "minimum": MINUTES_MIN,
                        "maximum": MINUTES_MAX,
                    },
                    "demand_pcu_per_hour": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": DEMAND_MAX_PCU_PER_HOUR,
                    },
                    "closed_link_id": {
                        "type": ["string", "null"],
                        "enum": [*sorted_links, None],
                        "default": None,
                    },
                    "demand_reduction_percent": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": INTERVENTION_MAX_PERCENT,
                        "default": 0,
                    },
                    "rainfall_intensity_mm_per_hour": {
                        "type": "number",
                        "minimum": 0,
                        "maximum": RAINFALL_MAX_MM_PER_HOUR,
                        "default": 0,
                    },
                    "curve_number": {
                        "type": "number",
                        "minimum": CURVE_NUMBER_MIN,
                        "maximum": CURVE_NUMBER_MAX,
                        "default": 90,
                    },
                    "rainfall_profile": {
                        "type": "string",
                        "enum": list(VALID_RAINFALL_PROFILES),
                        "default": "uniform",
                    },
                    "idf_parameters": {
                        "type": ["object", "null"],
                        "additionalProperties": False,
                        "properties": {
                            "a": {"type": "number", "exclusiveMinimum": 0},
                            "b": {"type": "number", "minimum": 0},
                            "c": {"type": "number", "exclusiveMinimum": 0},
                            "block_minutes": {"type": "integer", "minimum": 1},
                        },
                        "default": None,
                    },
                    "couple_flood_to_traffic": {
                        "type": "boolean",
                        "default": False,
                    },
                    "edge_depth_mode": {
                        "type": "string",
                        "enum": list(VALID_EDGE_DEPTH_MODES),
                        "default": "max",
                    },
                    "enable_pumps": {
                        "type": "boolean",
                        "default": False,
                    },
                },
            },
            "TrafficMetrics": {
                "type": "object",
                "required": [
                    "total_system_time_pcu_hours",
                    "in_network_system_time_pcu_hours",
                    "delay_pcu_hours",
                    "in_network_delay_pcu_hours",
                    "origin_queue_wait_pcu_hours",
                    "requested_pcu",
                    "entered_pcu",
                    "exited_pcu",
                    "remaining_pcu",
                    "origin_queue_pcu",
                    "remaining_system_pcu",
                    "mass_balance_error_pcu",
                ],
                "properties": {
                    "total_system_time_pcu_hours": {
                        "type": "number",
                        "description": "In-network time plus origin-queue waiting, in PCU·h.",
                    },
                    "in_network_system_time_pcu_hours": {
                        "type": "number",
                        "description": "Time accumulated in road cells, in PCU·h.",
                    },
                    "delay_pcu_hours": {
                        "type": "number",
                        "description": "In-network delay plus origin-queue waiting, in PCU·h.",
                    },
                    "in_network_delay_pcu_hours": {
                        "type": "number",
                        "description": "Delay accumulated after vehicles enter the network, in PCU·h.",
                    },
                    "origin_queue_wait_pcu_hours": {
                        "type": "number",
                        "description": "Time-integrated PCU waiting outside the network, in PCU·h.",
                    },
                    "requested_pcu": {
                        "type": "number",
                        "description": "Total PCU demand generated during the run.",
                    },
                    "entered_pcu": {
                        "type": "number",
                        "description": "PCU admitted from the origin into the road network.",
                    },
                    "exited_pcu": {
                        "type": "number",
                        "description": "PCU that exited the modeled corridor.",
                    },
                    "remaining_pcu": {
                        "type": "number",
                        "description": "PCU remaining in road cells at the end of the run.",
                    },
                    "origin_queue_pcu": {
                        "type": "number",
                        "description": "PCU still waiting outside the network at its origin.",
                    },
                    "remaining_system_pcu": {
                        "type": "number",
                        "description": "PCU in road cells plus the origin queue at run end.",
                    },
                    "mass_balance_error_pcu": {
                        "type": "number",
                        "description": "Demand less exited, in-network, and origin-queued PCU.",
                    },
                },
            },
            "ProblemDetails": {
                "type": "object",
                "required": ["type", "title", "status", "detail"],
                "properties": {
                    "type": {"type": "string"},
                    "title": {"type": "string"},
                    "status": {"type": "integer"},
                    "detail": {"type": "string"},
                    "code": {"type": "string"},
                },
            },
        },
    }
