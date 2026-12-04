"""HAZ sector pack lite — flood fragility & depth-damage assessment.

Reduced seismic/flood-style fragility framework applied to the flood-lite
basin output (doc 20 §HAZ, reduced):

- ``fragility_exceedance``: lognormal probability that water depth exceeds
  a component capacity ``theta`` with log-standard-deviation ``beta``
- ``depth_damage_fraction``: piecewise-linear depth–damage ratio table
- ``event_damage``: per-asset damage ratio from peak depth time series
- ``hazard_assessment``: run flood-lite depths against a synthetic asset
  inventory -> per-asset loss ratio, expected annual-damage-style totals

All parameters are synthetic placeholders (U). No calibration to Hanoi.
"""

from __future__ import annotations

import math
from typing import Any


def _norm_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


def fragility_exceedance(depth_m: float, theta_m: float, beta: float) -> float:
    """Lognormal P(depth > theta) for a component.

    ``theta_m``: median capacity depth (m); ``beta``: log-standard-deviation.
    Returns 0 for depth <= 0, 1 asymptotically for large depth.
    """
    if depth_m <= 0.0:
        return 0.0
    if theta_m <= 0.0 or beta <= 0.0:
        raise ValueError("theta_m and beta must be positive.")
    z = (math.log(depth_m) - math.log(theta_m)) / beta
    return _norm_cdf(z)


def depth_damage_fraction(
    depth_m: float, table: list[tuple[float, float]] | None = None
) -> float:
    """Piecewise-linear depth->damage ratio in [0,1].

    ``table``: sorted [(depth_m, damage_ratio), ...]; default is a generic
    synthetic residential curve (U). Depths beyond the last point clamp to
    the last ratio.
    """
    if table is None:
        table = [(0.0, 0.0), (0.3, 0.05), (0.6, 0.15), (1.0, 0.35), (1.5, 0.6), (2.5, 0.9), (4.0, 1.0)]
    pts = sorted((float(d), float(r)) for d, r in table)
    if len(pts) < 2:
        raise ValueError("depth-damage table needs at least 2 points.")
    if depth_m <= pts[0][0]:
        return max(0.0, min(1.0, pts[0][1]))
    for (d0, r0), (d1, r1) in zip(pts, pts[1:]):
        if depth_m <= d1:
            if d1 == d0:
                return max(0.0, min(1.0, r1))
            frac = (depth_m - d0) / (d1 - d0)
            return max(0.0, min(1.0, r0 + frac * (r1 - r0)))
    return max(0.0, min(1.0, pts[-1][1]))


def peak_depth_series(flood: dict[str, Any]) -> dict[str, list[float]]:
    """Extract per-cell peak depth series from a flood_lite result.

    Returns ``{cell_index_str: [depth_m per minute]}`` from ``series``;
    falls back to ``peak_depths_by_cell_m`` broadcast as a single point.
    """
    series = flood.get("series") or []
    out: dict[str, list[float]] = {}
    for snap in series:
        depths = snap.get("depths_m")
        if not isinstance(depths, list):
            continue
        for i, d in enumerate(depths):
            out.setdefault(str(i), []).append(float(d))
    if out:
        return out
    peaks = flood.get("peak_depths_by_cell_m")
    if isinstance(peaks, list):
        return {str(i): [float(d)] for i, d in enumerate(peaks)}
    return {}


def event_damage(
    flood: dict[str, Any],
    assets: list[dict[str, Any]],
) -> dict[str, Any]:
    """Damage ratio per asset from its cell's peak depth in the event.

    ``assets``: [{id, cell_index, replacement_value, depth_damage_table?,
    fragility?{theta_m,beta}}]. If ``fragility`` given, damage ratio =
    fragility exceedance probability at peak depth; else depth-damage table.
    """
    series = peak_depth_series(flood)
    results = []
    total_value = 0.0
    total_loss = 0.0
    for asset in assets:
        aid = asset.get("id", "?")
        try:
            ci = int(asset["cell_index"])
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"asset {aid!r}: cell_index required") from exc
        depths = series.get(str(ci))
        if not depths:
            raise ValueError(f"asset {aid!r}: no depth series for cell {ci}.")
        peak = max(depths)
        frag = asset.get("fragility")
        if isinstance(frag, dict):
            ratio = fragility_exceedance(
                peak, float(frag["theta_m"]), float(frag["beta"])
            )
            method = "fragility_lognormal"
        else:
            ratio = depth_damage_fraction(
                peak, asset.get("depth_damage_table")
            )
            method = "depth_damage_table"
        value = float(asset.get("replacement_value", 1.0))
        loss = value * ratio
        total_value += value
        total_loss += loss
        results.append(
            {
                "id": aid,
                "cell_index": ci,
                "peak_depth_m": round(peak, 6),
                "damage_ratio": round(ratio, 6),
                "method": method,
                "replacement_value": value,
                "expected_loss": round(loss, 6),
            }
        )
    return {
        "assets": results,
        "n_assets": len(results),
        "total_replacement_value": total_value,
        "total_expected_loss": total_loss,
        "portfolio_loss_ratio": (
            total_loss / total_value if total_value > 0 else 0.0
        ),
    }


def hazard_assessment(
    flood: dict[str, Any],
    assets: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Top-level assessment: peak depths + per-asset damage + basin stats."""
    if assets is None:
        assets = default_asset_inventory()
    damage = event_damage(flood, assets)
    series = peak_depth_series(flood)
    all_depths = [d for depths in series.values() for d in depths]
    peak_overall = max(all_depths) if all_depths else 0.0
    flooded_minutes = sum(1 for d in all_depths if d > 0.05)
    return {
        "max_depth_m": peak_overall,
        "flooded_cell_minutes_gt_5cm": flooded_minutes,
        "damage": damage,
        "note": (
            "HAZ-lite on flood-lite depths; synthetic assets/fragility "
            "(U). Event-based expected loss, not annualized EAL."
        ),
    }


def default_asset_inventory() -> list[dict[str, Any]]:
    """Synthetic asset inventory spread over basin cells (U values)."""
    return [
        {"id": "res-01", "cell_index": 0, "replacement_value": 2_000_000},
        {"id": "com-01", "cell_index": 1, "replacement_value": 5_000_000},
        {"id": "road-01", "cell_index": 1, "replacement_value": 800_000},
        {"id": "ind-01", "cell_index": 2, "replacement_value": 3_500_000,
         "fragility": {"theta_m": 0.8, "beta": 0.4}},
        {"id": "infra-01", "cell_index": 2, "replacement_value": 1_200_000,
         "depth_damage_table": [(0.0, 0.0), (0.5, 0.2), (1.0, 0.5), (2.0, 1.0)]},
    ]
