"""MOD-HYD rainfall helpers from DOC-02 §7.2-§7.3: IDF depth, IDW station interpolation, SCS-CN AMC classes.

Kept apart from ``hydrology.py`` (whose source is part of ``CODE_SHA256``) because none of these
functions is on the run path yet; they are pure, deterministic, and unit-tested against the worked
examples of the document.
"""

from __future__ import annotations

import math
from typing import Any, Sequence


def idf_depth_mm(a: float, b: float, c: float, duration_min: float) -> float:
    """Design depth D(T) = i(T) T / 60 with i(T) = a / (T + b)^c [mm/h], T in minutes (§7.2).

    Example (C, placeholder parameters): a = 1500, b = 15, c = 0.75, T = 60 min -> 58.86 mm.
    """
    for name, v in (("a", a), ("b", b), ("c", c), ("duration_min", duration_min)):
        if not math.isfinite(v):
            raise ValueError(f"{name} must be finite.")
    if a <= 0 or b < 0 or c <= 0 or duration_min <= 0:
        raise ValueError("Require a > 0, b >= 0, c > 0, duration_min > 0.")
    return a / (duration_min + b) ** c * duration_min / 60.0


def idw_interpolate(
    stations: Sequence[dict[str, Any]],
    point: tuple[float, float],
    *,
    power: float = 2.0,
    r_max_m: float | None = None,
    min_stations: int = 3,
    fallback_mm_per_h: float | None = None,
) -> dict[str, Any]:
    """Inverse-distance-weighted rainfall r(x) = sum w_k r_k / sum w_k, w_k = d_k^-p, p = 2 (§7.2).

    ``stations``: [{"x_m", "y_m", "value_mm_per_h"}].  Needs >= ``min_stations`` stations within
    ``r_max_m`` (all of them when None); otherwise the scenario's uniform rain is returned with
    ``quality_flag = "fallback_uniform"`` and ``interpolated = False`` (never reported as interpolated).
    A point that coincides with a station takes that station's value exactly.
    """
    if power <= 0 or min_stations < 1:
        raise ValueError("Require power > 0 and min_stations >= 1.")
    if r_max_m is not None and r_max_m <= 0:
        raise ValueError("r_max_m must be positive.")
    px, py = point
    near: list[tuple[float, float]] = []
    for st in stations:
        v = float(st["value_mm_per_h"])
        if v < 0 or not math.isfinite(v):
            raise ValueError("station rainfall must be finite and non-negative.")
        d = math.hypot(float(st["x_m"]) - px, float(st["y_m"]) - py)
        if r_max_m is None or d <= r_max_m:
            near.append((d, v))
    if len(near) < min_stations:
        if fallback_mm_per_h is None:
            raise ValueError(f"fewer than {min_stations} stations in range and no fallback rain given.")
        return {"value_mm_per_h": float(fallback_mm_per_h), "interpolated": False,
                "quality_flag": "fallback_uniform", "stations_used": len(near)}
    exact = [v for d, v in near if d == 0.0]
    if exact:
        value = exact[0]
    else:
        weights = [d ** (-power) for d, _ in near]
        value = math.fsum(w * v for w, (_, v) in zip(weights, near)) / math.fsum(weights)
    return {"value_mm_per_h": value, "interpolated": True, "quality_flag": "interpolated",
            "stations_used": len(near)}


def scs_cn_amc(cn_ii: float) -> dict[str, float]:
    """Antecedent-moisture classes: CN_I = 4.2 CN / (10 - 0.058 CN), CN_III = 23 CN / (10 + 0.13 CN) (§7.3).

    Example (C): CN_II = 70 -> (49.5, 84.3); 80 -> (62.7, 90.2); 90 -> (79.1, 95.4).
    The class is chosen explicitly by the scenario (not inferred from 5-day rain in the MVP).
    """
    if not math.isfinite(cn_ii) or not 30.0 <= cn_ii <= 100.0:
        raise ValueError("cn_ii must be between 30 and 100.")
    return {
        "CN_I": 4.2 * cn_ii / (10.0 - 0.058 * cn_ii),
        "CN_II": float(cn_ii),
        "CN_III": 23.0 * cn_ii / (10.0 + 0.13 * cn_ii),
    }
