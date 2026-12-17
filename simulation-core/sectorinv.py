"""Sector-Pack invariant support (DOC-02 section 13.8, INV-15 ... INV-20).

``invariant_gate`` holds the pure predicates (``inv15_hydraulics`` ... ``inv20_same_step_graph``).  This module adds what
section 13.8 requires *around* them, additively (no hashed file is touched):

* slow cadence (ADR-051): per-module clocks, the module's own Delta-tau_m, and a scan that never counts a skipped step as
  "green" (13.8.1);
* the independent MOD-VAL head law ``h_a`` (pipe, minor-loss valve, pump = minus the head gain), the pressure-driven demand
  ratio xi(p) and a small series-chain solver that reproduces fault F13 end to end (13.8.2, 13.8.6);
* reference book-keeping ledgers whose updates are conservative by construction and never clip: ``StockLedger`` (INV-16),
  ``CompartmentLedger`` / ``EvacuationLedger`` (INV-17), ``DamageLedger`` (INV-18, running maximum, explicit repairs);
* the static load-time check of INV-19 + INV-20 (fail fast, E-SIM-010), the run-time lag-label check at every cross-module
  read, and an atomic guard for scenario events that change A* or the dependency graph (13.8.1);
* offender attribution and the INV-15 R1 refinement schedule (13.8.4).

Labels: structure and tolerances are DOC-02 (C where reproduced); the demand-ratio window and the minor-loss law are the
illustrative U choices named in the docstrings (the sector model itself lives in doc [20], not in this repository).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Iterable, Mapping, Sequence

import coupling
import invariant_gate as g

G_ACC = 9.80665  # m/s2, minor-loss law only

SLOW_CADENCE_S: dict[str, float] = {  # ADR-051: multiples of dtau = 60 s (WTR: 300 s and on events)
    "MOD-WTR": 300.0, "MOD-EMG": 300.0, "MOD-HLT": 900.0, "MOD-ECO": 3600.0, "MOD-SUP": 3600.0,
}
STOCK_OWNER_DEFAULT: dict[str, str] = {"tank": "MOD-WTR", "fuel": "MOD-SUP", "essentials": "MOD-SUP"}
COMPARTMENT_OWNERS = ("MOD-HLT", "MOD-EMG", "MOD-POP")
R1_MAX_ATTEMPTS_INV15 = 3  # 13.8.4: still red after 3 refinements -> logic error (R2, then E-SIM-003)


# =============================================================================================================
# slow cadence (ADR-051)
# =============================================================================================================
class ModuleClock:
    """Update clock of one module.  Step 0 is the initial condition (not an update); the module updates at every step that is
    a multiple of its cadence and at explicitly registered event steps.  ``update(k)`` returns Delta-tau_m, the time since the
    module's *own* previous update (3600 s for ECO, never the 60 s synchronisation step)."""

    def __init__(self, module: str, cadence_s: float | None = None, *, dtau_s: float = 60.0) -> None:
        cadence = SLOW_CADENCE_S.get(module, dtau_s) if cadence_s is None else cadence_s
        self.module = module
        self.dtau_s = float(dtau_s)
        self.every = coupling.cadence_steps(cadence, dtau_s)
        self._last = 0
        self._events: set[int] = set()

    def request_event(self, step: int) -> None:
        if step < 1:
            raise ValueError("event steps start at 1")
        self._events.add(int(step))

    def due(self, step: int) -> bool:
        if step < 0:
            raise ValueError("step must be >= 0")
        return step >= 1 and (step % self.every == 0 or step in self._events)

    @property
    def last_update_step(self) -> int:
        return self._last

    def update(self, step: int) -> float:
        if not self.due(step):
            raise ValueError(f"{self.module} is not due at step {step} (cadence {self.every} steps)")
        if step <= self._last:
            raise ValueError("updates must move forward in time")
        dt_m = (step - self._last) * self.dtau_s
        self._last = int(step)
        return dt_m


