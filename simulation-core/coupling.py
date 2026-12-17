"""Hybrid dynamics, module coupling and multirate stepping: the mathematical contract of DOC-02 section 2.

Additive companion of ``multirate.py`` (a toy integrator), ``multirate_coupling.py`` (hashed; two-rate CTM/flood run),
``lwr.ctm_substeps`` (sub-step rule) and ``invariant_gate`` (INV-01..20, gate, drift, degrade ladder).  What was missing:

2.1  component-normalised convergence norm ||dS||_W and the *two-line report* (stable? and J against the baseline):
     stability never means "good" (REQ-N-23);
2.3  slow-module cadence (integer multiples of the synchronisation step) and event quantisation to the first boundary
     >= t_e (error < dtau), ordered by (sim_time, priority, seq);
2.4  Lie (order 1) and Strang (order 2) splitting with the leading error (1/2)[B, A] dtau^2, partitioned fixed-point
     coupling x <- (1-w) x + w Phi(x) with the contraction/divergence monitor (divergence triggers R1);
2.5  Richardson discretisation error E = |q_h - q_h/2| / (|q_h/2| (2^p - 1)), linear and root-sum-square budget totals;
2.6  the rollback ladder R1 (<= 3 sub-step doublings) -> R2 (checkpoint, once per window) -> failed (E-SIM-003/004);
2.2  ``SyncEngine``: a small reference executor of SYNC_STEP (events, update order, view = COMMITTED + STAGED(earlier),
     single-writer ownership, gate, commit / refine) used to test the contract; the production loop is [01 section 3.2].

Labels: T (textbook splitting/contraction theory), C (numbers reproduced in tests), U (documented parameter choices).
"""

from __future__ import annotations

import copy
import math
from typing import Any, Callable, Mapping, Sequence

import numpy as np

import invariant_gate as ig


# =============================================================================================================
# 2.1 normalised convergence norm and the honest report
# =============================================================================================================
def weighted_norm(delta: Sequence[float], sigma: Sequence[float], w: Sequence[float] | None = None) -> float:
    """||S_{t+1} - S_t||_W = sqrt(sum_i w_i (dS_i / sigma_i)^2); sigma_i is the typical amplitude of component i."""
    d = np.asarray(delta, dtype=float)
    s = np.asarray(sigma, dtype=float)
    if d.ndim != 1 or d.shape != s.shape or not np.all(np.isfinite(d)):
        raise ValueError("delta and sigma must be aligned finite 1-D vectors")
    if np.any(s <= 0.0) or not np.all(np.isfinite(s)):
        raise ValueError("every sigma_i must be positive and finite")
    wt = np.ones_like(d) if w is None else np.asarray(w, dtype=float)
    if wt.shape != d.shape or np.any(wt < 0.0) or not np.all(np.isfinite(wt)):
        raise ValueError("weights must be finite, non-negative and aligned")
    return float(math.sqrt(float(np.sum(wt * (d / s) ** 2))))


def is_converged(s_prev: Sequence[float], s_next: Sequence[float], sigma: Sequence[float], eps: float, w: Sequence[float] | None = None) -> bool:
    """||dS||_W < eps (strict, as in the specification)."""
    if eps <= 0:
        raise ValueError("eps must be positive")
    return weighted_norm(np.asarray(s_next, dtype=float) - np.asarray(s_prev, dtype=float), sigma, w) < eps


def final_report(stable: bool, J: float, J_baseline: float | None, *, lower_is_better: bool = True, rel_tol: float = 0.0) -> dict[str, Any]:
    """The mandatory pair (a) settled? (b) J(S*) against the baseline.  ``J_baseline`` is required: a bare "stable" would invite
    the reading stable => good, which is false (e.g. one of several stable UE states can be much worse, Braess)."""
    if J_baseline is None or not (math.isfinite(J) and math.isfinite(J_baseline)):
        raise ValueError("J and the baseline J are both required (REQ-N-23)")
    delta = J - J_baseline
    scale = abs(J_baseline) if J_baseline != 0.0 else 1.0
    worse = (delta > rel_tol * scale) if lower_is_better else (delta < -rel_tol * scale)
    return {
        "stable": bool(stable),
        "J": float(J),
        "J_baseline": float(J_baseline),
        "delta_J": float(delta),
        "relative_change": float(delta / scale),
        "worse_than_baseline": bool(worse),
        "stable_but_worse": bool(stable and worse),
        "statement": "stability is reported separately from outcome quality",
    }


