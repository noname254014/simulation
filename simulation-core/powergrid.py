"""MOD-PWR: DC power-flow shift factors (PTDF/LODF) on small networks (§9, simplified).

DC approximation: B_bus theta = P, B' = susceptance matrix (b = 1/x).
Shift factor (PTDF) for injection at bus i, withdrawal at reference:
    PTDF[l, i] = b_l * (X[u,i] - X[v,i])  where X = B_bus^+ (pseudoinverse),
    l = branch u->v.
LODF for outage of branch k on branch l:
    LODF[l,k] = PTDF_l,k_from / (1 - PTDF_k,k_from)  (standard formula).

All synthetic parameters (U) pending grid data (EV-*).
"""

from __future__ import annotations

import math
from typing import Any


def build_B_bus(
    n_bus: int,
    branches: list[tuple[int, int, float]],  # (from, to, reactance x)
    ref: int = 0,
) -> list[list[float]]:
    """DC susceptance matrix B (n x n), reference bus grounded."""
    B = [[0.0] * n_bus for _ in range(n_bus)]
    for u, v, x in branches:
        if x <= 0:
            raise ValueError("reactance must be positive.")
        b = 1.0 / x
        B[u][u] += b
        B[v][v] += b
        B[u][v] -= b
        B[v][u] -= b
    # ground reference bus
    for i in range(n_bus):
        B[ref][i] = 0.0
        B[i][ref] = 0.0
    B[ref][ref] = 1.0
    return B


def _solve_linear(A: list[list[float]], b: list[float]) -> list[float]:
    """Gaussian elimination with partial pivoting."""
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            raise ValueError("singular matrix")
        M[col], M[piv] = M[piv], M[col]
        for r in range(n):
            if r != col and abs(M[r][col]) > 0:
                f = M[r][col] / M[col][col]
                for c in range(col, n + 1):
                    M[r][c] -= f * M[col][c]
    return [M[i][n] / M[i][i] for i in range(n)]


def ptdf(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    ref: int = 0,
) -> dict[str, Any]:
    """PTDF matrix: rows = branches (u->v), cols = buses (excl. ref).

    Returns dict with 'matrix' (list per branch over non-ref buses), 'branches',
    'ref', 'B_inv_nonref' for reuse.
    """
    B = build_B_bus(n_bus, branches, ref)
    nonref = [i for i in range(n_bus) if i != ref]
    # solve B * X = I for non-ref columns
    idx = {bus: k for k, bus in enumerate(nonref)}
    B_sub = [[B[i][j] for j in nonref] for i in nonref]
    X_cols = []
    for j in nonref:
        e = [0.0] * len(nonref)
        e[idx[j]] = 1.0
        X_cols.append(_solve_linear([r[:] for r in B_sub], e))
    # X[bus][k] = sensitivity of theta at bus to injection at nonref[k]
    X = [[0.0] * len(nonref) for _ in range(n_bus)]
    for k, col in enumerate(X_cols):
        for i, bus in enumerate(nonref):
            X[bus][k] = col[i]
    matrix = []
    for u, v, x in branches:
        b = 1.0 / x
        row = [b * (X[u][k] - X[v][k]) for k in range(len(nonref))]
        matrix.append(row)
    return {
        "matrix": matrix,
        "branches": branches,
        "ref": ref,
        "nonref_buses": nonref,
        "note": "PTDF in per-unit power per radian-normalized DC approx; synthetic.",
    }