class CadenceScan:
    """Per-step invariant scan over modules of different cadence.  A module that does not update at a step is recorded as
    *not evaluated* (r = None): its zero residual is structural and must not be reported as a green check (13.8.1)."""

    def __init__(self) -> None:
        self.rows: list[dict[str, Any]] = []

    def step(self, k: int, clocks: Mapping[str, ModuleClock],
             checks: Mapping[str, Callable[[float], Mapping[str, Any]]]) -> dict[str, Any]:
        """``checks[module](dt_m)`` returns an invariant record (with key ``r``); it is called only for due modules."""
        out: dict[str, Any] = {}
        for name in sorted(clocks):
            clock = clocks[name]
            if clock.due(k):
                dt_m = clock.update(k)
                rec = checks[name](dt_m)
                self.rows.append({"step": k, "module": name, "evaluated": True, "dt_m": dt_m, "r": float(rec["r"]),
                                  "red": bool(rec["r"] > 1.0)})
                out[name] = dict(rec, dt_m=dt_m, evaluated=True)
            else:
                self.rows.append({"step": k, "module": name, "evaluated": False, "dt_m": None, "r": None, "red": False})
                out[name] = {"evaluated": False, "r": None}
        return out

    def coverage(self) -> dict[str, dict[str, int]]:
        cov: dict[str, dict[str, int]] = {}
        for row in self.rows:
            c = cov.setdefault(row["module"], {"evaluated": 0, "skipped": 0, "red": 0})
            c["evaluated" if row["evaluated"] else "skipped"] += 1
            c["red"] += int(row["red"])
        return cov

    def green_checks(self) -> int:
        """Number of *evaluated* module-steps with r <= 1 (skipped steps never count)."""
        return sum(1 for r in self.rows if r["evaluated"] and not r["red"])


# =============================================================================================================
# INV-15: independent MOD-VAL head law, pressure-driven demand, series-chain reproduction of F13
# =============================================================================================================
def pressure_demand_ratio(p_m: float, p_min_m: float = 0.0, p_req_m: float = 15.0) -> float:
    """xi(p) in [0, 1] (pressure-dependent demand, 13.8.2): 0 at p <= p_min, 1 at p >= p_req, Wagner square-root between.
    The default window 0-15 m is the one of F13 (U).  This is the *definition* of xi, not a repair of a computed value."""
    if not p_min_m < p_req_m:
        raise ValueError("need p_min < p_req")
    if not math.isfinite(p_m):
        raise ValueError("pressure must be finite")
    if p_m <= p_min_m:
        return 0.0
    if p_m >= p_req_m:
        return 1.0
    return math.sqrt((p_m - p_min_m) / (p_req_m - p_min_m))


def pump_head(q_m3s: float, h_shutoff_m: float, k_s2m5: float) -> float:
    """Pump head gain H_p(Q) = H0 - k Q^2 (m), Q >= 0 (check valve)."""
    if q_m3s < 0:
        raise ValueError("pump flow must be >= 0 (check valve)")
    return h_shutoff_m - k_s2m5 * q_m3s * q_m3s


def edge_head_law(edge: Mapping[str, Any], q_m3s: float) -> float:
    """h_a(Q): head *loss* of a pipe (Hazen-Williams SI, signed) or valve (K v^2/2g, signed, U) and the *negative* of the head
    gain of a pump.  Written independently of any MOD-WTR solver: MOD-VAL re-computes it from the declared edge data only."""
    kind = edge["kind"]
    if kind == "pipe":
        return g.hazen_williams_headloss(q_m3s, edge["length_m"], edge["diameter_m"], edge["c_hw"])
    if kind == "pump":
        return -pump_head(q_m3s, edge["h_shutoff_m"], edge["k"])
    if kind == "valve":
        if edge["k_minor"] < 0 or edge["diameter_m"] <= 0:
            raise ValueError("valve needs k_minor >= 0 and diameter > 0")
        area = math.pi * edge["diameter_m"] ** 2 / 4.0
        return edge["k_minor"] * q_m3s * abs(q_m3s) / (2.0 * G_ACC * area * area)
    raise ValueError(f"unknown edge kind {kind!r}")