# =============================================================================================================
# 2.3 cadence and event quantisation (+ 2.7 ordering)
# =============================================================================================================
def cadence_steps(cadence_s: float, dtau_s: float = 60.0) -> int:
    """A slow module runs every n = cadence/dtau synchronisation steps; the cadence must be an integer multiple (>= 1)."""
    if cadence_s <= 0 or dtau_s <= 0:
        raise ValueError("cadence and dtau must be positive")
    n = round(cadence_s / dtau_s)
    if n < 1 or not math.isclose(n * dtau_s, cadence_s, rel_tol=1e-12, abs_tol=1e-9):
        raise ValueError(f"cadence {cadence_s} s is not an integer multiple of dtau = {dtau_s} s")
    return int(n)


def module_due(step: int, every: int) -> bool:
    """True when a module of cadence ``every`` steps updates at synchronisation step ``step`` (step 0 included)."""
    if every < 1 or step < 0:
        raise ValueError("need every >= 1 and step >= 0")
    return step % every == 0


def quantize_event(t_event: float, t0: float, dtau: float) -> dict[str, float]:
    """Boundary index k = ceil((t_e - t0)/dtau): the event is applied at t_k = t0 + k dtau, the first boundary >= t_e (so it
    belongs to the window (t_k - dtau, t_k]); the timing error t_k - t_e lies in [0, dtau)."""
    if dtau <= 0 or not math.isfinite(t_event):
        raise ValueError("dtau must be positive and t_event finite")
    x = (t_event - t0) / dtau
    k = math.ceil(x - 1e-9)
    if k < 0:
        raise ValueError("event earlier than the first step window")
    t_k = t0 + k * dtau
    return {"k": int(k), "t_k": t_k, "delay": t_k - t_event}