def lodf(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    ref: int = 0,
) -> list[list[float]]:
    """LODF[l][k] = loading of branch l after outage of branch k."""
    P = ptdf(n_bus, branches, ref)
    nb = len(branches)
    # PTDF of outage branch k w.r.t. its own endpoints = "transfer" across k
    # LODF[l,k] = PTDF_l,(u_k->v_k) / (1 - PTDF_k,(u_k->v_k))
    # PTDF_l for injection at u_k withdrawal at v_k:
    lodf_mat = [[0.0] * nb for _ in range(nb)]
    # build map bus->column index
    col = {bus: i for i, bus in enumerate(P["nonref_buses"])}
    def ptdf_between(l_idx: int, inj: int, wdr: int) -> float:
        u, v, x = branches[l_idx]
        b = 1.0 / x
        def X(bus):
            if bus == ref or bus == inj:
                return 0.0
            # theta difference: theta_inj=1 at inj, theta_wdr=-1? Use PTDF convention:
            return 0.0
        return 0.0
    # Simpler standard formula using branch PTDFs:
    # Let H_l(k) = PTDF of branch l for a transfer from u_k to v_k.
    # Compute via bus PTDF matrix columns: PTDF_l,i = b_l*(X[u,i]-X[v,i]).
    # Transfer u_k->v_k equals injection at u_k and withdrawal at v_k:
    #   H_l(k) = PTDF_l,u_k - PTDF_l,v_k (with ref handling)
    pmat = P["matrix"]
    def ptdf_bus(l: int, bus: int) -> float:
        if bus == ref:
            return 0.0
        return pmat[l][col[bus]]
    for k in range(nb):
        ku, kv, _ = branches[k]
        denom = 1.0 - (ptdf_bus(k, ku) - ptdf_bus(k, kv))
        if abs(denom) < 1e-9:
            for l in range(nb):
                lodf_mat[l][k] = float("inf") if l != k else 0.0
            continue
        for l in range(nb):
            if l == k:
                lodf_mat[l][k] = 0.0
            else:
                num = ptdf_bus(l, ku) - ptdf_bus(l, kv)
                lodf_mat[l][k] = num / denom
    return lodf_mat


def dc_power_flow(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    injections: dict[int, float],  # bus -> MW (positive = generation)
    ref: int = 0,
) -> dict[str, Any]:
    """Solve DC power flow; returns bus angles and branch flows."""
    B = build_B_bus(n_bus, branches, ref)
    nonref = [i for i in range(n_bus) if i != ref]
    idx = {bus: k for k, bus in enumerate(nonref)}
    B_sub = [[B[i][j] for j in nonref] for i in nonref]
    P_vec = [injections.get(bus, 0.0) for bus in nonref]
    theta_nonref = _solve_linear([r[:] for r in B_sub], P_vec)
    theta = [0.0] * n_bus
    for bus, k in idx.items():
        theta[bus] = theta_nonref[k]
    flows = []
    for u, v, x in branches:
        flows.append((theta[u] - theta[v]) / x)
    return {
        "theta": theta,
        "branch_flows": flows,
        "branch_names": [(u, v) for u, v, _ in branches],
        "note": "DC approx; flows in per-unit-consistent MW if x in consistent units.",
    }


def economic_dispatch(
    demand_mw: float,
    generators: list[dict],
) -> dict:
    """Merit-order economic dispatch ignoring network constraints (§9-lite).

    generators: [{"id", "pmin_mw", "pmax_mw", "cost_per_mwh"}].
    Linear costs + single bus => greedy merit order is optimal for the
    convex relaxation.  Every listed unit is committed (spec §9.5: P_min <= P <= P_max with
    sum P = D): each runs at least at ``pmin_mw`` and the remainder is filled in merit order.
    ``p_mw`` is the unit's total output.  ``unserved_mw`` is demand above sum(pmax);
    ``excess_min_generation_mw`` is sum(pmin) above the demand (then ``feasible`` is False).
    Returns dispatch and total cost.
    """
    if demand_mw < 0:
        raise ValueError("demand must be >= 0")
    ordered = sorted(generators, key=lambda g: g["cost_per_mwh"])
    for g in ordered:
        if g["pmin_mw"] < 0 or g["pmax_mw"] < g["pmin_mw"]:
            raise ValueError("Require 0 <= pmin <= pmax for every generator.")
    min_total = math.fsum(g["pmin_mw"] for g in ordered)
    remaining = demand_mw - min_total
    dispatch = []
    total_cost = 0.0
    for g in ordered:
        headroom = g["pmax_mw"] - g["pmin_mw"]
        extra = min(headroom, max(0.0, remaining))
        p = g["pmin_mw"] + extra
        dispatch.append(
            {
                "id": g["id"],
                "p_mw": p,
                "cost_per_mwh": g["cost_per_mwh"],
                "marginal": remaining > 0 and extra >= headroom - 1e-9,
            }
        )
        total_cost += p * g["cost_per_mwh"]
        remaining -= extra
    unserved = max(0.0, remaining)
    excess_min = max(0.0, -remaining) if remaining < 0 else 0.0
    return {
        "dispatch": dispatch,
        "unserved_mw": unserved,
        "excess_min_generation_mw": excess_min,
        "total_cost": total_cost,
        "feasible": unserved <= 1e-9 and excess_min <= 1e-9,
        "note": "Single-bus merit order; ignores losses/constraints/transmission. U.",
    }


