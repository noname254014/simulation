"""MOD-VAL step gate: INV-01 ... INV-20 with normalised residuals (DOC-02 §13).

``invariants.py`` keeps the lightweight checks that ``analysis.py`` already calls (and whose output must not change);
this module implements the specification itself:

* every invariant returns a record with a **normalised residual**  r = |residual| / (tol * max(1, scale));
  an invariant is red iff r > 1 (§13.1);  logic invariants (INV-04, 10, 13, 14, 20 ...) use r = 0 or r = inf;
* ``evaluate_gate``: ACCEPT <=> every r <= 1 and nothing fatal; offender attribution and R1 action (§13.3.4, §13.8.4);
* ``DriftMonitor``: EWMA of the largest residual -> R2 request (§13.3.3);
* ``DegradeLadder`` / ``degrade_level``: INV-05 compute budget ladder (§13.3.5);
* static checks INV-19 (spectral radius of A*) and INV-20 (same-step dependency graph, Kahn);
* ``hash_chain`` for INV-13 and the independent head-loss helpers needed by INV-15(b).

All tolerances are the placeholder defaults of DAT-PRM-13 (label U) and can be overridden per call.
Pure python (numpy only for the eigenvalue in INV-19); deterministic.
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Iterable, Mapping, Sequence

TOL_CONS = 1e-9
EPS_RHO = 1e-9
EPS_Y = 1e-9
TOL_NEG = 1e-12
TOL_HYD = 1e-6
TOL_H_M = 1e-4
TOL_STOCK = 1e-9
EPS_PHI = 1e-12
RHO_MAX_IO = 0.95
EPS_COMPONENTS = {"HYD": 1.0, "TRF": 1.5, "PWR": 0.5, "POP": 1.0, "COUPLING": 1.0}  # percent
EPS_TOTAL = 5.0  # percent
MAX_REPORTED = 20  # K elements in EVT-VAL-01
_RHO_ROUNDOFF = 1e-12  # relative slack on rho <= rho_max (eigenvalue round-off, not a physical tolerance)


# --------------------------------------------------------------------------- common helpers
def normalized_residual(residual: float, tol: float, scale: float = 1.0) -> float:
    """r = |residual| / (tol * max(1, scale)); non-finite residual -> inf (always red)."""
    if tol <= 0:
        raise ValueError("tol must be positive.")
    if not math.isfinite(residual) or not math.isfinite(scale):
        return math.inf
    return abs(residual) / (tol * max(1.0, abs(scale)))


def _record(inv: str, r: float, code: str | None, **details: Any) -> dict[str, Any]:
    return {"inv": inv, "r": r, "red": bool(r > 1.0), "code": code, **details}


def _logic(inv: str, violations: Sequence[Any], code: str, **details: Any) -> dict[str, Any]:
    return _record(inv, 0.0 if not violations else math.inf, code if violations else None,
                   violations=list(violations)[:MAX_REPORTED], n_violations=len(violations), **details)


def _worst(items: Sequence[tuple[Any, float]]) -> tuple[float, list[tuple[Any, float]]]:
    """Largest r and the (up to K) largest offenders, deterministic order (r desc, key asc)."""
    ordered = sorted(items, key=lambda kv: (-kv[1] if math.isfinite(kv[1]) else -math.inf, str(kv[0])))
    top = [(k, v) for k, v in ordered if v > 1.0][:MAX_REPORTED]
    return (max((v for _, v in items), default=0.0)), top


# --------------------------------------------------------------------------- class G: INV-01 ... INV-05
def inv01_conservation(total_before: float, total_after: float, flow_in: float, flow_out: float,
                       *, tol: float = TOL_CONS) -> dict[str, Any]:
    """INV-01 vehicles/PCU (cells + virtual origin queues + micro PCE): |dTotal - (F_in - F_out)| <= tol max(1, sum n)."""
    residual = (total_after - total_before) - (flow_in - flow_out)
    scale = max(abs(total_before), abs(total_after))
    return _record("INV-01", normalized_residual(residual, tol, scale), "E-VAL-001", residual=residual,
                   relative_residual=residual / max(1.0, scale) if math.isfinite(residual) else math.nan, tol=tol)


def inv01_island_power(island_sums_pu: Mapping[str, float], *, tol: float = TOL_CONS) -> dict[str, Any]:
    """INV-01 (T2): |sum_{k in island} P_k| <= tol p.u. after island balancing."""
    items = [(k, normalized_residual(v, tol, 1.0)) for k, v in sorted(island_sums_pu.items())]
    r, top = _worst(items)
    return _record("INV-01", r, "E-VAL-001", offenders=top, tol=tol)


def inv02_cfl(lambdas: Sequence[float], omegas: Sequence[float], *, cfl_max: float = 1.0,
              cfl_design: float = 0.9) -> dict[str, Any]:
    """INV-02: max_i {lambda_i, omega_i} <= CFL_max (hard 1; design 0.9).  r = max/CFL_max."""
    if not lambdas or len(lambdas) != len(omegas):
        raise ValueError("need aligned non-empty lambda/omega arrays.")
    if not (0.0 < cfl_max <= 1.0):
        raise ValueError("cfl_max must lie in (0, 1].")
    values = [*lambdas, *omegas]
    worst = math.nan if any(not math.isfinite(v) for v in values) else max(values)  # max() is order-blind to NaN
    r = worst / cfl_max if math.isfinite(worst) else math.inf
    return _record("INV-02", r, "E-VAL-002", max_cfl=worst, margin=1.0 - worst, within_design=worst <= cfl_design,
                   note="at the smallest sub-step the error code is E-SIM-004")


def inv03_error_bounds(errors_pct: Mapping[str, float], *, modes: Mapping[str, str] | None = None,
                       eps_pct: Mapping[str, float] | None = None, eps_total_pct: float = EPS_TOTAL) -> dict[str, Any]:
    """INV-03: E_c <= eps_c for each component and sum E_c <= eps_tot (5 %, linear sum).

    ``modes[c]`` is "offline" (Richardson/GCI estimate) or "proxy".  The statement "E < 5 %" may only be claimed
    when every component has an offline estimate (``claim_allowed``); proxies only warn.
    """
    eps = dict(EPS_COMPONENTS if eps_pct is None else eps_pct)
    modes = dict(modes or {})
    items: list[tuple[str, float]] = []
    for comp, e in sorted(errors_pct.items()):
        if comp not in eps:
            raise ValueError(f"no error budget for component {comp!r}.")
        if e < 0 or not math.isfinite(e):
            raise ValueError("errors must be finite and non-negative.")
        items.append((comp, e / eps[comp]))
    total = math.fsum(errors_pct.values())
    items.append(("TOTAL", total / eps_total_pct))
    r, top = _worst(items)
    claim = all(modes.get(c) == "offline" for c in errors_pct) and bool(errors_pct)
    return _record("INV-03", r, "E-VAL-003", offenders=top, total_pct=total, claim_allowed=claim and r <= 1.0,
                   proxy_only=sorted(c for c in errors_pct if modes.get(c) != "offline"))


def inv04_causality(
    events: Sequence[Sequence[float]],
    *,
    clock_at_emission: Sequence[float] | None = None,
    staged_reads: Iterable[tuple[float, float]] = (),
    feedback_lags: Iterable[int] = (),
    t_prev: float | None = None,
    t_next: float | None = None,
    dt: float | None = None,
) -> dict[str, Any]:
    """INV-04 (logic, no tolerance): (i) (sim_time, priority, seq) strictly increasing in processing order,
    (ii) no event earlier than the clock at emission, (iii) staged reads only from smaller module positions
    ``(reader_pos, writer_pos)``, (iv) feedback uses the committed state with lag exactly 1, (v) t_{k+1} = t_k + dt."""
    bad: list[Any] = []
    for i in range(1, len(events)):
        if tuple(events[i]) <= tuple(events[i - 1]):
            bad.append(("(i) order", i - 1, i))
    if clock_at_emission is not None:
        if len(clock_at_emission) != len(events):
            raise ValueError("clock_at_emission must align with events.")
        for i, (ev, clk) in enumerate(zip(events, clock_at_emission)):
            if ev[0] < clk:
                bad.append(("(ii) past event", i, ev[0], clk))
    for reader, writer in staged_reads:
        if not writer < reader:
            bad.append(("(iii) staged read", reader, writer))
    for lag in feedback_lags:
        if lag != 1:
            bad.append(("(iv) feedback lag", lag))
    if t_prev is not None and t_next is not None and dt is not None and abs(t_next - (t_prev + dt)) > 1e-12:
        bad.append(("(v) time step", t_prev, t_next, dt))
    return _logic("INV-04", bad, "E-VAL-004")


# --------------------------------------------------------------------------- INV-05: compute budget and degrade ladder
def degrade_level(wall_times_s: Sequence[float], *, rss_bytes: float = 0.0, t_budget_s: float = 6.0,
                  kappa_spike: float = 3.0, n_med: int = 5, rss_max_bytes: float = 4 * 1024**3,
                  disk_exhausted: bool = False) -> dict[str, Any]:
    """INV-05 instantaneous classification: level 4 (RSS/disk) > level 1 (median of last 5 > budget or spike) > 0."""
    if t_budget_s <= 0 or kappa_spike <= 0 or n_med < 1:
        raise ValueError("invalid budget parameters.")
    if not wall_times_s:
        raise ValueError("need at least one wall-clock sample.")
    window = list(wall_times_s)[-n_med:]
    if any(not math.isfinite(t) or t < 0 for t in window):
        raise ValueError("wall-clock samples must be finite and non-negative.")
    ordered = sorted(window)
    mid = len(ordered) // 2
    med = ordered[mid] if len(ordered) % 2 else 0.5 * (ordered[mid - 1] + ordered[mid])
    spike = max(window)
    r_med, r_spike, r_rss = med / t_budget_s, spike / (kappa_spike * t_budget_s), rss_bytes / rss_max_bytes
    over_median, over_spike = med > t_budget_s, spike > kappa_spike * t_budget_s
    if r_rss > 1.0 or disk_exhausted:
        level = 4
    elif over_median or over_spike:
        level = 1
    else:
        level = 0
    return {"inv": "INV-05", "r": max(r_med, r_spike, r_rss), "red": level > 0, "code": "E-SIM-007" if level == 4 else
            ("E-VAL-005" if level else None), "median_s": med, "max_s": spike, "level": level,
            "rollback_applicable": False}


class DegradeLadder:
    """Stateful ladder of §13.3.5: level 1 on the first exceedance; 10 further steps still over budget -> 2, again -> 3
    (paused); RSS/disk -> 4 (clean stop, E-SIM-007).  The level never decreases within a run: every degradation changes
    the results, so ``degraded`` stays set and the run is never a valid control for an intervention comparison."""

    def __init__(self, *, patience_steps: int = 10, **budget: Any) -> None:
        self.level = 0
        self.degraded = False
        self.patience = patience_steps
        self._since_raise = 0
        self._budget = budget
        self._samples: list[float] = []

    def update(self, wall_time_s: float, *, rss_bytes: float = 0.0, disk_exhausted: bool = False) -> int:
        self._samples.append(float(wall_time_s))
        cur = degrade_level(self._samples, rss_bytes=rss_bytes, disk_exhausted=disk_exhausted, **self._budget)["level"]
        if cur == 4:
            self.level = 4
        elif self.level == 0 and cur >= 1:
            self.level, self._since_raise = 1, 0
        elif 1 <= self.level < 3 and cur >= 1:
            self._since_raise += 1
            if self._since_raise >= self.patience:
                self.level, self._since_raise = self.level + 1, 0
        elif cur == 0 and self.level in (1, 2):
            self._since_raise = 0
        self.degraded = self.degraded or self.level > 0
        return self.level


# --------------------------------------------------------------------------- class D: INV-06 ... INV-09, INV-11, INV-12
def inv06_density(counts: Sequence[float], capacities: Sequence[float], *, origin_queues: Sequence[float] = (),
                  eps: float = EPS_RHO) -> dict[str, Any]:
    """INV-06: 0 <= n_i <= N_i (relative to N_i) and B_o >= 0 (no upper bound)."""
    if len(counts) != len(capacities):
        raise ValueError("counts and capacities must align.")
    items: list[tuple[Any, float]] = []
    for i, (n, cap) in enumerate(zip(counts, capacities)):
        viol = max(0.0, -n, n - cap) if math.isfinite(n) else math.inf
        items.append((("cell", i), normalized_residual(viol, eps, cap)))
    for o, b in enumerate(origin_queues):
        items.append((("origin", o), normalized_residual(max(0.0, -b) if math.isfinite(b) else math.inf, eps, 1.0)))
    r, top = _worst(items)
    return _record("INV-06", r, "E-VAL-002", offenders=top, eps=eps)


def inv07_flux(flows: Sequence[float], sending: Sequence[float], receiving: Sequence[float],
               q_max_dt: Sequence[float], *, node_inflow: Sequence[float] = (), node_receiving: Sequence[float] = (),
               eps: float = EPS_Y) -> dict[str, Any]:
    """INV-07: 0 <= y <= min(S, R), S <= Q dt, and sum of inflows at a node <= R_j; relative to Q dt."""
    n = len(flows)
    if not (n == len(sending) == len(receiving) == len(q_max_dt)) or len(node_inflow) != len(node_receiving):
        raise ValueError("arrays must align.")
    items: list[tuple[Any, float]] = []
    for i in range(n):
        y, s, rcv, q = flows[i], sending[i], receiving[i], q_max_dt[i]
        viol = max(0.0, -y, y - min(s, rcv), s - q) if all(math.isfinite(v) for v in (y, s, rcv, q)) else math.inf
        items.append((("link", i), normalized_residual(viol, eps, q)))
    for j, (inflow, rcv) in enumerate(zip(node_inflow, node_receiving)):
        items.append((("node", j), normalized_residual(max(0.0, inflow - rcv), eps, rcv)))
    r, top = _worst(items)
    return _record("INV-07", r, "E-VAL-002", offenders=top, eps=eps)


def inv08_water_volume(v_before: float, v_after: float, net_rain_volume: float, boundary_outflow: float,
                       pump_outflow: float, *, tol: float = TOL_CONS) -> dict[str, Any]:
    """INV-08: |V+ - V - (P_net A - Phi_out - Phi_pump)| <= tol max(1, V); pumps and boundary flow are outflows."""
    residual = (v_after - v_before) - (net_rain_volume - boundary_outflow - pump_outflow)
    scale = max(abs(v_before), abs(v_after), abs(net_rain_volume))
    return _record("INV-08", normalized_residual(residual, tol, scale), "E-VAL-001", residual=residual, tol=tol)


def inv09_finite_nonneg(fields: Mapping[str, Sequence[float]], *, nonnegative: Iterable[str] = (),
                        bounded: Mapping[str, tuple[float, float]] | None = None, tol_neg: float = TOL_NEG,
                        clipped_amounts: Mapping[str, float] | None = None) -> dict[str, Any]:
    """INV-09: every value finite (zero tolerance); named fields non-negative within tol_neg of the field scale;
    ``bounded`` fields (e.g. SoC) inside [lo, hi].  ``clipped_amounts`` reports repairs made by the module: any
    positive amount is red (a silent clip hides the fault, §13.5 F2)."""
    nonneg = set(nonnegative)
    items: list[tuple[Any, float]] = []
    for name, values in sorted(fields.items()):
        vals = list(values)
        if any(not math.isfinite(v) for v in vals):
            items.append((name, math.inf))
            continue
        scale = max((abs(v) for v in vals), default=1.0)
        worst_neg = max((-v for v in vals), default=0.0) if name in nonneg else 0.0
        viol = max(0.0, worst_neg)
        if bounded and name in bounded:
            lo, hi = bounded[name]
            viol = max(viol, max((lo - v for v in vals), default=0.0), max((v - hi for v in vals), default=0.0), 0.0)
        items.append((name, normalized_residual(viol, tol_neg, scale) if viol > 0 else 0.0))
    for name, amount in sorted((clipped_amounts or {}).items()):
        items.append((f"clip:{name}", math.inf if amount > 0 else 0.0))
    r, top = _worst(items)
    return _record("INV-09", r, "E-VAL-002", offenders=top, tol_neg=tol_neg)


def inv10_units(fields: Mapping[str, str], dictionary: Mapping[str, str]) -> dict[str, Any]:
    """INV-10: the unit label of every field equals the dictionary label; differing labels are classified by
    dimension and conversion factor (a "self-consistent" km/h-read-as-m/s error is a scale mismatch, §13.5 F4)."""
    bad: list[Any] = []
    for name, unit in sorted(fields.items()):
        expected = dictionary.get(name)
        if expected is None:
            bad.append((name, "missing_in_dictionary", unit, None))
        elif unit != expected:
            bad.append((name, _classify_unit_mismatch(unit, expected), unit, expected))
    return _logic("INV-10", bad, "E-SIM-010")


_UNITS: dict[str, tuple[tuple[int, ...], float]] = {  # unit -> (dimension exponents [L, T, M, N(PCU/pax/veh)], SI factor)
    "m": ((1, 0, 0, 0), 1.0), "km": ((1, 0, 0, 0), 1000.0), "s": ((0, 1, 0, 0), 1.0), "min": ((0, 1, 0, 0), 60.0),
    "h": ((0, 1, 0, 0), 3600.0), "m/s": ((1, -1, 0, 0), 1.0), "km/h": ((1, -1, 0, 0), 1 / 3.6),
    "PCU": ((0, 0, 0, 1), 1.0), "PCU/s": ((0, -1, 0, 1), 1.0), "PCU/h": ((0, -1, 0, 1), 1 / 3600.0),
    "PCU/m": ((-1, 0, 0, 1), 1.0), "PCU/km": ((-1, 0, 0, 1), 1e-3), "m3": ((3, 0, 0, 0), 1.0),
    "m3/s": ((3, -1, 0, 0), 1.0), "L/s": ((3, -1, 0, 0), 1e-3), "mm": ((1, 0, 0, 0), 1e-3),
    "mm/h": ((1, -1, 0, 0), 1e-3 / 3600.0), "1": ((0, 0, 0, 0), 1.0), "%": ((0, 0, 0, 0), 0.01),
    "pax": ((0, 0, 0, 1), 1.0), "pax/s": ((0, -1, 0, 1), 1.0), "p.u.": ((0, 0, 0, 0), 1.0),
}


def _classify_unit_mismatch(unit: str, expected: str) -> str:
    if unit in _UNITS and expected in _UNITS:
        (d1, f1), (d2, f2) = _UNITS[unit], _UNITS[expected]
        if d1 != d2:
            return "dimension_mismatch"
        return "scale_mismatch" if not math.isclose(f1, f2, rel_tol=1e-12) else "alias"
    return "label_mismatch"


def inv11_passengers(queued: Sequence[float], onboard: Sequence[float], exited: float, arrived: float,
                     *, tol: float = TOL_CONS) -> dict[str, Any]:
    """INV-11: sum_k Q_k + sum_n B_n + E = A (platforms + on board + left the system = entered)."""
    residual = math.fsum(queued) + math.fsum(onboard) + exited - arrived
    return _record("INV-11", normalized_residual(residual, tol, arrived), "E-VAL-001", residual=residual, tol=tol)


def inv12_assignment(od_demands: Mapping[str, float], path_flows: Mapping[str, Sequence[float]],
                     *, node_balances: Iterable[tuple[str, float, float]] = (), tol: float = TOL_CONS) -> dict[str, Any]:
    """INV-12: (a) sum_p h_p = d_w per OD, (b) node balance per origin (``node_balances`` entries are
    (label, out_minus_in, D_o 1[v=o] - d_v^o)), (c) h_p >= 0."""
    items: list[tuple[Any, float]] = []
    for w, d in sorted(od_demands.items()):
        flows = list(path_flows.get(w, []))
        items.append((("(a) sum", w), normalized_residual(math.fsum(flows) - d, tol, d)))
        neg = max((-h for h in flows), default=0.0)
        items.append((("(c) nonneg", w), normalized_residual(max(0.0, neg), tol, d)))
    for label, lhs, rhs in node_balances:
        items.append((("(b) node", label), normalized_residual(lhs - rhs, tol, abs(rhs))))
    r, top = _worst(items)
    return _record("INV-12", r, "E-VAL-001", offenders=top, tol=tol)


# --------------------------------------------------------------------------- class S: INV-13, INV-14
def hash_chain(states: Iterable[Any], *, seed: str = "") -> list[str]:
    """h_k = SHA256(h_{k-1} || canonical-JSON(state_k)); canonical = sorted keys, no whitespace, floats via repr."""
    chain, prev = [], seed.encode()
    for state in states:
        payload = json.dumps(state, sort_keys=True, separators=(",", ":"), allow_nan=False, default=_reject).encode()
        prev = hashlib.sha256(prev + payload).hexdigest().encode()
        chain.append(prev.decode())
    return chain


def _reject(obj: Any) -> Any:
    raise TypeError(f"non-canonical value {type(obj).__name__} in hashed state (sets/objects must be sorted lists).")


def inv13_determinism(chain_a: Sequence[str], chain_b: Sequence[str], *, rtol_cross_platform: float | None = None,
                      kpi_a: Mapping[str, float] | None = None, kpi_b: Mapping[str, float] | None = None
                      ) -> dict[str, Any]:
    """INV-13: identical version triple -> identical hash chain (bit-exact on one platform).  On different platforms
    only KPIs within ``rtol_cross_platform`` (U, 1e-9) are required."""
    if rtol_cross_platform is not None and kpi_a is not None and kpi_b is not None:
        bad = [(k, kpi_a[k], kpi_b.get(k)) for k in sorted(kpi_a)
               if k not in kpi_b or not math.isclose(kpi_a[k], kpi_b[k], rel_tol=rtol_cross_platform, abs_tol=0.0)]
        return _logic("INV-13", bad, "E-SIM-009", mode="cross_platform_kpi")
    first = next((k for k, (x, y) in enumerate(zip(chain_a, chain_b)) if x != y), None)
    bad = []
    if len(chain_a) != len(chain_b):
        bad.append(("length", len(chain_a), len(chain_b)))
    if first is not None:
        bad.append(("first_divergent_step", first))
    return _logic("INV-13", bad, "E-SIM-009", mode="bit_exact")


def inv14_single_writer(writes: Iterable[tuple[str, str]], owners: Mapping[str, str]) -> dict[str, Any]:
    """INV-14: every field is written by exactly one module and that module is the registered owner."""
    writers: dict[str, set[str]] = {}
    for module, field in writes:
        writers.setdefault(field, set()).add(module)
    bad = []
    for field in sorted(writers):
        owner = owners.get(field)
        if owner is None:
            bad.append((field, "not_in_ownership_ledger", sorted(writers[field])))
        elif writers[field] != {owner}:
            bad.append((field, "foreign_writer", owner, sorted(writers[field] - {owner})))
    return _logic("INV-14", bad, "E-SIM-010")


# --------------------------------------------------------------------------- sector pack: INV-15 ... INV-18
def hazen_williams_headloss(q_m3s: float, length_m: float, diameter_m: float, c_hw: float) -> float:
    """Independent SI Hazen-Williams loss h = 10.67 L |Q|^1.852 / (C^1.852 D^4.87), signed with Q (INV-15(b) re-check)."""
    if min(length_m, diameter_m, c_hw) <= 0:
        raise ValueError("L, D, C must be positive.")
    return math.copysign(10.67 * length_m * abs(q_m3s) ** 1.852 / (c_hw**1.852 * diameter_m**4.87), q_m3s)


def inv15_hydraulics(
    node_continuity: Iterable[tuple[str, float, float, float]] = (),
    edge_heads: Iterable[tuple[str, float, float, float, float]] = (),
    *,
    q_req_total: float = 0.0,
    tol_hyd: float = TOL_HYD,
    tol_h_m: float = TOL_H_M,
) -> dict[str, Any]:
    """INV-15 (a) node continuity  sum_in Q - sum_out Q = q_act + dV/dt  [entries: (node, in_minus_out, q_act, dV_dt)];
    (b) head consistency |H_i - H_j - h_a(Q_a)| <= tol_H  [entries: (edge, H_i, H_j, Q, h_a(Q) from the *independent* law)]."""
    items_a = [(("a", n), normalized_residual(lhs - (q + dv), tol_hyd, q_req_total)) for n, lhs, q, dv in node_continuity]
    items_b = [(("b", e), normalized_residual(hi - hj - h, tol_h_m, 1.0)) for e, hi, hj, _q, h in edge_heads]
    ra, top_a = _worst(items_a)
    rb, top_b = _worst(items_b)
    return _record("INV-15", max(ra, rb), "E-VAL-001" if ra >= rb else "E-VAL-002", r_continuity=ra, r_head=rb,
                   offenders=top_a + top_b)


def inv16_stock(s_before: float, s_after: float, f_in: float, f_out: float, loss: float, dt_s: float, s_max: float,
                *, tol: float = TOL_STOCK) -> dict[str, Any]:
    """INV-16: |S+ - S - dt (F_in - F_out - L)| <= tol max(1, S_max)  and  0 <= S <= S_max;  L >= 0 declared."""
    if loss < 0 or dt_s <= 0 or s_max <= 0:
        raise ValueError("loss >= 0, dt > 0 and S_max > 0 required.")
    residual = s_after - s_before - dt_s * (f_in - f_out - loss)
    r_bal = normalized_residual(residual, tol, s_max)
    bound = max(0.0, -s_after, s_after - s_max)
    r_bound = normalized_residual(bound, tol, s_max)
    return _record("INV-16", max(r_bal, r_bound), "E-VAL-001" if r_bal >= r_bound else "E-VAL-002",
                   residual=residual, relative_residual=residual / max(1.0, s_max), r_balance=r_bal, r_bounds=r_bound)


def inv17_compartments(
    compartment_sums: Sequence[tuple[str, float, float]] = (),
    *,
    total_change: float | None = None,
    births_plus_migration: float = 0.0,
    dt_s: float = 1.0,
    evacuation: Mapping[str, float] | None = None,
    tol: float = TOL_CONS,
) -> dict[str, Any]:
    """INV-17: (a) per cell sum_c N_c = N_p [(label, sum_compartments, N_p)]; (b) system-wide
    sum dN = dt (B + M); (c) N_origin + N_transit + N_shelter + N_safe = N_ordered.  Real-valued counts only."""
    items: list[tuple[Any, float]] = [(("a", lab), normalized_residual(s - n, tol, n)) for lab, s, n in compartment_sums]
    if total_change is not None:
        items.append((("b", "system"), normalized_residual(total_change - dt_s * births_plus_migration, tol, 1.0)))
    if evacuation is not None:
        parts = sum(evacuation[k] for k in ("origin", "transit", "shelter", "safe"))
        residual = parts - evacuation["ordered"]
        items.append((("c", "evacuation"), normalized_residual(residual, tol, evacuation["ordered"])))
    r, top = _worst(items)
    return _record("INV-17", r, "E-VAL-001", offenders=top)


def lognormal_fragility(intensity: float, theta: float, beta: float) -> float:
    """P(damage state exceeded) = Phi(ln(x/theta)/beta) (illustrative fragility of §13.8.6, label U)."""
    if intensity <= 0:
        return 0.0
    return 0.5 * (1.0 + math.erf(math.log(intensity / theta) / beta / math.sqrt(2.0)))


def inv18_service_damage(phi: Sequence[float], damage_before: Sequence[float], damage_after: Sequence[float],
                         repairs: Iterable[int] = (), *, eps_phi: float = EPS_PHI) -> dict[str, Any]:
    """INV-18: phi in [0, 1] (no clipping); d_{k+1} >= d_k unless an explicit repair event covers the asset index."""
    if len(damage_before) != len(damage_after):
        raise ValueError("damage arrays must align.")
    repaired = set(repairs)
    r_phi = 0.0
    for v in phi:
        r_phi = max(r_phi, math.inf if not math.isfinite(v) else normalized_residual(max(0.0, -v, v - 1.0), eps_phi))
    nonfinite = [i for i, (b, a) in enumerate(zip(damage_before, damage_after)) if not (math.isfinite(a) and math.isfinite(b))]
    healed = [(i, b, a) for i, (b, a) in enumerate(zip(damage_before, damage_after))
              if i not in nonfinite and a < b and i not in repaired]
    r = math.inf if (healed or nonfinite) else r_phi
    return _record("INV-18", r, "E-VAL-002", r_bounds=r_phi, self_healing=healed[:MAX_REPORTED],
                   max_decrease=max((b - a for _, b, a in healed), default=0.0))


# --------------------------------------------------------------------------- static: INV-19, INV-20
def spectral_radius(matrix: Sequence[Sequence[float]]) -> float:
    """Largest |eigenvalue| (numpy; O(n^3), n <= 64 sectors)."""
    import numpy as np

    a = np.asarray(matrix, dtype=float)
    if a.ndim != 2 or a.shape[0] != a.shape[1]:
        raise ValueError("matrix must be square.")
    return float(max(abs(np.linalg.eigvals(a)))) if a.size else 0.0


def leontief_amplification(matrix: Sequence[Sequence[float]]) -> float:
    """||(I - A*)^-1||_inf (largest absolute row sum); requires rho(A*) < 1."""
    import numpy as np

    a = np.asarray(matrix, dtype=float)
    if spectral_radius(a) >= 1.0 - _RHO_ROUNDOFF:
        raise ValueError("(I - A*)^-1 has no non-negative series: rho(A*) >= 1.")
    return float(np.abs(np.linalg.inv(np.eye(a.shape[0]) - a)).sum(axis=1).max())


def inv19_io_stability(a_star: Sequence[Sequence[float]], q: Sequence[float] = (), *, rho_max: float = RHO_MAX_IO,
                       eps_q: float = EPS_PHI, max_sectors: int = 64) -> dict[str, Any]:
    """INV-19 (static, fail-fast): A* >= 0, rho(A*) < 1 (necessary) and <= rho_max (policy 0.95), n <= 64;
    operating levels 0 <= q_s <= 1.  Red at load = the run does not start (E-SIM-010)."""
    n = len(a_star)
    if n == 0 or n > max_sectors or any(len(row) != n for row in a_star):
        raise ValueError("A* must be square with 1..64 sectors.")
    if not 0.0 < rho_max < 1.0:
        raise ValueError("rho_max must lie in (0, 1).")
    negative = [(i, j) for i, row in enumerate(a_star) for j, v in enumerate(row) if v < 0 or not math.isfinite(v)]
    rho = math.inf if negative else spectral_radius(a_star)
    r_q = max((normalized_residual(max(0.0, -v, v - 1.0), eps_q) for v in q), default=0.0)
    r_rho = rho / rho_max
    if r_rho <= 1.0 + _RHO_ROUNDOFF:  # eigenvalue round-off must not turn the design boundary rho = rho_max red
        r_rho = min(r_rho, 1.0)
    r = max(r_rho, r_q)
    out = _record("INV-19", r, "E-SIM-010" if r_rho > 1.0 else ("E-VAL-002" if r_q > 1.0 else None),
                  rho=rho, rho_max=rho_max, negative_entries=negative[:MAX_REPORTED], r_q=r_q,
                  necessary_condition_ok=rho < 1.0 - _RHO_ROUNDOFF, starts_run=(r <= 1.0))
    if rho < 1.0 - _RHO_ROUNDOFF:  # rho = 1 - 2e-16 is rho = 1 (round-off), where (I - A*) is singular
        out["amplification_inf_norm"] = leontief_amplification(a_star)
        out["amplification_lower_bound"] = 1.0 / (1.0 - rho)
    return out


def strongly_connected_components(nodes: Iterable[str], edges: Iterable[tuple[str, str]]) -> list[list[str]]:
    """Tarjan SCC (iterative, deterministic: nodes and successors visited in sorted order); components sorted."""
    succ: dict[str, list[str]] = {n: [] for n in nodes}
    for u, v in edges:
        succ[u].append(v)
    for n in succ:
        succ[n].sort()
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    comps: list[list[str]] = []
    counter = 0
    for root in sorted(succ):
        if root in index:
            continue
        work = [(root, 0)]
        while work:
            node, i = work.pop()
            if i == 0:
                index[node] = low[node] = counter
                counter += 1
                stack.append(node)
                on_stack.add(node)
            recurse = False
            for k in range(i, len(succ[node])):
                nxt = succ[node][k]
                if nxt not in index:
                    work.append((node, k + 1))
                    work.append((nxt, 0))
                    recurse = True
                    break
                if nxt in on_stack:
                    low[node] = min(low[node], index[nxt])
            if recurse:
                continue
            if low[node] == index[node]:
                comp = []
                while True:
                    w = stack.pop()
                    on_stack.discard(w)
                    comp.append(w)
                    if w == node:
                        break
                comps.append(sorted(comp))
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
    return sorted(comps)


def inv20_same_step_graph(slots: Mapping[str, float], edges: Iterable[tuple[str, str, int]]) -> dict[str, Any]:
    """INV-20 (static): edges (u, v, lag): v reads u's staged value.  lag 0 edges must satisfy slot(u) < slot(v) and
    form a DAG (Kahn, ties by slot then name); an edge with slot(u) >= slot(v) must declare lag = 1 (committed state of
    step k-1).  Returns the topological order, the unresolved set, the back-slot edges and the non-trivial strongly
    connected components of the same-step graph (the cycles the message must list, §13.8.2)."""
    edge_list = [(u, v, int(lag)) for u, v, lag in edges]
    for u, v, lag in edge_list:
        if u not in slots or v not in slots or lag not in (0, 1):
            raise ValueError("edges must reference known modules and lag in {0, 1}.")
    same_step = sorted({(u, v) for u, v, lag in edge_list if lag == 0})
    back_edges = sorted((u, v) for u, v in same_step if not slots[u] < slots[v])
    indeg = {m: 0 for m in slots}
    for _u, v in same_step:
        indeg[v] += 1
    ready = sorted((m for m, d in indeg.items() if d == 0), key=lambda m: (slots[m], m))
    order: list[str] = []
    while ready:
        m = ready.pop(0)
        order.append(m)
        for u, v in same_step:
            if u == m:
                indeg[v] -= 1
                if indeg[v] == 0:
                    ready.append(v)
        ready.sort(key=lambda x: (slots[x], x))
    remaining = sorted(m for m in slots if m not in order)
    sccs = [c for c in strongly_connected_components(slots, same_step)
            if len(c) > 1 or any(u == v for u, v in same_step if u == c[0])]
    ok = not remaining and not back_edges
    return _record("INV-20", 0.0 if ok else math.inf, None if ok else "E-SIM-010", order=order, remaining=remaining,
                   back_edges=back_edges, sccs=sccs, starts_run=ok)


# --------------------------------------------------------------------------- the gate, offenders, drift (§13.1, §13.3)
OFFENDER = {  # default module that must refine (§13.3.4 / §13.8.4) and the R1 action it receives
    "INV-01": ("MOD-TRF", "halve dt_c (m <- 2m)"), "INV-02": ("MOD-HYD", "double sub-steps (m_h <= 16)"),
    "INV-06": ("MOD-TRF", "halve dt_c (m <- 2m)"), "INV-07": ("MOD-TRF", "halve dt_c (m <- 2m)"),
    "INV-08": ("MOD-HYD", "double sub-steps (m_h <= 16)"), "INV-09": ("<field owner>", "refine owner module"),
    "INV-11": ("MOD-MTR", "split the event window (process at dtau/2)"),
    "INV-12": ("MOD-ASG", "theta_min <- theta_min / 2"),
    "INV-04": ("<emitting module>", None), "INV-15": ("MOD-WTR", "re-solve with tolerance x 0.1 and halve tank step"),
    "INV-16": ("<stock owner>", None), "INV-17": ("MOD-HLT/EMG/POP", None), "INV-18": ("MOD-VUL", None),
    "INV-03": ("<leading component>", None),
}
FATAL = {"INV-10", "INV-14", "INV-19", "INV-20"}  # contract / configuration errors: no rollback can fix them


def evaluate_gate(results: Iterable[Mapping[str, Any]], *, step: int = 0) -> dict[str, Any]:
    """ACCEPT <=> every r_i <= 1 and nothing fatal (§13.1).  Returns the r-vector (DAT-VAL-01), the red list, the
    dominant INV and, on REJECT, the EVT-VAL-01 payload skeleton with the largest K = 20 offenders."""
    rs = {rec["inv"]: rec for rec in results}
    rvec = {inv: rec["r"] for inv, rec in sorted(rs.items())}
    red = sorted((inv for inv, r in rvec.items() if r > 1.0), key=lambda i: (-rvec[i] if math.isfinite(rvec[i]) else -math.inf, i))
    fatal = [inv for inv in red if inv in FATAL]
    dominant = red[0] if red else None
    event = None
    if red:
        mod, action = OFFENDER.get(dominant, ("<unknown>", None))
        event = {"event": "EVT-VAL-01", "step": step, "inv": dominant, "r": rvec[dominant],
                 "code": rs[dominant].get("code"), "offender_module": mod, "r1_action": action,
                 "offenders": list(rs[dominant].get("offenders", rs[dominant].get("violations", [])))[:MAX_REPORTED],
                 "all_red": red, "refinable": dominant not in FATAL and action is not None}
    finite = [r for r in rvec.values() if math.isfinite(r)]
    return {"accept": not red, "fatal": bool(fatal), "r_vector": rvec, "red": red, "dominant": dominant,
            "max_r": math.inf if any(not math.isfinite(r) for r in rvec.values()) else max(finite, default=0.0),
            "event": event}


class DriftMonitor:
    """EWMA of rho_k = max_i r_i(k): drift <=> EWMA > theta and k >= W steps since the last checkpoint/R2 (§13.3.3)."""

    def __init__(self, *, lam: float = 0.2, theta: float = 0.5, window: int = 10) -> None:
        if not (0.0 < lam <= 1.0 and theta > 0 and window >= 1):
            raise ValueError("invalid EWMA parameters.")
        self.lam, self.theta, self.window = lam, theta, window
        self.ewma = 0.0
        self.steps = 0

    def update(self, max_r: float) -> dict[str, Any]:
        if not math.isfinite(max_r) or max_r < 0:
            raise ValueError("max_r must be finite and non-negative (a red step is rejected before the EWMA).")
        self.steps += 1
        self.ewma = self.lam * max_r + (1.0 - self.lam) * self.ewma
        return {"step": self.steps, "rho": max_r, "ewma": self.ewma,
                "drift": self.ewma > self.theta and self.steps >= self.window}

    def reset(self) -> None:
        """Called at a checkpoint or after R2 (restart of the W-step window)."""
        self.ewma, self.steps = 0.0, 0