def rescan_hydraulics(edges: Mapping[str, Mapping[str, Any]], heads: Mapping[str, float], flows: Mapping[str, float], *,
                      node_balance: Iterable[tuple[str, float, float, float]] = (), q_req_total: float = 0.0,
                      tol_hyd: float = g.TOL_HYD, tol_h_m: float = g.TOL_H_M) -> dict[str, Any]:
    """MOD-VAL's independent INV-15 scan: (b) recomputes every h_a(Q_a) itself and compares with the heads the solver
    reported; (a) uses the node balances (node, sum_in - sum_out, q_act, dV/dt) supplied by the solver."""
    entries = [(name, heads[e["from"]], heads[e["to"]], flows[name], edge_head_law(e, flows[name]))
               for name, e in sorted(edges.items())]
    return g.inv15_hydraulics(node_balance, entries, q_req_total=q_req_total, tol_hyd=tol_hyd, tol_h_m=tol_h_m)


def solve_series_chain(h_source_m: float, pipe: Mapping[str, Any], z_node_m: float, q_req_m3s: float, *,
                       pump: Mapping[str, Any] | None = None, pump_sign: int = +1, p_min_m: float = 0.0,
                       p_req_m: float = 15.0, tol: float = 1e-14) -> dict[str, Any]:
    """Reservoir (fixed head) -> optional pump -> pipe -> demand node with pressure-dependent demand: the smallest chain
    in which F13 can be reproduced.  Solves Q = q_req xi(H_node - z) by bisection on [0, q_req] (f(0) <= 0 <= f(q_req) since
    xi in [0, 1]).  ``pump_sign = -1`` injects fault F13 (the pump is added as a loss).  Returns the solution and the
    ``edges / heads / flows`` dictionaries for ``rescan_hydraulics``."""
    if pump_sign not in (-1, 1):
        raise ValueError("pump_sign must be +1 or -1")
    if q_req_m3s < 0:
        raise ValueError("q_req must be >= 0")

    def head_after_pump(q: float) -> float:
        return h_source_m + (pump_sign * pump_head(q, pump["h_shutoff_m"], pump["k"]) if pump else 0.0)

    def node_head(q: float) -> float:
        return head_after_pump(q) - g.hazen_williams_headloss(q, pipe["length_m"], pipe["diameter_m"], pipe["c_hw"])

    def f(q: float) -> float:
        return q - q_req_m3s * pressure_demand_ratio(node_head(q) - z_node_m, p_min_m, p_req_m)

    lo, hi = 0.0, q_req_m3s
    if f(lo) == 0.0:
        q = lo
    elif f(hi) == 0.0:
        q = hi
    else:
        for _ in range(400):
            mid = 0.5 * (lo + hi)
            if f(mid) < 0.0:
                lo = mid
            else:
                hi = mid
            if hi - lo <= tol * max(1.0, hi):
                break
        q = 0.5 * (lo + hi)
    h_node = node_head(q)
    xi = pressure_demand_ratio(h_node - z_node_m, p_min_m, p_req_m)
    edges: dict[str, dict[str, Any]] = {"pipe": {"kind": "pipe", "from": "P", "to": "D", **{k: pipe[k] for k in ("length_m", "diameter_m", "c_hw")}}}
    heads = {"R": h_source_m, "P": head_after_pump(q), "D": h_node}
    flows = {"pipe": q}
    if pump:
        edges["pump"] = {"kind": "pump", "from": "R", "to": "P", "h_shutoff_m": pump["h_shutoff_m"], "k": pump["k"]}
        flows["pump"] = q
    else:
        edges["pipe"]["from"] = "R"
    return {"q": q, "h_node": h_node, "pressure_m": h_node - z_node_m, "xi": xi, "q_act": q_req_m3s * xi,
            "edges": edges, "heads": heads, "flows": flows}