def battery_arbitrage(
    prices: list[float],
    capacity_mwh: float,
    power_mw: float,
    eta_charge: float = 0.9,
    eta_discharge: float = 0.9,
    soc0: float = 0.5,
) -> dict:
    """Greedy battery arbitrage: charge at local minima, discharge at maxima.

    prices: $/MWh per hour. Simplified threshold policy (no optimization).
    U/synthetic.
    """
    if not prices:
        raise ValueError("prices required")
    if not (0 < eta_charge <= 1 and 0 < eta_discharge <= 1):
        raise ValueError("efficiencies in (0,1]")
    soc = soc0 * capacity_mwh
    actions = []
    for t, p in enumerate(prices):
        # look ahead one step for simple threshold
        nxt = prices[t + 1] if t + 1 < len(prices) else p
        if soc < capacity_mwh - 1e-9 and p <= nxt * eta_charge * eta_discharge:
            e = min(power_mw, (capacity_mwh - soc) / eta_charge)
            soc += e * eta_charge
            actions.append({"t": t, "action": "charge", "mw": e, "price": p})
        elif soc > 1e-9 and p >= nxt / (eta_charge * eta_discharge):
            e = min(power_mw, soc * eta_discharge)
            soc -= e / eta_discharge
            actions.append({"t": t, "action": "discharge", "mw": e, "price": p})
        else:
            actions.append({"t": t, "action": "idle", "mw": 0.0, "price": p})
    revenue = sum(
        a["mw"] * a["price"] * (1 if a["action"] == "discharge" else -1 / (eta_charge * eta_discharge) if a["action"] == "charge" else 0)
        for a in actions
    )
    return {
        "actions": actions,
        "final_soc_mwh": soc,
        "approx_net_revenue": revenue,
        "note": "Greedy one-step-lookahead arbitrage; not optimal dispatch. U.",
    }


# ---------------------------------------------------------------------------
# Batch-6 additions (spec section 9): wind/PV inputs, N-1 screening, LP-OPF.
# ---------------------------------------------------------------------------


def wind_power_fraction(
    v: float,
    v_ci: float = 3.0,
    v_r: float = 12.0,
    v_co: float = 25.0,
    pr_mw: float = 1.0,
) -> dict[str, Any]:
    """Wind turbine power curve (spec 9.4, T).

    P/Pr = (v^3 - v_ci^3)/(v_r^3 - v_ci^3) for v_ci <= v < v_r;
    = 1 for v_r <= v < v_co; = 0 outside.
    Golden: v=8 -> ~0.2851, v=12 -> 1, v=25 -> 0.
    """
    if v < v_ci or v >= v_co:
        frac = 0.0
    elif v < v_r:
        frac = (v**3 - v_ci**3) / (v_r**3 - v_ci**3)
    else:
        frac = 1.0
    return {
        "v_mps": v,
        "fraction": frac,
        "power_mw": frac * pr_mw,
        "cut_in_mps": v_ci,
        "rated_mps": v_r,
        "cut_out_mps": v_co,
        "note": "Standard cubic wind curve; parameters synthetic/U.",
    }


