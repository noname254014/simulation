"""MOD-MET/VAL: resilience metrics (section 15.2, Bruneau et al.).

Two complementary measures, both dimensionless in [0, 1]:

- ``resilience_triangle``: normalized area under the functionality curve
  Q(t) relative to the pre-event level Q0 over the event horizon T.
  R = (1/T) * integral Q(t)/Q0 dt ; R = 1 means no loss at any time.
- ``bruneau_dimensions``: geometric mean of the four Bruneau dimensions
  (robustness, redundancy, resourcefulness, rapidity), each in [0, 1].
  This is a scoring aid, not a substitute for the curve measure.
"""

from __future__ import annotations

import math
from typing import Any, Sequence


def resilience_triangle(
    functionality: Sequence[float],
    *,
    q0: float,
    dt: float,
) -> dict[str, Any]:
    """Resilience as normalized area under the functionality curve.

    ``functionality`` is the post-event service level sampled every ``dt``
    seconds (same units as ``q0``). The result is in [0, 1]; higher is more
    resilient. A perfectly maintained service gives R = 1.
    """
    if dt <= 0 or q0 <= 0:
        raise ValueError("dt and q0 must be positive.")
    q = [float(v) for v in functionality]
    if not q or any(not math.isfinite(v) or v < 0 for v in q):
        raise ValueError("functionality must be a non-empty finite non-negative series.")
    n = len(q)
    area = sum(min(v / q0, 1.0) for v in q) * dt
    horizon = n * dt
    r = area / horizon
    loss_area = horizon - area
    return {
        "resilience_r": r,
        "horizon_s": horizon,
        "functionality_area": area,
        "loss_area": loss_area,
        "min_functionality_ratio": min(v / q0 for v in q),
        "mean_functionality_ratio": sum(v / q0 for v in q) / n,
        "note": "R = mean normalized functionality over the horizon (Bruneau triangle).",
    }


def bruneau_dimensions(
    robustness: float,
    redundancy: float,
    resourcefulness: float,
    rapidity: float,
) -> dict[str, Any]:
    """Geometric mean of the four Bruneau resilience dimensions."""
    dims = {
        "robustness": float(robustness),
        "redundancy": float(redundancy),
        "resourcefulness": float(resourcefulness),
        "rapidity": float(rapidity),
    }
    if any(not math.isfinite(v) or v < 0 or v > 1 for v in dims.values()):
        raise ValueError("Each Bruneau dimension must lie in [0, 1].")
    product = dims["robustness"] * dims["redundancy"] * dims["resourcefulness"] * dims["rapidity"]
    score = product ** 0.25 if product > 0 else 0.0
    return {**dims, "bruneau_score": score}