# =============================================================================================================
# INV-16 / INV-17 / INV-18 reference ledgers (conservative by construction, never clipping)
# =============================================================================================================
class StockLedger:
    """Stocks with declared sources, sinks, losses and debit-credit transfers.  A transfer src -> dst debits and credits the
    same rate, so it creates no goods; the declared loss L >= 0 is the only exit besides consumption and the boundary.
    ``step`` is atomic: if any stock would leave [0, S_max] or fail INV-16, nothing is applied (no clipping)."""

    def __init__(self, stocks: Mapping[str, tuple[float, float]]) -> None:
        for name, (s, s_max) in stocks.items():
            if s_max <= 0 or not (0.0 <= s <= s_max):
                raise ValueError(f"stock {name!r}: need S_max > 0 and 0 <= S <= S_max")
        self.s = {k: float(v[0]) for k, v in stocks.items()}
        self.s_max = {k: float(v[1]) for k, v in stocks.items()}

    def step(self, dt_s: float, *, f_in: Mapping[str, float] | None = None, f_out: Mapping[str, float] | None = None,
             loss: Mapping[str, float] | None = None,
             transfers: Iterable[tuple[str, str, float]] = ()) -> dict[str, Any]:
        f_in, f_out, loss = dict(f_in or {}), dict(f_out or {}), dict(loss or {})
        ext_in, ext_out = sum(f_in.values()), sum(f_out.values())
        tin, tout = dict.fromkeys(self.s, 0.0), dict.fromkeys(self.s, 0.0)
        for src, dst, rate in transfers:
            if src not in self.s or dst not in self.s or rate < 0:
                raise ValueError("transfers need known stocks and rate >= 0")
            tout[src] += rate
            tin[dst] += rate
        staged: dict[str, float] = {}
        records: dict[str, dict[str, Any]] = {}
        for name in sorted(self.s):
            fi, fo, lo = f_in.get(name, 0.0) + tin[name], f_out.get(name, 0.0) + tout[name], loss.get(name, 0.0)
            staged[name] = self.s[name] + dt_s * (fi - fo - lo)
            records[name] = g.inv16_stock(self.s[name], staged[name], fi, fo, lo, dt_s, self.s_max[name])
        sys_res = math.fsum(staged[n] - self.s[n] for n in self.s) - dt_s * (ext_in - ext_out - math.fsum(loss.values()))
        scale = max(1.0, math.fsum(self.s_max.values()))
        r_sys = g.normalized_residual(sys_res, g.TOL_STOCK, scale)
        red = sorted(n for n, rec in records.items() if rec["red"])
        accepted = not red and r_sys <= 1.0
        if accepted:
            self.s = staged
        return {"accepted": accepted, "red_stocks": red, "records": records, "system_residual": sys_res,
                "r_system": r_sys, "state": dict(self.s)}