def pv_power_kw(
    irradiance_wm2: float,
    area_m2: float,
    eta: float = 0.20,
    temp_c: float = 25.0,
    gamma: float = -0.004,
) -> dict[str, Any]:
    """PV array output (spec 9.4, T): P = eta*A*G*(1 - gamma*(Tc-25)).

    gamma < 0 is the temperature coefficient. Returns kW and W.
    """
    power_w = eta * area_m2 * max(0.0, irradiance_wm2) * (1.0 - gamma * (temp_c - 25.0))
    return {
        "power_kw": power_w / 1000.0,
        "power_w": power_w,
        "irradiance_wm2": irradiance_wm2,
        "temp_c": temp_c,
        "note": "No DC-AC losses or shading; parameters synthetic/U.",
    }


def n1_security(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    injections: dict[int, float],
    ratings_mw: list[float],
    ref: int = 0,
) -> dict[str, Any]:
    """N-1 security screening via LODF (spec 9.3, T).

    For each outage k, predicted post-contingency flow
    f_l' = f_l + LODF[l,k]*f_k. Violation when |f_l'| > rating_l.
    O(m^2) after one PTDF factorization. Returns violations and safe flag.
    """
    base = dc_power_flow(n_bus, branches, injections, ref)
    flows = base["branch_flows"]
    L = lodf(n_bus, branches, ref)
    nb = len(branches)
    violations = []
    for k in range(nb):
        bridge = any(
            math.isinf(L[l][k]) for l in range(nb) if l != k
        )
        if bridge:
            violations.append(
                {
                    "outage": k,
                    "branch": branches[k],
                    "type": "bridge_island",
                    "note": "LODF undefined (bridge outage splits islands).",
                }
            )
            continue
        fk = flows[k]
        for l in range(nb):
            if l == k:
                continue
            fp = flows[l] + L[l][k] * fk
            if abs(fp) > ratings_mw[l] + 1e-9:
                violations.append(
                    {
                        "outage": k,
                        "outage_branch": branches[k],
                        "overloaded": l,
                        "overloaded_branch": branches[l],
                        "flow_after_mw": fp,
                        "rating_mw": ratings_mw[l],
                    }
                )
    return {
        "base_flows_mw": flows,
        "n_violations": len(violations),
        "violations": violations,
        "n1_secure": len(violations) == 0,
        "note": "LODF linear screening on DC flows; not AC security. U.",
    }


def dc_opf_lp(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    generators: list[dict],
    loads: dict[int, float],
    ratings_mw: list[float],
    ref: int = 0,
) -> dict[str, Any]:
    """DC-OPF approximated as LP via scipy HiGHS (spec 9.5, reduced).

    Minimize sum c_g * P_g (linear costs; callers linearize quadratic costs)
    subject to:
      - sum_g P_g = total load
      - pmin <= P_g <= pmax
      - |PTDF_l . (P_g - P_d)| <= rating_l for every branch l

    Branch flows are linear in bus injections via PTDF, so this is an exact
    LP for linear costs -- NOT the full convex QP of quadratic costs.
    Generators on the reference bus are unsupported in this reduced version.
    """
    try:
        from scipy.optimize import linprog
    except ImportError:  # pragma: no cover
        return {"status": "unavailable", "note": "scipy not installed."}

    P = ptdf(n_bus, branches, ref)
    nonref = P["nonref_buses"]
    pmat = P["matrix"]  # [branch][column over nonref buses]
    ng = len(generators)
    gen_buses = [int(g["bus"]) for g in generators]
    load_total = sum(loads.values())

    if any(b == ref for b in gen_buses):
        return {
            "status": "unsupported",
            "note": "Generators on the reference bus are not supported in this reduced LP-OPF.",
        }

    c = [float(g.get("cost_per_mwh", g.get("a", 0.0) * 2.0 + g.get("b", 0.0))) for g in generators]
    A_eq = [[1.0] * ng]
    b_eq = [load_total]
    bounds = [(float(g.get("pmin_mw", 0.0)), float(g.get("pmax_mw", 1e9))) for g in generators]

    idx = {bus: k for k, bus in enumerate(nonref)}
    A_ub_rows: list[list[float]] = []
    b_ub: list[float] = []
    for l in range(len(branches)):
        row = [pmat[l][idx[b]] for b in gen_buses]
        # flow_l = sum_g pmat[l,bus_g]*P_g - sum_b pmat[l,b]*load_b
        const = -sum(pmat[l][idx[b]] * loads.get(b, 0.0) for b in nonref)
        A_ub_rows.append(row[:])
        b_ub.append(ratings_mw[l] - const)
        A_ub_rows.append([-v for v in row])
        b_ub.append(ratings_mw[l] + const)

    res = linprog(c, A_ub=A_ub_rows, b_ub=b_ub, A_eq=A_eq, b_eq=b_eq,
                  bounds=bounds, method="highs")
    if res.status != 0:
        return {"status": res.message, "note": "LP-OPF infeasible or unbounded."}
    dispatch = {generators[i].get("id", i): float(res.x[i]) for i in range(ng)}
    return {
        "status": "optimal",
        "dispatch_mw": dispatch,
        "objective": float(res.fun),
        "method": "scipy.optimize.linprog (HiGHS); linear costs + PTDF line limits",
        "note": "DC-OPF LP approximation; quadratic costs must be linearized by caller. U.",
    }


