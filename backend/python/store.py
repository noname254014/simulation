"""Thread-safe, bounded in-memory store for local prototype simulation runs."""

from __future__ import annotations

from collections import OrderedDict
from datetime import datetime, timezone
from threading import Lock
from typing import Any


DEFAULT_MAX_RUNS = 200


class InMemoryRunStore:
    """Bounded FIFO/LRU in-memory store keyed by baseline run_id.

    Intentionally local-only and non-persistent (no PII, no disk writes).
    """

    def __init__(self, max_runs: int = DEFAULT_MAX_RUNS) -> None:
        if max_runs <= 0:
            raise ValueError("max_runs must be positive.")
        self._max_runs = max_runs
        self._lock = Lock()
        self._runs: OrderedDict[tuple[str | None, str], dict[str, Any]] = OrderedDict()

    def save(
        self, simulation_result: dict[str, Any], owner_user_id: str | None = None
    ) -> dict[str, Any]:
        """Store a complete simulation response and return its summary record."""
        run_id = simulation_result["baseline"]["run_id"]
        record_key = (owner_user_id, run_id)
        created_at_utc = (
            datetime.now(timezone.utc)
            .isoformat(timespec="seconds")
            .replace("+00:00", "Z")
        )
        record = {
            "run_id": run_id,
            "owner_user_id": owner_user_id,
            "created_at_utc": created_at_utc,
            "result": simulation_result,
        }
        with self._lock:
            if record_key in self._runs:
                self._runs.move_to_end(record_key)
            self._runs[record_key] = record
            while len(self._runs) > self._max_runs:
                self._runs.popitem(last=False)
        return self._summarize(record)

    def get(
        self, run_id: str, owner_user_id: str | None = None
    ) -> dict[str, Any] | None:
        """Return stored record (including result and created_at_utc) or None."""
        with self._lock:
            record = self._runs.get((owner_user_id, run_id))
            if record is None:
                return None
            return {
                "run_id": record["run_id"],
                "created_at_utc": record["created_at_utc"],
                "result": record["result"],
            }

    def list_summaries(
        self, limit: int = 20, owner_user_id: str | None = None
    ) -> list[dict[str, Any]]:
        """Return most recent run summaries, newest first."""
        bounded_limit = max(1, min(int(limit), self._max_runs))
        with self._lock:
            records = [
                record
                for record in reversed(self._runs.values())
                if record["owner_user_id"] == owner_user_id
            ][:bounded_limit]
            return [self._summarize(record) for record in records]

    def count(self, owner_user_id: str | None = None) -> int:
        with self._lock:
            if owner_user_id is None:
                return len(self._runs)
            return sum(
                record["owner_user_id"] == owner_user_id
                for record in self._runs.values()
            )

    @staticmethod
    def _summarize(record: dict[str, Any]) -> dict[str, Any]:
        result = record["result"]
        scenario = result["scenario"]
        baseline = result["baseline"]
        flood = result["flood_lite"]
        return {
            "run_id": record["run_id"],
            "created_at_utc": record["created_at_utc"],
            "output_sha256": baseline["output_sha256"],
            "seed": scenario["seed"],
            "duration_minutes": scenario["duration_minutes"],
            "demand_pcu_per_hour": scenario["demand_pcu_per_hour"],
            "demand_reduction_percent": scenario["demand_reduction_percent"],
            "rainfall_intensity_mm_per_hour": scenario["rainfall_intensity_mm_per_hour"],
            "rainfall_profile": scenario.get("rainfall_profile", "uniform"),
            "couple_flood_to_traffic": scenario.get("couple_flood_to_traffic", False),
            "enable_pumps": scenario.get("enable_pumps", False),
            "closed_link_id": scenario["closed_link_id"],
            "average_speed_kmh": baseline["metrics"]["average_speed_kmh"],
            "delay_pcu_hours": baseline["metrics"]["delay_pcu_hours"],
            "requested_pcu": baseline["metrics"]["requested_pcu"],
            "origin_queue_pcu": baseline["metrics"]["origin_queue_pcu"],
            "remaining_system_pcu": baseline["metrics"]["remaining_system_pcu"],
            "max_flood_depth_m": flood["max_depth_m"],
            "has_alternative": result["alternative"] is not None,
        }