class CompartmentLedger:
    """Compartments N[(cell, compartment)] (real numbers, no rounding) moved only by debit-credit transfers; births B and
    boundary migration M are declared sources.  A transfer that would drive a compartment negative rejects the whole step
    (no silent max(0, .))."""

    def __init__(self, n: Mapping[tuple[str, str], float]) -> None:
        if any(v < 0 or not math.isfinite(v) for v in n.values()):
            raise ValueError("counts must be finite and >= 0")
        self.n = {k: float(v) for k, v in n.items()}
        self.n_p: dict[str, float] = {}
        for (cell, _c), v in self.n.items():
            self.n_p[cell] = self.n_p.get(cell, 0.0) + v
        self.last: dict[str, float] = {"total_change": 0.0, "bm": 0.0, "dt": 1.0}

    def step(self, dt_s: float, transfers: Iterable[tuple[tuple[str, str], tuple[str, str], float]] = (),
             births: Mapping[tuple[str, str], float] | None = None,
             migration: Mapping[tuple[str, str], float] | None = None) -> dict[str, Any]:
        births, migration = dict(births or {}), dict(migration or {})
        new = dict(self.n)
        new_p = dict(self.n_p)
        for src, dst, rate in transfers:
            if src not in new or dst not in new or rate < 0:
                raise ValueError("transfers need known compartments and rate >= 0")
            amount = dt_s * rate
            new[src] -= amount
            new[dst] += amount
            if src[0] != dst[0]:  # cell population follows the cross-cell transfer
                new_p[src[0]] -= amount
                new_p[dst[0]] += amount
        for src_map in (births, migration):
            for key, rate in src_map.items():
                new[key] += dt_s * rate
                new_p[key[0]] += dt_s * rate
        negative = sorted(k for k, v in new.items() if v < 0)
        if negative:
            return {"accepted": False, "negative": negative, "state": dict(self.n)}
        bm = math.fsum(births.values()) + math.fsum(migration.values())
        self.last = {"total_change": math.fsum(new.values()) - math.fsum(self.n.values()), "bm": bm, "dt": dt_s}
        self.n, self.n_p = new, new_p
        return {"accepted": True, "negative": [], "state": dict(self.n)}

    def check(self) -> dict[str, Any]:
        sums: dict[str, float] = {}
        for (cell, _c), v in self.n.items():
            sums[cell] = sums.get(cell, 0.0) + v
        return g.inv17_compartments([(cell, sums[cell], self.n_p[cell]) for cell in sorted(sums)],
                                    total_change=self.last["total_change"], births_plus_migration=self.last["bm"],
                                    dt_s=self.last["dt"])


class EvacuationLedger:
    """N_origin + N_transit + N_shelter + N_safe = N_ordered (INV-17(c)); N_ordered grows only through ``order``; people on
    an edge count in transit.  Every move debits one compartment and credits another; over-drawing is rejected."""

    COMPARTMENTS = ("origin", "transit", "shelter", "safe")

    def __init__(self) -> None:
        self.c = dict.fromkeys(self.COMPARTMENTS, 0.0)
        self.ordered = 0.0

    def order(self, n: float) -> None:
        if n < 0:
            raise ValueError("an evacuation order cannot be negative")
        self.c["origin"] += n
        self.ordered += n

    def move(self, src: str, dst: str, n: float) -> None:
        if src not in self.c or dst not in self.c or src == dst or n < 0:
            raise ValueError("invalid move")
        if n > self.c[src] + 1e-12 * max(1.0, self.ordered):
            raise ValueError(f"cannot move {n} out of {src} (holds {self.c[src]})")
        self.c[src] -= n
        self.c[dst] += n

    def check(self) -> dict[str, Any]:
        return g.inv17_compartments(evacuation=dict(self.c, ordered=self.ordered))


def activity_flag(d: float, d_fail: float = 0.5) -> bool:
    """f_a = F(d_a): a function of the damage state alone (INV-18).  d_fail is a model constant (U)."""
    return d < d_fail


class DamageLedger:
    """Cumulative damage d_a = F_a(max intensity so far) (non-decreasing) with explicit repair events
    ``{asset: new_damage}``.  Nothing is clipped: out-of-range values are reported by INV-18 / INV-09, not repaired."""

    def __init__(self, assets: Mapping[str, tuple[float, float]], d0: Mapping[str, float] | None = None) -> None:
        self.theta_beta = {k: (float(v[0]), float(v[1])) for k, v in assets.items()}
        self.names = sorted(self.theta_beta)
        self.d = {k: float((d0 or {}).get(k, 0.0)) for k in self.names}

    def update(self, intensity: Mapping[str, float], repairs: Mapping[str, float] | None = None) -> dict[str, Any]:
        repairs = dict(repairs or {})
        before = [self.d[k] for k in self.names]
        after = []
        for k in self.names:
            if k in repairs:
                after.append(float(repairs[k]))
            else:
                theta, beta = self.theta_beta[k]
                after.append(max(self.d[k], g.lognormal_fragility(float(intensity.get(k, 0.0)), theta, beta)))
        rec = g.inv18_service_damage([1.0] * len(self.names), before, after,
                                     repairs=[i for i, k in enumerate(self.names) if k in repairs])
        self.d = dict(zip(self.names, after))
        return rec