# ---------------------------------------------------------------------------
# DOC-02 §8.4-§8.5, §9.5-§9.7 completion: islands, Motter-Lai line cascade on DC flows,
# propagation index R_c, quadratic economic dispatch (KKT), Thevenin battery, Peukert.
# ---------------------------------------------------------------------------
_FLOW_TOL = 1.0e-9


def _bus_islands(n_bus: int, branches: list[tuple[int, int, float]], active: list[bool]) -> list[list[int]]:
    """Connected components (islands) of the active network; each sorted, ordered by smallest bus."""
    parent = list(range(n_bus))

    def find(a: int) -> int:
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for (u, v, _), on in zip(branches, active):
        if on:
            ru, rv = find(u), find(v)
            if ru != rv:
                parent[max(ru, rv)] = min(ru, rv)
    groups: dict[int, list[int]] = {}
    for bus in range(n_bus):
        groups.setdefault(find(bus), []).append(bus)
    return sorted(groups.values(), key=lambda g: g[0])


def dc_flows_islanded(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    generation: list[float],
    load: list[float],
    active: list[bool] | None = None,
) -> dict[str, Any]:
    """DC flows after splitting into islands and balancing each one (§8.4, §9.7).

    Per island: if generation > load the generators are scaled by load/generation; if load >
    generation the loads are shed proportionally by generation/load (INV-01: net injection of every
    island is zero after balancing).  One slack (smallest bus id) per island.  Flows of inactive
    branches are 0.
    """
    if n_bus < 1 or len(generation) != n_bus or len(load) != n_bus:
        raise ValueError("generation and load need one entry per bus.")
    if any(g < 0 for g in generation) or any(d < 0 for d in load):
        raise ValueError("generation and load must be non-negative.")
    for u, v, x in branches:
        if not (0 <= u < n_bus and 0 <= v < n_bus) or u == v:
            raise ValueError("branch endpoints must be distinct valid buses.")
        if x <= 0:
            raise ValueError("reactance must be positive.")
    on = [True] * len(branches) if active is None else list(active)
    if len(on) != len(branches):
        raise ValueError("active needs one flag per branch.")
    islands = _bus_islands(n_bus, branches, on)
    gen_after, load_after = list(generation), list(load)
    for isl in islands:
        g_sum = math.fsum(generation[b] for b in isl)
        d_sum = math.fsum(load[b] for b in isl)
        if g_sum > d_sum:
            for b in isl:
                gen_after[b] = generation[b] * (d_sum / g_sum)
        elif d_sum > g_sum:
            for b in isl:
                load_after[b] = load[b] * (g_sum / d_sum)
    theta = [0.0] * n_bus
    for isl in islands:
        if len(isl) < 2:
            continue
        slack = isl[0]
        free = isl[1:]
        pos = {b: i for i, b in enumerate(free)}
        a = [[0.0] * len(free) for _ in free]
        for (u, v, x), flag in zip(branches, on):
            if not flag or u not in isl:
                continue
            b = 1.0 / x
            for p, q in ((u, u), (v, v)):
                if p in pos:
                    a[pos[p]][pos[q]] += b
            if u in pos and v in pos:
                a[pos[u]][pos[v]] -= b
                a[pos[v]][pos[u]] -= b
        rhs = [gen_after[b] - load_after[b] for b in free]
        sol = _solve_linear(a, rhs)
        theta[slack] = 0.0
        for b, val in zip(free, sol):
            theta[b] = val
    flows = [(theta[u] - theta[v]) / x if flag else 0.0 for (u, v, x), flag in zip(branches, on)]
    return {
        "theta": theta,
        "branch_flows": flows,
        "islands": islands,
        "generation_after": gen_after,
        "load_after": load_after,
        "served_load": math.fsum(load_after),
    }