def order_events(events: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """Deterministic processing order: (sim_time, priority, seq) ascending (INV-04 / INV-13); keys must be unique."""
    keyed = sorted(events, key=lambda e: (e["sim_time"], e["priority"], e["seq"]))
    keys = [(e["sim_time"], e["priority"], e["seq"]) for e in keyed]
    if len(set(keys)) != len(keys):
        raise ValueError("duplicate (sim_time, priority, seq): seq must be a monotone producer counter")
    return keyed


def events_for_step(events: Sequence[Mapping[str, Any]], k: int, t0: float, dtau: float) -> list[Mapping[str, Any]]:
    """Events applied at SYNC_STEP(k): those with t_event in (t_k - dtau, t_k], in processing order."""
    chosen = [e for e in events if quantize_event(e["sim_time"], t0, dtau)["k"] == k]
    return order_events(chosen)


# =============================================================================================================
# 2.4 operator splitting and partitioned fixed-point coupling
# =============================================================================================================
def _expm(m: np.ndarray) -> np.ndarray:
    from scipy.linalg import expm

    return expm(m)


def lie_step(A: np.ndarray, B: np.ndarray, x: np.ndarray, dt: float) -> np.ndarray:
    """Lie (sequential) splitting: x <- e^{B dt} e^{A dt} x -- order 1 unless [A, B] = 0."""
    return _expm(np.asarray(B) * dt) @ (_expm(np.asarray(A) * dt) @ x)


def strang_step(A: np.ndarray, B: np.ndarray, x: np.ndarray, dt: float) -> np.ndarray:
    """Strang splitting: x <- e^{A dt/2} e^{B dt} e^{A dt/2} x -- order 2 (about twice the cost of Lie for the wrapping operator)."""
    ea = _expm(np.asarray(A) * (dt / 2.0))
    return ea @ (_expm(np.asarray(B) * dt) @ (ea @ x))


def splitting_error(A: np.ndarray, B: np.ndarray, x0: Sequence[float], T: float, n_steps: int, scheme: str = "lie") -> float:
    """||x_split(T) - e^{(A+B)T} x0||_2 after ``n_steps`` equal steps (dtau = T/n_steps)."""
    if n_steps < 1 or T <= 0 or scheme not in ("lie", "strang"):
        raise ValueError("need n_steps >= 1, T > 0 and scheme in {'lie', 'strang'}")
    a, b, x = np.asarray(A, dtype=float), np.asarray(B, dtype=float), np.asarray(x0, dtype=float)
    step = lie_step if scheme == "lie" else strang_step
    dt = T / n_steps
    y = x.copy()
    for _ in range(n_steps):
        y = step(a, b, y, dt)
    return float(np.linalg.norm(y - _expm((a + b) * T) @ x))


def lie_local_error_leading(A: np.ndarray, B: np.ndarray, x: Sequence[float], dt: float) -> np.ndarray:
    """Leading term of the Lie local error vector: (1/2) [B, A] x dt^2 with [B, A] = BA - AB (zero when A and B commute)."""
    a, b = np.asarray(A, dtype=float), np.asarray(B, dtype=float)
    return 0.5 * dt * dt * ((b @ a - a @ b) @ np.asarray(x, dtype=float))


def observed_order(errors: Sequence[float], ratio: float = 2.0) -> list[float]:
    """p_i = log(e_i / e_{i+1}) / log(ratio) for step sizes shrinking by ``ratio``."""
    e = [float(v) for v in errors]
    if len(e) < 2 or any(v <= 0 for v in e) or ratio <= 1:
        raise ValueError("need >= 2 positive errors and ratio > 1")
    return [math.log(e[i] / e[i + 1]) / math.log(ratio) for i in range(len(e) - 1)]


def relaxation_range(phi_prime: float) -> tuple[float, float]:
    """Scalar fixed point x <- (1-w) x + w Phi(x) contracts iff |1 - w (1 - Phi')| < 1, i.e. w in (0, 2/(1 - Phi')) for Phi' < 1
    (w = 1, the plain iteration, needs |Phi'| < 1).  Returns the open interval (0, 2/(1 - Phi')); Phi' >= 1 has none."""
    if phi_prime >= 1.0:
        raise ValueError("Phi' >= 1: no relaxation parameter makes the iteration contract")
    return 0.0, 2.0 / (1.0 - phi_prime)


def relaxed_fixed_point(
    phi: Callable[[np.ndarray], np.ndarray],
    x0: Sequence[float],
    *,
    omega: float = 1.0,
    msa: bool = False,
    tol: float = 1e-12,
    max_iter: int = 10_000,
    divergence_window: int = 5,
) -> dict[str, Any]:
    """Partitioned coupling x <- (1 - w) x + w Phi(x); ``msa`` uses w_k = 1/k (k = 1, 2, ...).

    The contraction of Phi is *not assumed*: the iterate residuals r_k = ||x_{k+1} - x_k|| are monitored and a residual that
    grew over ``divergence_window`` consecutive iterations raises ``trigger_r1`` (rollback R1, INV-03).  ``rate`` is the
    geometric mean of the last residual ratios (an estimate of ||D Phi_w||).
    """
    if not (0.0 < omega <= 1.0) and not msa:
        raise ValueError("omega must lie in (0, 1]")
    x = np.asarray(x0, dtype=float).copy()
    residuals: list[float] = []
    converged = False
    for k in range(1, max_iter + 1):
        w = 1.0 / k if msa else omega
        xn = (1.0 - w) * x + w * np.asarray(phi(x), dtype=float)
        if not np.all(np.isfinite(xn)):
            residuals.append(math.inf)
            break
        r = float(np.linalg.norm(xn - x))
        residuals.append(r)
        x = xn
        if r < tol:
            converged = True
            break
        if len(residuals) > divergence_window and all(residuals[-i] > residuals[-i - 1] for i in range(1, divergence_window + 1)):
            break
    diverging = (not converged) and len(residuals) > divergence_window and all(
        residuals[-i] > residuals[-i - 1] for i in range(1, divergence_window + 1)
    )
    tail = [(residuals[i + 1] / residuals[i]) for i in range(max(0, len(residuals) - 6), len(residuals) - 1) if 0 < residuals[i] < math.inf]
    rate = math.exp(sum(math.log(t) for t in tail if t > 0) / len(tail)) if tail else float("nan")
    return {"x": x, "converged": converged, "iterations": len(residuals), "residuals": residuals, "rate": rate,
            "diverging": bool(diverging), "trigger_r1": bool(diverging or (not converged and rate >= 1.0))}


# =============================================================================================================
# 2.5 error budget
# =============================================================================================================
def richardson_relative_error(q_h: float, q_half: float, p: float = 1.0) -> float:
    """E = |q_h - q_{h/2}| / (|q_{h/2}| (2^p - 1)); p = 1 for CTM and Lie splitting (T)."""
    if p <= 0 or q_half == 0.0 or not all(map(math.isfinite, (q_h, q_half))):
        raise ValueError("need p > 0 and a finite, non-zero q_{h/2}")
    return abs(q_h - q_half) / (abs(q_half) * (2.0 ** p - 1.0))


def budget_totals(components_pct: Mapping[str, float] | None = None) -> dict[str, float]:
    """Linear (conservative, the gating rule) and root-sum-square (independent errors; informative) totals in percent."""
    comp = dict(ig.EPS_COMPONENTS if components_pct is None else components_pct)
    if any(v < 0 or not math.isfinite(v) for v in comp.values()):
        raise ValueError("budget entries must be finite and non-negative")
    return {"linear": math.fsum(comp.values()), "rss": math.sqrt(math.fsum(v * v for v in comp.values()))}


# =============================================================================================================
# 2.6 rollback ladder
# =============================================================================================================
class RollbackLadder:
    """R1 (<= ``max_r1`` sub-step doublings of the offender, same step) -> R2 (restore the latest checkpoint, refine, rerun; at most
    ``r2_per_window`` per window) -> FAIL (E-SIM-004 if the violation is the CFL invariant, else E-SIM-003).

    A fatal gate result (contract/configuration error) or a violation with no refinement action (INV-04 ...) cannot be cured by
    refining and fails at once (decision U, recorded in PROGRESS).  After R2 the refinement stays doubled for the rerun
    (``base_factor``); R1 doublings multiply on top of it.
    """

    def __init__(self, *, max_r1: int = 3, r2_per_window: int = 1) -> None:
        if max_r1 < 0 or r2_per_window < 0:
            raise ValueError("max_r1 and r2_per_window must be non-negative")
        self.max_r1, self.r2_per_window = max_r1, r2_per_window
        self.r1_used = 0
        self.r2_used = 0
        self.base_factor = 1

    @property
    def m_factor(self) -> int:
        """Multiplier of the sub-step count: base_factor * 2^{R1 used so far on this step}."""
        return self.base_factor * (2 ** self.r1_used)

    def on_accept(self) -> None:
        self.r1_used = 0

    def new_window(self) -> None:
        """Called at each checkpoint: a fresh R2 allowance, base refinement back to 1."""
        self.r2_used = 0
        self.r1_used = 0
        self.base_factor = 1

    def on_reject(self, gate: Mapping[str, Any]) -> dict[str, Any]:
        event = gate.get("event") or {}
        if gate.get("fatal") or not event.get("refinable", False):
            return {"action": "FAIL", "code": "E-SIM-003", "reason": "no refinement can cure this violation", "inv": event.get("inv")}
        if self.r1_used < self.max_r1:
            self.r1_used += 1
            return {"action": "R1", "attempt": self.r1_used, "m_factor": self.m_factor, "inv": event.get("inv"), "code": "EVT-RUN-08"}
        if self.r2_used < self.r2_per_window:
            self.r2_used += 1
            self.r1_used = 0
            self.base_factor *= 2
            return {"action": "R2", "m_factor": self.m_factor, "inv": event.get("inv"), "code": "EVT-RUN-08"}
        code = "E-SIM-004" if event.get("inv") == "INV-02" else "E-SIM-003"
        return {"action": "FAIL", "code": code, "reason": "R1 and R2 exhausted", "inv": event.get("inv")}

    def request_r2(self) -> dict[str, Any]:
        """R2 requested by the drift monitor (error drift over a window) -- no R1 first."""
        if self.r2_used >= self.r2_per_window:
            return {"action": "NONE", "reason": "R2 already used in this window"}
        self.r2_used += 1
        self.r1_used = 0
        self.base_factor *= 2
        return {"action": "R2", "m_factor": self.m_factor, "code": "EVT-RUN-08"}


# =============================================================================================================
# 2.2 reference executor of SYNC_STEP
# =============================================================================================================
class ModuleSpec:
    """A module of the update order: ``update(view, t, dtau, m_factor) -> {field: value}`` writes only the fields it owns;
    ``every`` is its cadence in synchronisation steps (slow modules); it reads COMMITTED + STAGED(earlier modules) only."""

    def __init__(self, name: str, owns: Sequence[str], update: Callable[[Mapping[str, Any], float, float, int], Mapping[str, Any]], every: int = 1) -> None:
        if every < 1 or not owns:
            raise ValueError("a module needs >= 1 owned field and cadence >= 1")
        self.name, self.owns, self.update, self.every = name, frozenset(owns), update, int(every)


class OwnershipError(RuntimeError):
    """A module wrote a field it does not own (INV-14, E-SIM-010)."""


Validator = Callable[[Mapping[str, Any], Mapping[str, Any], Mapping[str, Any]], Sequence[Mapping[str, Any]]]


class SyncEngine:
    """SYNC_STEP of DOC-02 2.2 as an executable contract (Lie splitting, feedback delayed by exactly one step).

    Per step k (t = t0 + k dtau): apply the quantised events in (sim_time, priority, seq) order; run the modules in
    ``UPDATE_ORDER`` (each sees COMMITTED + STAGED of the *earlier* ones, so a later module's value is the step k-1 commit:
    the delay of ADR-041); validate the staged state with ``validator`` (a list of INV records -> ``evaluate_gate``); accept
    -> commit, reject -> ``RollbackLadder`` (R1 retry of the same step, R2 restore + rerun, or failed).  Checkpoints every
    ``checkpoint_every`` steps (default 10 = 600 s).  Deterministic: the committed states are hash-chained (INV-13).
    """

    def __init__(
        self,
        modules: Sequence[ModuleSpec],
        initial_state: Mapping[str, Any],
        *,
        dtau: float = 60.0,
        t0: float = 0.0,
        validator: Validator | None = None,
        events: Sequence[Mapping[str, Any]] = (),
        event_handler: Callable[[dict[str, Any], Mapping[str, Any]], None] | None = None,
        checkpoint_every: int = 10,
        ladder: RollbackLadder | None = None,
        drift: ig.DriftMonitor | None = None,
    ) -> None:
        names = [m.name for m in modules]
        if len(set(names)) != len(names):
            raise ValueError("duplicate module names")
        seen: dict[str, str] = {}
        for m in modules:
            for f in m.owns:
                if f in seen:
                    raise ValueError(f"field {f!r} owned by both {seen[f]} and {m.name} (single writer, INV-14)")
                seen[f] = m.name
        if not set(initial_state) >= set(seen):
            raise ValueError("initial state must define every owned field")
        if dtau <= 0 or checkpoint_every < 1:
            raise ValueError("dtau > 0 and checkpoint_every >= 1 required")
        self.modules = list(modules)
        self.dtau, self.t0, self.checkpoint_every = float(dtau), float(t0), int(checkpoint_every)
        self.validator, self.ladder, self.drift = validator, ladder or RollbackLadder(), drift
        self.event_handler = event_handler or (lambda state, ev: state.__setitem__(ev["field"], ev["value"]))
        self.events = order_events(events) if events else []
        self.state: dict[str, Any] = copy.deepcopy(dict(initial_state))
        self.k = 0
        self.history: list[dict[str, Any]] = [copy.deepcopy(self.state)]
        self.checkpoint = (0, copy.deepcopy(self.state))
        self.log: list[dict[str, Any]] = []
        self.status = "running"

    # ---- one attempt of step k -> (staged_state, writes_log) -------------------------------------------------
    def _attempt(self, k: int, m_factor: int) -> tuple[dict[str, Any], list[tuple[str, str]]]:
        t = self.t0 + k * self.dtau
        committed = copy.deepcopy(self.state)
        for ev in events_for_step(self.events, k, self.t0, self.dtau):  # 1. events (jump map g)
            self.event_handler(committed, ev)
        staged = dict(committed)  # view = COMMITTED (after events) + STAGED(earlier modules)
        writes: list[tuple[str, str]] = []
        for mod in self.modules:  # 2. UPDATE_ORDER
            if not module_due(k, mod.every):
                continue  # a slow module keeps its fields unchanged between its updates
            out = mod.update(MappingProxy(staged), t, self.dtau, m_factor)
            bad = sorted(set(out) - mod.owns)
            if bad:
                raise OwnershipError(f"{mod.name} wrote foreign fields {bad} (E-SIM-010)")
            for f, v in out.items():
                staged[f] = v
                writes.append((mod.name, f))
        return staged, writes

    def step(self) -> dict[str, Any]:
        """Advance one synchronisation step with the ladder; returns the step record (accept / R1 / R2 / FAIL)."""
        if self.status != "running":
            raise RuntimeError(f"engine is {self.status}")
        k = self.k + 1
        while True:
            m_used = self.ladder.m_factor
            staged, writes = self._attempt(k, m_used)
            gate = ig.evaluate_gate(self.validator(self.state, staged, {"k": k, "m_factor": m_used}), step=k) if self.validator else {"accept": True, "max_r": 0.0}
            if gate["accept"]:
                self.state = staged
                self.k = k
                self.history.append(copy.deepcopy(self.state))
                self.ladder.on_accept()
                rec: dict[str, Any] = {"k": k, "action": "ACCEPT", "m_factor": m_used, "writes": writes}
                if self.drift is not None:
                    d = self.drift.update(float(gate.get("max_r", 0.0)))
                    if d["drift"]:
                        req = self.ladder.request_r2()
                        if req["action"] == "R2":
                            self._restore(req)
                            rec["action"] = "R2-DRIFT"
                            return rec
                if self.k % self.checkpoint_every == 0:
                    self.checkpoint = (self.k, copy.deepcopy(self.state))
                    self.ladder.new_window()
                    if self.drift is not None:
                        self.drift.reset()
                return rec
            decision = self.ladder.on_reject(gate)
            self.log.append({"step": k, **decision, "dominant": gate.get("dominant")})
            if decision["action"] == "R1":
                continue  # discard staged (it is a local variable) and retry the same step with doubled sub-steps
            if decision["action"] == "R2":
                self._restore(decision)
                return {"k": self.k, "action": "R2", "m_factor": self.ladder.m_factor}
            self.status = "failed"
            return {"k": self.k, "action": "FAIL", **decision}

    def _restore(self, decision: Mapping[str, Any]) -> None:
        k_cp, state_cp = self.checkpoint
        self.state, self.k = copy.deepcopy(state_cp), k_cp
        del self.history[k_cp + 1:]
        if self.drift is not None:
            self.drift.reset()
        self.log.append({"step": k_cp, "action": "RESTORE", "m_factor": decision.get("m_factor"), "code": "EVT-RUN-08"})

    def run(self, n_steps: int, *, max_attempt_factor: int = 20) -> dict[str, Any]:
        """Run until step ``n_steps`` is committed (or the run fails)."""
        if n_steps < 0:
            raise ValueError("n_steps must be non-negative")
        guard = 0
        while self.status == "running" and self.k < n_steps:
            self.step()
            guard += 1
            if guard > max_attempt_factor * max(n_steps, 1):
                raise RuntimeError("run did not terminate (check the validator/ladder)")
        return {"status": "completed" if self.status == "running" else self.status, "k": self.k, "state": self.state,
                "hash_chain": ig.hash_chain(self.history), "log": self.log}


class MappingProxy(Mapping):
    """Read-only live view of the staged state handed to a module (it must not mutate the engine's state)."""

    def __init__(self, data: Mapping[str, Any]) -> None:
        self._d = data

    def __getitem__(self, key: str) -> Any:
        return copy.deepcopy(self._d[key])

    def __iter__(self):
        return iter(self._d)

    def __len__(self) -> int:
        return len(self._d)