# =============================================================================================================
# INV-19 / INV-20: load-time gate, run-time lag-label check, atomic scenario-event guard
# =============================================================================================================
def load_check(a_star: Sequence[Sequence[float]], slots: Mapping[str, float], edges: Iterable[tuple[str, str, int]], *,
               q: Sequence[float] = (), rho_max: float = g.RHO_MAX_IO) -> dict[str, Any]:
    """Static check at scenario load (13.8.1): INV-19 and INV-20.  ``starts_run`` False means the run does not start
    (E-SIM-010); there is no rollback.  The message names the violating coefficient or the SCCs and back-slot edges."""
    edges = list(edges)
    r19 = g.inv19_io_stability(a_star, q, rho_max=rho_max)
    r20 = g.inv20_same_step_graph(slots, edges)
    gate = g.evaluate_gate([r19, r20])
    problems: list[str] = []
    if not r19["starts_run"]:
        problems.append(f"INV-19: rho(A*) = {r19['rho']:.6g} > rho_max = {rho_max:g}"
                        + (f"; negative entries {r19['negative_entries']}" if r19["negative_entries"] else ""))
    if not r20["starts_run"]:
        problems.append(f"INV-20: back-slot edges {r20['back_edges']}; same-step SCCs {r20['sccs']}; unresolved {r20['remaining']}")
    return {"starts_run": r19["starts_run"] and r20["starts_run"], "records": [r19, r20], "gate": gate,
            "code": None if not problems else "E-SIM-010", "message": " | ".join(problems) or "ok"}


def check_cross_read(reader: str, writer: str, slots: Mapping[str, float], *, lag: int, step: int,
                     reads_step: int | None = None) -> dict[str, Any]:
    """Run-time label check at a cross-module read (13.8.1 / INV-20 (ii)): ``reader`` reads ``writer``.  If
    slot(writer) < slot(reader) the staged value of step k is legal; otherwise the read must declare lag = 1 and take the
    value committed at step k - 1.  A wrong label is fatal (E-SIM-010)."""
    if reader not in slots or writer not in slots or lag not in (0, 1):
        raise ValueError("unknown module or lag not in {0, 1}")
    if slots[writer] < slots[reader]:
        ok = lag == 0 or reads_step in (None, step - 1)
    else:
        ok = lag == 1 and (reads_step is None or reads_step == step - 1)
    return g._record("INV-20", 0.0 if ok else math.inf, None if ok else "E-SIM-010", reader=reader, writer=writer,
                     lag=lag, reads_step=reads_step, step=step, fatal=not ok)


class ConfigGuard:
    """Atomic guard for scenario events that change A* or the dependency graph during a run (13.8.1): the proposed
    configuration is checked with ``load_check``; if red the event is rejected and the running configuration is untouched."""

    def __init__(self, a_star: Sequence[Sequence[float]], slots: Mapping[str, float], edges: Iterable[tuple[str, str, int]],
                 *, rho_max: float = g.RHO_MAX_IO) -> None:
        self.rho_max = rho_max
        self.slots = dict(slots)
        report = load_check(a_star, slots, edges, rho_max=rho_max)
        if not report["starts_run"]:
            raise ValueError(f"E-SIM-010: initial configuration refused: {report['message']}")
        self.a_star = [list(map(float, row)) for row in a_star]
        self.edges = [(u, v, int(lag)) for u, v, lag in edges]
        self.version = 0

    def propose(self, *, a_star: Sequence[Sequence[float]] | None = None,
                edges: Iterable[tuple[str, str, int]] | None = None) -> dict[str, Any]:
        new_a = self.a_star if a_star is None else [list(map(float, row)) for row in a_star]
        new_e = self.edges if edges is None else [(u, v, int(lag)) for u, v, lag in edges]
        report = load_check(new_a, self.slots, new_e, rho_max=self.rho_max)
        if report["starts_run"]:
            self.a_star, self.edges = new_a, new_e
            self.version += 1
        return dict(report, accepted=report["starts_run"], version=self.version)