def cascade_dc(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    generation: list[float],
    load: list[float],
    alpha: float,
    *,
    init_trips: tuple[int, ...] = (),
    mode: str = "worst_first",
    ratings: list[float] | None = None,
) -> dict[str, Any]:
    """Motter-Lai overload cascade on DC power flow (§8.4, CASCADE procedure).

    Capacity C_l = (1 + alpha) |f_l(0)| from the intact network (or ``ratings``).  Each round the
    network is split into islands, balanced, re-solved; lines with |f_l| > C_l are removed:
    ``worst_first`` removes only argmax |f|/C (tie: smallest line id, INV-13), ``simultaneous``
    removes every overloaded line (pessimistic envelope).  Line ids are indices into ``branches``.
    """
    if alpha < 0 or not math.isfinite(alpha):
        raise ValueError("alpha must be finite and >= 0.")
    if mode not in ("worst_first", "simultaneous"):
        raise ValueError("mode must be 'worst_first' or 'simultaneous'.")
    m = len(branches)
    if any(not (0 <= k < m) for k in init_trips) or len(set(init_trips)) != len(init_trips):
        raise ValueError("init_trips must be distinct valid line indices.")
    base = dc_flows_islanded(n_bus, branches, generation, load)
    if ratings is None:
        cap = [(1.0 + alpha) * abs(f) for f in base["branch_flows"]]
    else:
        if len(ratings) != m or any(r < 0 for r in ratings):
            raise ValueError("ratings needs one non-negative value per line.")
        cap = [float(r) for r in ratings]
    active = [True] * m
    for k in init_trips:
        active[k] = False
    tripped = list(init_trips)
    per_round: list[list[int]] = []
    total_load = math.fsum(load)
    state = dc_flows_islanded(n_bus, branches, generation, load, active)
    while True:
        over = [
            l for l in range(m)
            if active[l] and abs(state["branch_flows"][l]) > cap[l] + _FLOW_TOL * max(1.0, cap[l])
        ]
        if not over:
            break
        if mode == "worst_first":
            def ratio(l: int) -> float:
                return math.inf if cap[l] == 0.0 else abs(state["branch_flows"][l]) / cap[l]

            over = [min(over, key=lambda l: (-ratio(l), l))]
        for l in over:
            active[l] = False
        tripped.extend(over)
        per_round.append(sorted(over))
        state = dc_flows_islanded(n_bus, branches, generation, load, active)
    return {
        "tripped_lines": tripped,
        "rounds": len(per_round),
        "per_round": per_round,
        "cascade_size": len(tripped),
        "served_fraction": (state["served_load"] / total_load) if total_load > 0 else 1.0,
        "final_flows": state["branch_flows"],
        "capacities": cap,
        "islands": state["islands"],
        "mode": mode,
        "alpha": alpha,
    }


