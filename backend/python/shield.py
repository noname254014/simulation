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


def shield_with_backup(
    state: dict[str, float],
    proposed_action: dict[str, float],
    backup_action: dict[str, float],
    constraints: list[dict],
    apply_fn: Any = None,
) -> dict[str, Any]:
    """One-step-ahead shield with verified backup (§14, lite synthesis).

    Unlike shield_filter (blind clamp), this CHECKS the post-action state:
    - if proposed action keeps all constraints satisfied -> accept
    - else if backup action keeps them satisfied -> use backup
    - else -> declare unsafe (caller must handle)

    apply_fn(state, action) -> new_state; default adds action deltas to
    same-named state keys.
    """
    def default_apply(s, a):
        out = dict(s)
        for k, v in a.items():
            out[k] = out.get(k, 0.0) + v
        return out

    apply = apply_fn or default_apply

    def satisfies(s: dict[str, float]) -> bool:
        for c in constraints:
            key = c["state_key"]
            val = s.get(key, 0.0)
            if c.get("direction", "max") == "max" and val > float(c["limit"]) + 1e-12:
                return False
            if c.get("direction") == "min" and val < float(c["limit"]) - 1e-12:
                return False
        return True

    post_proposed = apply(state, proposed_action)
    if satisfies(post_proposed):
        return {
            "action": proposed_action,
            "mode": "nominal",
            "post_state": post_proposed,
            "note": "Proposed action verified safe for one step.",
        }
    post_backup = apply(state, backup_action)
    if satisfies(post_backup):
        return {
            "action": backup_action,
            "mode": "backup",
            "post_state": post_backup,
            "note": "Proposed unsafe; verified backup applied instead.",
        }
    return {
        "action": None,
        "mode": "unsafe",
        "post_state": post_proposed,
        "note": "No safe action found within candidates; escalate.",
    }


def cmdp_value_iteration(
    states: list[Any],
    actions: list[Any],
    transitions: dict[tuple[Any, Any], list[tuple[Any, float]]],
    reward: dict[tuple[Any, Any, Any], float],
    cost: dict[tuple[Any, Any, Any], float],
    cost_budget: float,
    gamma: float = 0.95,
    lam_grid: list[float] | None = None,
    tol: float = 1e-8,
    max_iter: int = 500,
) -> dict[str, Any]:
    """Constrained MDP via Lagrangian penalized value iteration (§14-lite).

    Solves max_pi E[sum gamma^t r] s.t. E[sum gamma^t c] <= cost_budget by
    sweeping a Lagrange multiplier lambda and picking the policy whose
    estimated cost is closest under budget.

    transitions[(s,a)] = [(s', prob), ...]
    reward/cost keyed (s, a, s').
    """
    if lam_grid is None:
        lam_grid = [0.0, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0]
    results = []
    for lam in lam_grid:
        V = {s: 0.0 for s in states}
        for _ in range(max_iter):
            delta = 0.0
            newV = {}
            for s in states:
                best = -float("inf")
                for a in actions:
                    q = 0.0
                    for s2, p in transitions.get((s, a), []):
                        q += p * (
                            reward.get((s, a, s2), 0.0)
                            - lam * cost.get((s, a, s2), 0.0)
                            + gamma * V[s2]
                        )
                    best = max(best, q)
                newV[s] = best
                delta = max(delta, abs(best - V[s]))
            V = newV
            if delta < tol:
                break
        # extract greedy policy and evaluate true reward/cost
        policy = {}
        for s in states:
            best_a, best_q = None, -float("inf")
            for a in actions:
                q = 0.0
                for s2, p in transitions.get((s, a), []):
                    q += p * (
                        reward.get((s, a, s2), 0.0)
                        - lam * cost.get((s, a, s2), 0.0)
                        + gamma * V[s2]
                    )
                if q > best_q:
                    best_q, best_a = q, a
            policy[s] = best_a
        # policy evaluation for true R and C
        R = {s: 0.0 for s in states}
        C = {s: 0.0 for s in states}
        for _ in range(max_iter):
            dR = dC = 0.0
            nR, nC = {}, {}
            for s in states:
                a = policy[s]
                rv = cv = 0.0
                for s2, p in transitions.get((s, a), []):
                    rv += p * (reward.get((s, a, s2), 0.0) + gamma * R[s2])
                    cv += p * (cost.get((s, a, s2), 0.0) + gamma * C[s2])
                nR[s], nC[s] = rv, cv
                dR = max(dR, abs(rv - R[s]))
                dC = max(dC, abs(cv - C[s]))
            R, C = nR, nC
            if max(dR, dC) < tol:
                break
        start = states[0]
        results.append(
            {
                "lambda": lam,
                "value_start": V[start],
                "expected_reward": R[start],
                "expected_cost": C[start],
                "feasible": C[start] <= cost_budget + 1e-9,
            }
        )
    feasible = [r for r in results if r["feasible"]]
    best = max(feasible, key=lambda r: r["expected_reward"]) if feasible else None
    return {
        "lambda_sweep": results,
        "selected": best,
        "note": "Lagrangian CMDP on tabular MDP; approximate constraint handling. U.",
    }


def maximal_invariant_set(
    states: list[Any],
    actions: list[Any],
    transitions: dict[tuple[Any, Any], list[Any]],
    safe_states: set[Any],
    max_iter: int | None = None,
) -> dict[str, Any]:
    """Maximal controlled invariant subset of safe_states (spec 14.5, reduced).

    Game-based shield synthesis on a finite transition system:
        S_{k+1} = { s in Safe : exists a in Actions,
                   forall s' in succ(s,a): s' in S_k }
    Iterate to the greatest fixpoint = the largest set of states from which
    the controller can keep the system inside Safe forever against ALL
    possible successor outcomes (adversarial disturbance semantics, since
    transitions[(s,a)] lists every possible next state).

    This is a REAL fixpoint computation (not a heuristic), but on a finite
    abstraction — continuous-state guarantees do not transfer. U.
    """
    S = set(s for s in states if s in safe_states)
    iterations = 0
    converged = False
    limit = max_iter if max_iter is not None else len(states) + 2
    while iterations < limit:
        iterations += 1
        new_S = set()
        for s in S:
            for a in actions:
                succ = transitions.get((s, a), [])
                if succ and all(s2 in S for s2 in succ):
                    new_S.add(s)
                    break
        if new_S == S:
            converged = True
            break
        S = new_S
        if not S:
            converged = True
            break
    # safe action map: for each surviving state, an action keeping successors in S
    safe_actions = {}
    for s in S:
        for a in actions:
            succ = transitions.get((s, a), [])
            if succ and all(s2 in S for s2 in succ):
                safe_actions[s] = a
                break
    return {
        "invariant_states": sorted(S, key=str),
        "n_invariant": len(S),
        "n_safe": len(safe_states),
        "iterations": iterations,
        "converged": converged,
        "safe_actions": {str(k): str(v) for k, v in safe_actions.items()},
        "note": (
            "Greatest fixpoint on finite abstraction = maximal controlled "
            "invariant set vs all successor outcomes; continuous-space "
            "guarantees not implied. U."
        ),
    }
