"""Sector Pack framework lite (doc 20 SPF, sections 1.2/1.5/1.12, reduced).

Implements the reduced-service-level (RSM) soft cascade core:

- service level phi in [0, 1] per node
- typed dependency edges: "requires" (min aggregation) and "supports"
  (weighted mean) — per spec 1.3 combination rules, simplified
- ``cascade_step``: one synchronous propagation round over the dependency
  graph (downstream phi degrades when upstream phi drops)
- ``degrade_ladder``: the spec's degrade ladder (bậc 0-4) as a state machine
  driven by wall-time budget exceedance counters

This is a framework skeleton, NOT the full 71-edge default graph or any
sector module (HAZ/VUL/WTR/TEL/...). U/synthetic.
"""

from __future__ import annotations

from typing import Any


def service_level(phi: float) -> dict[str, Any]:
    """Classify a service level phi into SPF bands (spec 1.2, reduced)."""
    if not 0.0 <= phi <= 1.0:
        raise ValueError("phi must be in [0,1]")
    if phi >= 0.999:
        band = "nominal"
    elif phi >= 0.8:
        band = "degraded_minor"
    elif phi >= 0.5:
        band = "degraded_major"
    elif phi > 0.0:
        band = "critical"
    else:
        band = "failed"
    return {"phi": phi, "band": band}


def cascade_step(
    phi: dict[str, float],
    edges: list[dict[str, Any]],
) -> dict[str, Any]:
    """One synchronous RSM propagation round (spec 1.5, reduced).

    edges: [{"from": upstream_node, "to": downstream_node,
             "type": "requires"|"supports", "weight": float (supports only)}]

    Combination rules (simplified):
      - "requires": downstream availability = min(phi_self, phi_upstream)
      - "supports": downstream phi = phi_self * (1 - w*(1 - phi_upstream))
    Multiple incoming edges combine by taking the minimum resulting phi
    (conservative). One synchronous step; iterate for full cascade.
    """
    incoming: dict[str, list[dict[str, Any]]] = {}
    for e in edges:
        incoming.setdefault(e["to"], []).append(e)

    new_phi = dict(phi)
    deltas = {}
    for node, inc in incoming.items():
        self_phi = phi.get(node, 1.0)
        candidates = [self_phi]
        for e in inc:
            up = phi.get(e["from"], 1.0)
            if e.get("type", "requires") == "requires":
                candidates.append(min(self_phi, up))
            else:  # supports
                w = float(e.get("weight", 0.5))
                candidates.append(self_phi * (1.0 - w * (1.0 - up)))
        new_phi[node] = min(candidates)
        deltas[node] = new_phi[node] - self_phi
    return {
        "phi": new_phi,
        "delta": deltas,
        "changed": any(abs(d) > 1e-12 for d in deltas.values()),
        "note": "One synchronous round; run to fixpoint for cascade equilibrium. U.",
    }


def cascade_to_fixpoint(
    phi0: dict[str, float],
    edges: list[dict[str, Any]],
    max_rounds: int = 50,
    tol: float = 1e-9,
) -> dict[str, Any]:
    """Iterate cascade_step until phi stabilizes."""
    phi = dict(phi0)
    rounds = 0
    for rounds in range(1, max_rounds + 1):
        res = cascade_step(phi, edges)
        phi = res["phi"]
        if not res["changed"]:
            break
        if max(abs(v) for v in res["delta"].values()) < tol and rounds > 1:
            break
    return {
        "phi": phi,
        "rounds": rounds,
        "bands": {k: service_level(v)["band"] for k, v in phi.items()},
        "note": "RSM soft cascade to fixpoint; reduced combination rules. U.",
    }


def degrade_ladder_step(
    level: int,
    median_wall_s: float,
    budget_s: float,
    spike_wall_s: float,
    kappa_spike: float = 3.0,
    steps_over_budget: int = 0,
) -> dict[str, Any]:
    """SPF/degrade ladder transition (spec 1.12 + inv 13.3.5, reduced).

    level: current degrade level 0-4.
    Returns {"level": new_level, "action": str}.
    """
    over = median_wall_s > budget_s or spike_wall_s > kappa_spike * budget_s
    if not over:
        return {"level": max(0, level - 1) if level > 0 else 0,
                "action": "recover" if level > 0 else "nominal"}
    if level == 0:
        return {"level": 1, "action": "reduce_recording_disable_optional"}
    if level == 1 and steps_over_budget >= 10:
        return {"level": 2, "action": "shrink_micro_cap_raise_dirty_threshold"}
    if level == 2 and steps_over_budget >= 10:
        return {"level": 3, "action": "pause_await_user"}
    if level == 3:
        return {"level": 4, "action": "stop_clean_checkpoint"}
    return {"level": level, "action": "hold"}