def cascade_propagation_index(
    n_bus: int,
    branches: list[tuple[int, int, float]],
    generation: list[float],
    load: list[float],
    alpha: float,
) -> dict[str, Any]:
    """Spectral radius R_c of the next-generation matrix M_lk = 1[|f_l'(k out)| > C_l] (§8.5).

    f' is the exact DC re-solve with line k removed (equals f_l + LODF_lk f_k for non-bridge lines;
    islands are balanced as in §8.4).  R_c > 1 flags a vulnerable network (screening index only).
    """
    import numpy as np

    m = len(branches)
    base = dc_flows_islanded(n_bus, branches, generation, load)
    cap = [(1.0 + alpha) * abs(f) for f in base["branch_flows"]]
    mat = [[0 for _ in range(m)] for _ in range(m)]
    for k in range(m):
        active = [i != k for i in range(m)]
        flows = dc_flows_islanded(n_bus, branches, generation, load, active)["branch_flows"]
        for l in range(m):
            if l != k and abs(flows[l]) > cap[l] + _FLOW_TOL * max(1.0, cap[l]):
                mat[l][k] = 1
    children = [sum(mat[l][k] for l in range(m)) for k in range(m)]
    radius = float(max(abs(np.linalg.eigvals(np.array(mat, dtype=float))))) if m else 0.0
    return {"matrix": mat, "children_per_line": children, "R_c": radius, "alpha": alpha}


def economic_dispatch_quadratic(
    demand_mw: float,
    generators: list[dict],
    *,
    tol: float = 1.0e-12,
) -> dict[str, Any]:
    """Convex economic dispatch with c_g(P) = a P^2 + b P, P_min <= P <= P_max (§9.5, KKT).

    P_g(lambda) = clip((lambda - b)/(2a), P_min, P_max); lambda is found by bisection so that
    sum P_g = D.  generators: [{"id", "a", "b", "pmin_mw", "pmax_mw"}] with a > 0.
    """
    if not generators:
        raise ValueError("generators must be non-empty.")
    for g in generators:
        if g["a"] <= 0 or g["pmin_mw"] < 0 or g["pmax_mw"] < g["pmin_mw"]:
            raise ValueError("Require a > 0 and 0 <= pmin <= pmax for every generator.")
    p_lo = math.fsum(g["pmin_mw"] for g in generators)
    p_hi = math.fsum(g["pmax_mw"] for g in generators)
    if demand_mw < p_lo - 1e-9 or demand_mw > p_hi + 1e-9:
        raise ValueError(f"demand {demand_mw} MW outside [{p_lo}, {p_hi}] MW of the committed units.")

    def output(g: dict, lam: float) -> float:
        return min(g["pmax_mw"], max(g["pmin_mw"], (lam - g["b"]) / (2.0 * g["a"])))

    lo = min(g["b"] + 2.0 * g["a"] * g["pmin_mw"] for g in generators) - 1.0
    hi = max(g["b"] + 2.0 * g["a"] * g["pmax_mw"] for g in generators) + 1.0
    lam = 0.5 * (lo + hi)
    for _ in range(300):
        lam = 0.5 * (lo + hi)
        total = math.fsum(output(g, lam) for g in generators)
        if abs(total - demand_mw) <= tol * max(1.0, demand_mw):
            break
        if total < demand_mw:
            lo = lam
        else:
            hi = lam
    rows = []
    for g in generators:
        p = output(g, lam)
        rows.append({
            "id": g.get("id"),
            "p_mw": p,
            "at_bound": "min" if p <= g["pmin_mw"] else "max" if p >= g["pmax_mw"] else None,
        })
    cost = math.fsum(g["a"] * r["p_mw"] ** 2 + g["b"] * r["p_mw"] for g, r in zip(generators, rows))
    return {"lambda": lam, "dispatch": rows, "total_mw": math.fsum(r["p_mw"] for r in rows), "total_cost": cost}


