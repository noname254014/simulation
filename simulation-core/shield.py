"""MOD-SHIELD: runtime safety shielding + OOD detection (§14, reduced) and the section 14.5 shield / fallback ladder.

Section 14.5 additions (bottom of the file): ``mod_int_shield`` (chi_1..chi_7, fail-closed, REJECT with the first failing
reason i), check builders (schema/bounds, topology, intervention budget and conflicts, role/autonomy, service floor, dry-run
invariants, cooldown/concurrency/reversal), ``cortex_decide`` (F1 timeout/empty -> last safe plan or pi0, F2 up to n_try = 3
ranked candidates), ``VetoMonitor`` (F3) and ``AutonomyController`` (F3 + F4 with the T thresholds and W_up hysteresis).
The legacy functions below are kept; ``shield_filter`` now also reports ``safe``/``unresolved`` (it could return a
"safe_action" that still violated a constraint).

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
    # re-check AFTER every clamp: the per-delta magnitude bound (max_correction) can leave a constraint violated, in which
    # case ``safe_action`` is not safe -- report it instead of returning a violating action as "safe" (section 14.5: REJECT)
    unresolved = []
    for c in constraints:
        key = c["state_key"]
        limit = float(c["limit"])
        post = state.get(key, 0.0) + action.get(key, 0.0)
        direction = c.get("direction", "max")
        if (direction == "max" and post > limit + 1e-12) or (direction == "min" and post < limit - 1e-12):
            unresolved.append({"key": key, "post_value": post, "limit": limit, "direction": direction})
    return {
        "safe_action": action,
        "repairs": repairs,
        "was_modified": bool(repairs),
        "safe": not unresolved,
        "unresolved": unresolved,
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


# ----------------------------------------------------------------------------------------------- section 14.5: shield, F1-F4

from collections import deque  # noqa: E402
from typing import Callable, Iterable, Mapping, Sequence  # noqa: E402

CHECK_NAMES = {
    1: "schema_bounds_mask",
    2: "topology_feasibility",
    3: "intervention_budget_conflicts",
    4: "role_autonomy_priority",
    5: "service_floor",
    6: "dry_run_invariants",
    7: "cooldown_concurrency_reversal",
}
EVT_SHIELD_REJECT = "EVT-INT-02"
EVT_SHIELD_CAUSE = "EVT-CRT-02"
EVT_FALLBACK = "EVT-CRT-03"
LEVELS = ("auto-with-shield", "suggest", "off_high_risk")


def mod_int_shield(action: Any, state: Any, checks: Mapping[int, Callable[[Any, Any], bool]]) -> dict[str, Any]:
    """MOD_INT_SHIELD(a, S_k): evaluate chi_1..chi_7 in order; the first failure => REJECT(reason = i) + EVT-INT-02 + EVT-CRT-02.

    Deterministic in (committed state, proposal).  FAIL-CLOSED: a check that raises or returns a non-bool rejects.  A check
    that is not supplied is listed in ``not_evaluated`` (never silently passed): chi_5/chi_6 exist only where the sector module /
    dry-run exist, so the caller sees exactly what was verified.
    """
    unknown = sorted(set(checks) - set(CHECK_NAMES))
    if unknown:
        raise ValueError(f"unknown check indices: {unknown}")
    checked: list[int] = []
    for i in range(1, 8):
        fn = checks.get(i)
        if fn is None:
            continue
        checked.append(i)
        error = None
        try:
            ok = fn(action, state)
        except Exception as exc:  # noqa: BLE001 - fail closed
            ok, error = False, f"{type(exc).__name__}: {exc}"
        if not isinstance(ok, bool):
            ok, error = False, error or f"check {i} returned a non-bool ({type(ok).__name__})"
        if not ok:
            return {
                "verdict": "REJECT",
                "reason": i,
                "reason_name": CHECK_NAMES[i],
                "error": error,
                "events": [{"event": EVT_SHIELD_REJECT, "reason": i}, {"event": EVT_SHIELD_CAUSE, "reason": i}],
                "checked": checked,
                "not_evaluated": [j for j in range(1, 8) if j not in checks],
            }
    return {"verdict": "ACCEPT", "reason": None, "reason_name": None, "error": None, "events": [], "checked": checked,
            "not_evaluated": [j for j in range(1, 8) if j not in checks]}


# -- chi_1 .. chi_7 builders ---------------------------------------------------------------------------------------------


def check_schema_bounds(bounds: Mapping[str, tuple[float, float]], allowed_ids: Iterable[Any] | None = None) -> Callable[[Any, Any], bool]:
    """chi_1: every key of the action dict is known, every value finite and inside [lo, hi]; optional action id mask."""
    allowed = None if allowed_ids is None else set(allowed_ids)

    def check(action: Any, state: Any) -> bool:
        if not isinstance(action, Mapping):
            return False
        for k, v in action.items():
            if k == "id":
                if allowed is not None and v not in allowed:
                    return False
                continue
            if k not in bounds or not isinstance(v, (int, float)) or isinstance(v, bool) or not math.isfinite(v):
                return False
            lo, hi = bounds[k]
            if not lo <= v <= hi:
                return False
        return True

    return check


def reachable(nodes: Iterable[Any], edges: Iterable[tuple[Any, Any]], sources: Iterable[Any], closed: Iterable[tuple[Any, Any]] = ()) -> set[Any]:
    """Nodes reachable from ``sources`` over the undirected open edges (an edge is closed if (u, v) or (v, u) is in ``closed``)."""
    shut = {frozenset(e) for e in closed}
    adj: dict[Any, list[Any]] = {n: [] for n in nodes}
    for u, v in edges:
        if frozenset((u, v)) in shut:
            continue
        adj[u].append(v)
        adj[v].append(u)
    seen = set(n for n in sources if n in adj)
    stack = list(seen)
    while stack:
        u = stack.pop()
        for w in adj[u]:
            if w not in seen:
                seen.add(w)
                stack.append(w)
    return seen


def check_topology(nodes: Sequence[Any], edges: Sequence[tuple[Any, Any]], sources: Sequence[Any], essential: Sequence[Any], closed_edges: Callable[[Any], Iterable[tuple[Any, Any]]]) -> Callable[[Any, Any], bool]:
    """chi_2: the action must not CUT OFF an essential node (hospital, ...) that is reachable from a source before it --
    i.e. never close the only edge to it.  A node that was already unreachable is not blamed on the action."""
    before = reachable(nodes, edges, sources)

    def check(action: Any, state: Any) -> bool:
        after = reachable(nodes, edges, sources, closed_edges(action))
        return all((n in after) or (n not in before) for n in essential)

    return check


class InterventionLog:
    """Log of applied interventions: (time_s, lever, value, duration_s or None = instantaneous)."""

    def __init__(self) -> None:
        self.entries: list[tuple[float, str, float, float | None]] = []

    def record(self, t: float, lever: str, value: float = 1.0, duration_s: float | None = None) -> None:
        if not math.isfinite(t) or (self.entries and t < self.entries[-1][0]):
            raise ValueError("times must be finite and non-decreasing")
        self.entries.append((float(t), lever, float(value), duration_s))

    def count_in_window(self, now: float, window_s: float = 3600.0) -> int:
        return sum(1 for t, *_ in self.entries if now - window_s < t <= now)

    def active(self, now: float) -> list[str]:
        return [lv for t, lv, _v, dur in self.entries if t <= now and dur is not None and now < t + dur]

    def last(self, lever: str) -> tuple[float, float] | None:
        for t, lv, v, _d in reversed(self.entries):
            if lv == lever:
                return t, v
        return None


def check_intervention_budget(log: InterventionLog, max_per_hour: int, conflicts: Mapping[str, Iterable[str]] | None = None) -> Callable[[Any, Any], bool]:
    """chi_3: at most ``max_per_hour`` interventions in the last hour (counting the proposal) and no conflict with an ACTIVE lever.
    The action is a dict with 'lever' and 'time_s'."""
    conf = {k: set(v) for k, v in (conflicts or {}).items()}

    def check(action: Any, state: Any) -> bool:
        now, lever = float(action["time_s"]), action["lever"]
        if log.count_in_window(now) + 1 > max_per_hour:
            return False
        active = set(log.active(now))
        return not (conf.get(lever, set()) & active) and not any(lever in conf.get(a, set()) for a in active)

    return check


def check_role_policy(level_of: Callable[[Any, Any], str], allowed_levels: Iterable[str] = ("auto-with-shield",), approved: Callable[[Any, Any], bool] | None = None) -> Callable[[Any, Any], bool]:
    """chi_4: the autonomy level that applies to the lever must be allowed, unless a human reviewer approved the action."""
    ok_levels = set(allowed_levels)

    def check(action: Any, state: Any) -> bool:
        return level_of(action, state) in ok_levels or bool(approved is not None and approved(action, state))

    return check


def check_service_floor(dry_run: Callable[[Any, Any], Mapping[Any, float]], phi_min: Mapping[Any, float]) -> Callable[[Any, Any], bool]:
    """chi_5: after the (dry-run) action the service level of every essential node stays >= its floor.  A node missing from the
    dry-run output cannot be verified and therefore fails."""

    def check(action: Any, state: Any) -> bool:
        phi = dry_run(action, state)
        return all(n in phi and phi[n] >= floor for n, floor in phi_min.items())

    return check


def check_dry_run_invariants(dry_run_gate: Callable[[Any, Any], Mapping[str, Any]]) -> Callable[[Any, Any], bool]:
    """chi_6: one-step dry run through the invariant gate (``invariant_gate.evaluate_gate`` result with key 'accept')."""

    def check(action: Any, state: Any) -> bool:
        return bool(dry_run_gate(action, state)["accept"])

    return check


def check_cooldown_concurrency_reversal(log: InterventionLog, cooldown_s: float, max_concurrent: int, min_reversal_s: float) -> Callable[[Any, Any], bool]:
    """chi_7: per-lever cooldown, at most ``max_concurrent`` active levers, and no reversal (opposite sign) within ``min_reversal_s``."""

    def check(action: Any, state: Any) -> bool:
        now, lever, value = float(action["time_s"]), action["lever"], float(action.get("value", 1.0))
        last = log.last(lever)
        if last is not None:
            dt = now - last[0]
            if dt < cooldown_s:
                return False
            if dt < min_reversal_s and value * last[1] < 0.0:
                return False
        return len(log.active(now)) + 1 <= max_concurrent

    return check


# -- fallback ladder -------------------------------------------------------------------------------------------------------


def cortex_decide(
    candidates: Sequence[Any],
    shield: Callable[[Any], Mapping[str, Any]],
    pi0: Any,
    n_try: int = 3,
    timed_out: bool = False,
    error: bool = False,
    last_safe_plan: Any = None,
    plan_expired: bool = False,
) -> dict[str, Any]:
    """CORTEX_DECIDE + F1/F2 (section 14.5).

    F1 (timeout / error / no candidate, EVT-CRT-03): keep the last safe plan; an expired or missing plan => the offline-checked
    base policy pi0 of each lever (NOT a blind no-op: 'doing nothing' is not always safe).
    F2 (shield rejects, EVT-INT-02 / EVT-CRT-02): drop the proposal, log reason i, try the next ranked candidate, at most n_try = 3.
    All n_try rejected => pi0 (U: the spec does not say; the same argument as F1 applies).  pi0 is not re-shielded (validated offline).
    """
    if int(n_try) != n_try or n_try < 1:
        raise ValueError("n_try must be a positive integer")
    if timed_out or error or not candidates:
        use_plan = last_safe_plan is not None and not plan_expired
        return {
            "mode": "F1_last_safe_plan" if use_plan else "F1_pi0",
            "action": last_safe_plan if use_plan else pi0,
            "attempts": [],
            "events": [{"event": EVT_FALLBACK, "cause": "timeout" if timed_out else "error" if error else "no_candidate"}],
        }
    attempts: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    for cand in list(candidates)[: int(n_try)]:
        verdict = shield(cand)
        attempts.append({"candidate": cand, "verdict": verdict["verdict"], "reason": verdict.get("reason")})
        if verdict["verdict"] == "ACCEPT":
            return {"mode": "accepted", "action": cand, "attempts": attempts, "events": events}
        events.extend(verdict.get("events", []))
    return {"mode": "F2_exhausted_pi0", "action": pi0, "attempts": attempts, "events": events}


class VetoMonitor:
    """F3: rejection rate over the last ``window`` shield decisions (W_v, U) above ``rho_veto`` (U; DAT-PRM-16 red = 0.10).
    Evaluated only on a FULL window, so a single early rejection cannot trip it."""

    def __init__(self, window: int = 20, rho_veto: float = 0.10) -> None:
        if int(window) != window or window < 1 or not 0.0 <= rho_veto <= 1.0:
            raise ValueError("invalid window / rho_veto")
        self.window, self.rho_veto = int(window), float(rho_veto)
        self._hist: deque[bool] = deque(maxlen=self.window)

    def record(self, rejected: bool) -> dict[str, Any]:
        self._hist.append(bool(rejected))
        full = len(self._hist) == self.window
        rate = sum(self._hist) / len(self._hist)
        return {"rate": rate, "full": full, "tripped": full and rate > self.rho_veto}

    def clear(self) -> None:
        self._hist.clear()


class AutonomyController:
    """F3 + F4: levels 'auto-with-shield' > 'suggest' > 'off_high_risk' (suggest, and OFF for high-risk levers).

    F3  veto rate > rho_veto   -> 'suggest', latched until a human re-raises (``human_raise``).
    F4  T < theta_low          -> 'suggest' (E-VAL-006, advisory);  T < theta_crit -> 'off_high_risk' (EVT-VAL-02).
        Recovery only after T >= theta_up for W_up CONSECUTIVE steps (hysteresis; W_up = 5 is U).
    The reported level is the most restrictive of the two.
    """

    def __init__(self, theta_low: float = 0.5, theta_crit: float = 0.3, theta_up: float = 0.6, w_up: int = 5, veto: VetoMonitor | None = None) -> None:
        if not (0.0 <= theta_crit <= theta_low <= theta_up <= 1.0) or int(w_up) != w_up or w_up < 1:
            raise ValueError("need 0 <= theta_crit <= theta_low <= theta_up <= 1 and w_up >= 1")
        self.theta_low, self.theta_crit, self.theta_up, self.w_up = theta_low, theta_crit, theta_up, int(w_up)
        self.veto = veto or VetoMonitor()
        self.f3_latched = False
        self.f4_level = 0  # 0 ok, 1 suggest, 2 off_high_risk
        self._good_run = 0

    def human_raise(self) -> None:
        """The reviewer raises the autonomy level again (F3 recovery)."""
        self.f3_latched = False
        self.veto.clear()

    def update(self, T: float | None = None, rejected: bool | None = None) -> dict[str, Any]:
        events: list[str] = []
        if rejected is not None:
            if self.veto.record(rejected)["tripped"] and not self.f3_latched:
                self.f3_latched = True
                events.append("ALERT-SHIELD-VETO-RATE")
        if T is not None:
            if not (math.isfinite(T) and 0.0 <= T <= 1.0):
                raise ValueError("T must be in [0, 1]")
            target = 2 if T < self.theta_crit else 1 if T < self.theta_low else 0
            if target > self.f4_level:
                self.f4_level = target
                events.append("E-VAL-006" if target == 1 else "EVT-VAL-02")
            if T >= self.theta_up:
                self._good_run += 1
                if self._good_run >= self.w_up and self.f4_level:
                    self.f4_level = 0
            else:
                self._good_run = 0
        level = max(self.f4_level, 1 if self.f3_latched else 0)
        return {"level": LEVELS[level], "f3_latched": self.f3_latched, "f4_level": LEVELS[self.f4_level], "events": events}


def ood_check(x: Sequence[float], mean: Sequence[float], cov: Sequence[Sequence[float]], level: float = 0.99) -> dict[str, Any]:
    """Full-covariance Mahalanobis OOD flag against the chi-square quantile of d degrees of freedom (section 14.9.2), replacing
    the ad-hoc sqrt(d^2) > 3 rule of ``ood_score`` (which ignores correlations and the dimension)."""
    from conformal import chi2_quantile, mahalanobis_d2

    d2 = mahalanobis_d2(x, mean, cov)
    thr = chi2_quantile(level, len(x))
    return {"d2": d2, "threshold": thr, "level": level, "is_ood": d2 > thr}
