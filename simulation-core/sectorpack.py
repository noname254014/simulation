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

    NOTE (B40): the "supports" rule multiplies the *current* phi of the node, so iterating this step is not idempotent:
    with a constant upstream phi < 1 the node decays geometrically towards 0 (health 1.0 -> 1.4e-5 after 50 rounds in
    the default sample).  Use ``cascade_fixpoint_anchored`` for a true fixed point.  Kept unchanged because
    ``analysis`` calls it.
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
    """Iterate cascade_step until phi stabilizes (legacy; see the B40 note on ``cascade_step``: for "supports" edges the
    iteration is not a fixed-point iteration and it stops silently after ``max_rounds``)."""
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

    NOTE (B41): stateless approximation that differs from DOC-02 13.3.5: it lets the level fall again when the budget is
    respected (the spec ladder never decreases within a run: ``invariant_gate.DegradeLadder``), moves 3 -> 4 on any
    further exceedance (the spec uses RSS/disk exhaustion for level 4) and ignores RSS.  Kept unchanged because
    ``analysis`` calls it; ``invariant_gate.DegradeLadder`` is the reference implementation.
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


# --------------------------------------------------------------------------- anchored cascade (additive, B40)
_EDGE_TYPES = ("requires", "supports")


def _validate_cascade(phi: dict[str, float], edges: list[dict[str, Any]]) -> None:
    for node, v in phi.items():
        if not (isinstance(v, (int, float)) and 0.0 <= v <= 1.0):
            raise ValueError(f"phi[{node!r}] = {v!r} outside [0, 1] (E-VAL-002; never clipped)")
    for e in edges:
        etype = e.get("type", "requires")
        if etype not in _EDGE_TYPES:
            raise ValueError(f"unknown edge type {etype!r}; expected one of {_EDGE_TYPES}")
        if etype == "supports" and not 0.0 <= float(e.get("weight", 0.5)) <= 1.0:
            raise ValueError("supports weight must lie in [0, 1]")


def cascade_step_anchored(phi: dict[str, float], phi0: dict[str, float], edges: list[dict[str, Any]]) -> dict[str, Any]:
    """One synchronous round of the anchored cascade: every node is recomputed from its *intrinsic* level ``phi0`` and the
    *current* upstream levels,

        requires :  min(phi0_v, phi_u)          supports :  phi0_v (1 - w (1 - phi_u)),

    combined over incoming edges by the minimum (conservative, U).  Nodes without incoming edges keep ``phi0``.  Because
    the intrinsic level is never multiplied again, the map is idempotent for constant upstream levels (no spurious decay)."""
    _validate_cascade(phi, edges)
    _validate_cascade(phi0, [])
    incoming: dict[str, list[dict[str, Any]]] = {}
    for e in edges:
        incoming.setdefault(e["to"], []).append(e)
    new_phi = dict(phi)
    for node, inc in incoming.items():
        base = phi0.get(node, 1.0)
        cands = [base]
        for e in inc:
            up = phi.get(e["from"], phi0.get(e["from"], 1.0))
            if e.get("type", "requires") == "requires":
                cands.append(min(base, up))
            else:
                cands.append(base * (1.0 - float(e.get("weight", 0.5)) * (1.0 - up)))
        new_phi[node] = min(cands)
    delta = {k: new_phi[k] - phi[k] for k in new_phi if k in phi}
    return {"phi": new_phi, "delta": delta, "changed": any(abs(d) > 1e-15 for d in delta.values())}


def cascade_fixpoint_anchored(phi0: dict[str, float], edges: list[dict[str, Any]], max_rounds: int = 200,
                              tol: float = 1e-12) -> dict[str, Any]:
    """Greatest fixed point of the anchored cascade, started from ``phi0``.  The iterates are non-increasing and bounded
    below by 0, so they converge; ``converged`` is reported explicitly (False means ``max_rounds`` was exhausted and the
    result must not be used as an equilibrium).  Acyclic graphs converge exactly in at most (longest path) rounds."""
    _validate_cascade(phi0, edges)
    phi = dict(phi0)
    for node in {e["from"] for e in edges} | {e["to"] for e in edges}:
        phi.setdefault(node, 1.0)
    base = dict(phi)
    rounds, converged = 0, False
    for rounds in range(1, max_rounds + 1):
        res = cascade_step_anchored(phi, base, edges)
        phi = res["phi"]
        if max((abs(d) for d in res["delta"].values()), default=0.0) <= tol:
            converged = True
            break
    return {"phi": phi, "rounds": rounds, "converged": converged,
            "bands": {k: service_level(v)["band"] for k, v in phi.items()},
            "note": "anchored RSM cascade (intrinsic level re-used each round); combination rules U."}