def thevenin_step(
    soc: float,
    v1_v: float,
    current_a: float,
    dt_s: float,
    *,
    q_nom_ah: float,
    r0_ohm: float,
    r1_ohm: float,
    c1_f: float,
    eta_charge: float = 1.0,
    soc_min: float = 0.0,
    soc_max: float = 1.0,
    i_max_a: float | None = None,
    ocv_table: list[tuple[float, float]] | None = None,
) -> dict[str, Any]:
    """One step of the single-RC Thevenin battery model (§9.6); I > 0 discharges.

    SoC' = SoC - eta I dt / (3600 Qn)   (eta = 1 discharging, eta_c charging),
    V1'  = V1 e^{-dt/tau} + I R1 (1 - e^{-dt/tau}),   tau = R1 C1  (exact exponential update),
    V_term = OCV(SoC) - I R0 - V1.
    The requested current is limited to the power limit ``i_max_a`` and to what keeps
    SoC_min <= SoC <= SoC_max; ``limited`` reports when that happened (never silent).
    """
    if q_nom_ah <= 0 or r0_ohm < 0 or r1_ohm <= 0 or c1_f <= 0 or dt_s <= 0:
        raise ValueError("Require Qn, R1, C1, dt > 0 and R0 >= 0.")
    if not 0.0 < eta_charge <= 1.0 or not 0.0 <= soc_min < soc_max <= 1.0:
        raise ValueError("Require 0 < eta_charge <= 1 and 0 <= soc_min < soc_max <= 1.")
    if not soc_min - 1e-12 <= soc <= soc_max + 1e-12:
        raise ValueError("initial SoC outside [soc_min, soc_max].")
    current = float(current_a)
    if i_max_a is not None:
        current = max(-i_max_a, min(i_max_a, current))
    scale = dt_s / (3600.0 * q_nom_ah)
    if current > 0:
        current = min(current, (soc - soc_min) / scale)
    elif current < 0:
        current = max(current, -(soc_max - soc) / (eta_charge * scale))
    eta = 1.0 if current >= 0 else eta_charge
    soc_next = soc - eta * current * scale
    soc_next = min(soc_max, max(soc_min, soc_next))  # only removes round-off at the bound
    decay = math.exp(-dt_s / (r1_ohm * c1_f))
    v1_next = v1_v * decay + current * r1_ohm * (1.0 - decay)
    v_term = None
    if ocv_table:
        pts = sorted(ocv_table)
        if soc_next <= pts[0][0]:
            ocv = pts[0][1]
        elif soc_next >= pts[-1][0]:
            ocv = pts[-1][1]
        else:
            ocv = pts[-1][1]
            for (s0, e0), (s1, e1) in zip(pts, pts[1:]):
                if s0 <= soc_next <= s1:
                    ocv = e0 + (e1 - e0) * (soc_next - s0) / (s1 - s0)
                    break
        v_term = ocv - current * r0_ohm - v1_next
    return {
        "soc": soc_next,
        "v1_v": v1_next,
        "current_applied_a": current,
        "limited": abs(current - current_a) > 1e-12,
        "voltage_drop_v": current * r0_ohm + v1_next,
        "v_terminal_v": v_term,
    }


def peukert_capacity_ratio(current_a: float, c_nom_ah: float, rated_hours: float, k: float) -> float:
    """C_eff / C_n = (I / I_ref)^(1 - k),  I_ref = C_n / H  (§9.6, T)."""
    if current_a <= 0 or c_nom_ah <= 0 or rated_hours <= 0 or k < 1.0:
        raise ValueError("Require I, Cn, H > 0 and k >= 1.")
    return (current_a / (c_nom_ah / rated_hours)) ** (1.0 - k)


def peukert_runtime_h(current_a: float, c_nom_ah: float, rated_hours: float, k: float) -> float:
    """Run time at constant current: t = C_eff / I [h]."""
    return peukert_capacity_ratio(current_a, c_nom_ah, rated_hours, k) * c_nom_ah / current_a