def compare_stored_runs(
    base_record: dict[str, Any], alt_record: dict[str, Any]
) -> dict[str, Any]:
    """Compare two stored simulation runs on the same provenance/KPI frame."""
    base_res = base_record["result"]
    alt_res = alt_record["result"]
    base_manifest = base_res["baseline"]["manifest"]
    alt_manifest = alt_res["baseline"]["manifest"]

    same_code_and_dataset = (
        base_manifest["code_sha256"] == alt_manifest["code_sha256"]
        and base_manifest["dataset_sha256"] == alt_manifest["dataset_sha256"]
    )
    same_seed = base_manifest["seed"] == alt_manifest["seed"]
    same_duration = (
        base_res["scenario"]["duration_minutes"]
        == alt_res["scenario"]["duration_minutes"]
    )

    base_metrics = base_res["baseline"]["metrics"]
    alt_metrics = alt_res["baseline"]["metrics"]
    kpi_keys = (
        "total_system_time_pcu_hours",
        "delay_pcu_hours",
        "total_distance_pcu_km",
        "average_speed_kmh",
        "congested_length_m",
        "requested_pcu",
        "entered_pcu",
        "exited_pcu",
        "remaining_pcu",
        "origin_queue_pcu",
        "remaining_system_pcu",
        "origin_queue_wait_pcu_hours",
    )
    traffic_deltas = {}
    for key in kpi_keys:
        b_val = float(base_metrics[key])
        a_val = float(alt_metrics[key])
        diff = a_val - b_val
        pct = (diff / b_val * 100.0) if abs(b_val) > 1e-12 else None
        traffic_deltas[key] = {
            "baseline": b_val,
            "comparison": a_val,
            "delta": diff,
            "delta_percent": pct,
        }

    base_flood = base_res["flood_lite"]
    alt_flood = alt_res["flood_lite"]
    flood_deltas = {
        "max_depth_m": {
            "baseline": float(base_flood["max_depth_m"]),
            "comparison": float(alt_flood["max_depth_m"]),
            "delta": float(alt_flood["max_depth_m"]) - float(base_flood["max_depth_m"]),
        },
        "cumulative_runoff_volume_m3": {
            "baseline": float(base_flood["cumulative_runoff_volume_m3"]),
            "comparison": float(alt_flood["cumulative_runoff_volume_m3"]),
            "delta": (
                float(alt_flood["cumulative_runoff_volume_m3"])
                - float(base_flood["cumulative_runoff_volume_m3"])
            ),
        },
        "cumulative_pumped_volume_m3": {
            "baseline": float(base_flood.get("cumulative_pumped_volume_m3", 0.0)),
            "comparison": float(alt_flood.get("cumulative_pumped_volume_m3", 0.0)),
            "delta": (
                float(alt_flood.get("cumulative_pumped_volume_m3", 0.0))
                - float(base_flood.get("cumulative_pumped_volume_m3", 0.0))
            ),
        },
    }

    return {
        "baseline_run_id": base_record["run_id"],
        "comparison_run_id": alt_record["run_id"],
        "provenance_compatible": same_code_and_dataset,
        "same_seed": same_seed,
        "same_duration": same_duration,
        "traffic_deltas": traffic_deltas,
        "flood_deltas": flood_deltas,
        "validity": {
            "status": "synthetic_comparison",
            "message": (
                "So sánh trên dữ liệu tổng hợp; không suy diễn nhân quả thực tế nếu khác seed "
                "hoặc chưa hiệu chuẩn."
            ),
        },
    }
