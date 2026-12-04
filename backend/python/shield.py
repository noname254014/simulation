"""MOD-SHIELD: runtime safety shielding + OOD detection (§14, reduced).

- shield_filter: projects a proposed control action into a safe set defined
  by linear state constraints (e.g., keep occupancy <= capacity). Greedy
  per-constraint repair — a simplified version of the spec's shield
  synthesis.
- ood_score: Mahalanobis-distance OOD detector against a reference
  distribution (diagonal covariance approximation).

Synthetic/U — no formal shield synthesis guarantees.
"""

from __future__ import annotations

import math
from typing import Any


def shield_filter(
    state: dict[str, float],
    proposed_action: dict[str, float],
    constraints: list[dict],
    max_correction: float = 1.0,
) -> dict[str, Any]:
    """Repair proposed_action so post-action state satisfies constraints.

    constraints: [{"state_key", "limit", "direction": "max"|"min"}]
    The action keys are deltas added to state keys of the same name.
    Simple strategy: clamp each violating delta to the boundary, then bound
    total correction norm by max_correction (scale down uniformly if over).
    """
    action = dict(proposed_action)
    repairs = []
    for c in constraints:
        key = c["state_key"]
        direction = c.get("direction", "max")
        limit = float(c["limit"])
        cur = state.get(key, 0.0)
        delta = action.get(key, 0.0)
        new_val = cur + delta
        if direction == "max" and new_val > limit:
            allowed = limit - cur
            action[key] = max(allowed, -max_correction)
            repairs.append({"key": key, "from": delta, "to": action[key], "reason": "max"})
        elif direction == "min" and new_val < limit:
            allowed = limit - cur
            action[key] = min(allowed, max_correction)
            repairs.append({"key": key, "from": delta, "to": action[key], "reason": "min"})
    # bound each individual delta magnitude (never re-violates clamps above)
    for k in list(action):
        if abs(action[k]) > max_correction:
            action[k] = math.copysign(max_correction, action[k])
    return {
        "safe_action": action,
        "repairs": repairs,
        "was_modified": bool(repairs),
        "note": "Greedy constraint clamp; NOT a formally verified shield. U.",
    }


def ood_score(
    x: list[float],
    reference_mean: list[float],
    reference_std: list[float],
    threshold: float = 3.0,
) -> dict[str, Any]:
    """Mahalanobis-style OOD score using diagonal covariance.

    score = sqrt(sum(((x_i - mu_i)/sigma_i)^2)). Flag OOD if > threshold.
    """
    if not (len(x) == len(reference_mean) == len(reference_std)):
        raise ValueError("dimension mismatch")
    if any(s <= 0 for s in reference_std):
        raise ValueError("std must be positive")
    d2 = sum(((xi - m) / s) ** 2 for xi, m, s in zip(x, reference_mean, reference_std))
    score = math.sqrt(d2)
    return {
        "score": score,
        "threshold": threshold,
        "is_ood": score > threshold,
        "note": "Diagonal Mahalanobis; no covariance structure. U.",
    }