# =============================================================================================================
# 13.8.4 offender attribution and the INV-15 R1 refinement schedule
# =============================================================================================================
def attribute_offender(inv: str, record: Mapping[str, Any] | None = None, *, stock_kind: str | None = None,
                       residual_by_module: Mapping[str, float] | None = None, slots: Mapping[str, float] | None = None,
                       phi_owner: str | None = None,
                       stock_owner: Mapping[str, str] | None = None) -> dict[str, Any]:
    """Module that must be blamed and what R1 may do (13.8.4).  INV-16/17/18 are bookkeeping/logic errors: not refinable.
    INV-19/20 belong to the loader (no rollback)."""
    if inv == "INV-15":
        return {"module": "MOD-WTR", "refinable": True, "rollback": True, "r1": "tol_conv x 0.1 and halve the tank step",
                "max_r1": R1_MAX_ATTEMPTS_INV15}
    if inv == "INV-16":
        owners = dict(STOCK_OWNER_DEFAULT, **(stock_owner or {}))
        if stock_kind not in owners:
            raise ValueError(f"unknown stock kind {stock_kind!r}; expected one of {sorted(owners)}")
        return {"module": owners[stock_kind], "refinable": False, "rollback": True, "r1": None}
    if inv == "INV-17":
        if not residual_by_module or slots is None:
            raise ValueError("INV-17 attribution needs residual_by_module and slots")
        unknown = sorted(m for m in residual_by_module if m not in COMPARTMENT_OWNERS)
        if unknown:
            raise ValueError(f"INV-17 owners are {COMPARTMENT_OWNERS}; got {unknown}")
        top = max(residual_by_module.values())
        tied = sorted((m for m, r in residual_by_module.items() if r == top), key=lambda m: (slots[m], m))
        return {"module": tied[0], "refinable": False, "rollback": True, "r1": None, "tied": tied}
    if inv == "INV-18":
        healing = bool(record and record.get("self_healing"))
        if healing:
            return {"module": "MOD-VUL", "refinable": False, "rollback": True, "r1": None, "reason": "damage decreased"}
        if phi_owner is None:
            raise ValueError("a bounds violation of phi is blamed on the module that owns phi: pass phi_owner")
        return {"module": phi_owner, "refinable": False, "rollback": True, "r1": None, "reason": "phi out of [0, 1]"}
    if inv in ("INV-19", "INV-20"):
        return {"module": "config-loader", "refinable": False, "rollback": False, "r1": None}
    raise ValueError(f"no sector-pack attribution rule for {inv!r}")


def inv15_refinement(attempt: int, tol_conv0: float, tank_dt0_s: float) -> dict[str, Any]:
    """R1 refinement of INV-15 (13.8.4), attempt = 1, 2, 3: convergence tolerance x 0.1 and the tank update step halved
    each time (tol_0 * 0.1^attempt, dt_0 / 2^attempt).  After 3 attempts the fault is a logic error: R2, then E-SIM-003."""
    if attempt < 1 or tol_conv0 <= 0 or tank_dt0_s <= 0:
        raise ValueError("attempt >= 1, tol > 0 and dt > 0 required")
    if attempt > R1_MAX_ATTEMPTS_INV15:
        return {"attempt": attempt, "logic_error": True, "next": "R2 then E-SIM-003"}
    return {"attempt": attempt, "logic_error": False, "tol_conv": tol_conv0 * 0.1**attempt,
            "tank_dt_s": tank_dt0_s / 2**attempt, "tank_substeps": 2**attempt}
