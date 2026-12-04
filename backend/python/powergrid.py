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
    convex relaxation. Returns dispatch and total cost.
    """
    if demand_mw < 0:
        raise ValueError("demand must be >= 0")
    ordered = sorted(generators, key=lambda g: g["cost_per_mwh"])
    dispatch = []
    remaining = demand_mw
    total_cost = 0.0
    for g in ordered:
        cap = max(0.0, g["pmax_mw"] - g["pmin_mw"])
        p = min(cap, max(0.0, remaining))
        dispatch.append(
            {
                "id": g["id"],
                "p_mw": p,
                "cost_per_mwh": g["cost_per_mwh"],
                "marginal": remaining > 0 and p >= cap - 1e-9,
            }
        )
        total_cost += (p + g["pmin_mw"]) * g["cost_per_mwh"] if p > 0 else 0.0
        remaining -= p
    unserved = max(0.0, remaining)
    return {
        "dispatch": dispatch,
        "unserved_mw": unserved,
        "total_cost": total_cost,
        "feasible": unserved <= 1e-9,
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
# Li-ion battery equivalent-circuit-lite model (spec 9, batch extension).
# OCV-SOC lookup + ohmic internal resistance + C-rate limit + voltage cutoffs.
# Parameters are synthetic/U pending a real cell datasheet.
# ---------------------------------------------------------------------------

# (soc_fraction, ocv_v) lookup for an NMC-like cylindrical cell. Synthetic.
LION_OCV_SOC: tuple[tuple[float, float], ...] = (
    (0.00, 3.00),
    (0.05, 3.40),
    (0.10, 3.52),
    (0.20, 3.63),
    (0.40, 3.72),
    (0.60, 3.78),
    (0.80, 3.88),
    (0.90, 3.98),
    (0.95, 4.10),
    (1.00, 4.20),
)


def liion_ocv_v(soc_frac: float) -> float:
    """Open-circuit voltage via piecewise-linear interpolation on LION_OCV_SOC.

    soc_frac is clamped to [0, 1]. Returns volts.
    """
    soc = min(1.0, max(0.0, float(soc_frac)))
    table = LION_OCV_SOC
    if soc <= table[0][0]:
        return table[0][1]
    if soc >= table[-1][0]:
        return table[-1][1]
    for (s0, v0), (s1, v1) in zip(table, table[1:]):
        if s0 <= soc <= s1:
            if s1 == s0:
                return v0
            return v0 + (v1 - v0) * (soc - s0) / (s1 - s0)
    return table[-1][1]


def liion_battery_simulate(
    current_profile_a: list[float],
    capacity_ah: float,
    r0_ohm: float = 0.05,
    v_min_v: float = 2.5,
    v_max_v: float = 4.25,
    c_rate_max: float = 1.0,
    soc0: float = 1.0,
    dt_h: float = 1.0 / 60.0,
    eta_coulombic: float = 0.999,
) -> dict[str, Any]:
    """Step simulation of a Li-ion cell under a signed current profile.

    current_profile_a: positive = discharge (cell delivers), negative = charge.
    Each entry is the average current over one step of dt_h hours.

    Model (per step):
      I_eff   = clip(I, -c_rate_max*Q, +c_rate_max*Q)
      OCV     = liion_ocv_v(soc)                     [V]
      V_t     = OCV - I_eff*R0   (discharge)  or  OCV - I_eff*R0 (charge, I<0)
      E_step  = V_t * |I_eff| * dt_h                 [Wh]
      soc    -= sign * |I_eff| * dt_h / Q  (discharge down, charge up*eta)

    Charge coulombic efficiency eta_coulombic < 1 means less SOC gained per Ah.
    Simulation stops early (cutoff) if terminal voltage leaves [v_min, v_max]
    or soc leaves [0, 1]; remaining profile entries are marked 'cutoff'.

    All parameters synthetic/U.
    """
    if capacity_ah <= 0:
        raise ValueError("capacity_ah must be positive.")
    if r0_ohm < 0:
        raise ValueError("r0_ohm must be non-negative.")
    if not (0 < eta_coulombic <= 1):
        raise ValueError("eta_coulombic must be in (0, 1].")
    if dt_h <= 0:
        raise ValueError("dt_h must be positive.")
    if not current_profile_a:
        raise ValueError("current_profile_a must be non-empty.")

    q_ah = float(capacity_ah)
    i_limit = c_rate_max * q_ah
    soc = min(1.0, max(0.0, float(soc0)))
    steps = []
    cutoff_at = None
    cutoff_reason = None
    total_discharge_wh = 0.0
    total_charge_wh = 0.0

    for t, raw_i in enumerate(current_profile_a):
        if cutoff_at is not None:
            steps.append({"t": t, "status": "cutoff", "current_a": 0.0})
            continue
        i_eff = min(i_limit, max(-i_limit, float(raw_i)))
        ocv = liion_ocv_v(soc)
        v_t = ocv - i_eff * r0_ohm
        in_bounds = v_min_v <= v_t <= v_max_v
        empty = i_eff > 0 and soc <= 0.0
        full = i_eff < 0 and soc >= 1.0
        if not in_bounds or empty or full:
            cutoff_at = t
            cutoff_reason = (
                "voltage" if not in_bounds else ("empty" if empty else "full")
            )
            steps.append(
                {
                    "t": t,
                    "status": "cutoff",
                    "current_a": 0.0,
                    "v_terminal": v_t,
                    "soc": soc,
                    "reason": cutoff_reason,
                }
            )
            continue
        energy_wh = v_t * abs(i_eff) * dt_h
        if i_eff > 0:
            dsoc = -i_eff * dt_h / q_ah
            total_discharge_wh += energy_wh
        elif i_eff < 0:
            dsoc = -i_eff * dt_h * eta_coulombic / q_ah
            total_charge_wh += energy_wh
        else:
            dsoc = 0.0
        soc = min(1.0, max(0.0, soc + dsoc))
        steps.append(
            {
                "t": t,
                "status": "ok",
                "current_a": i_eff,
                "v_ocv": ocv,
                "v_terminal": v_t,
                "energy_wh": energy_wh,
                "soc": soc,
            }
        )

    return {
        "steps": steps,
        "final_soc": soc,
        "cutoff_at": cutoff_at,
        "cutoff_reason": cutoff_reason,
        "discharge_energy_wh": total_discharge_wh,
        "charge_energy_wh": total_charge_wh,
        "roundtrip_efficiency": (
            total_discharge_wh / total_charge_wh if total_charge_wh > 0 else None
        ),
        "note": (
            "OCV lookup + R0 + C-rate + voltage cutoffs; no thermal, "
            "SEI aging, or Peukert effects. Synthetic/U parameters."
        ),
    }


def liion_thevenin_simulate(
    current_profile_a: list[float],
    q_n_ah: float,
    r0_ohm: float,
    r1_ohm: float,
    c1_f: float,
    dt_s: float,
    soc0: float = 0.9,
    soc_min: float = 0.1,
    soc_max: float = 0.95,
    eta_charge: float = 0.95,
    peukert_k: float | None = None,
    peukert_h_hours: float | None = None,
    power_max_w: float | None = None,
) -> dict[str, Any]:
    """Thevenin 1-RC Li-ion model (spec 9.6), exact discretization.

        SoC_{k+1} = SoC_k - eta * I_k * dt / (3600 * Q_n)     [I>0 discharge]
        V1_{k+1}  = V1_k * exp(-dt/tau) + I_k*R1*(1-exp(-dt/tau)), tau=R1*C1
        V_term    = OCV(SoC) - I*R0 - V1

    I_k in amperes, dt in seconds, Q_n in Ah. eta=1 discharge, eta_charge<1
    charge. Optional Peukert derating C_eff/C_n=(I/I_ref)^(1-k),
    I_ref=Q_n/H (H = peukert_h_hours). Optional power_max_w clips |I|.
    SoC clamped to [soc_min, soc_max] (violation flagged, not hidden).

    Verified against spec example (C): R0=0.010, R1=0.015, C1=2000 ->
    tau=30 s; I=10 A gives V1(t)=0.15*(1-exp(-t/30)): 10 s -> 0.04252 V,
    30 s -> 0.09482 V, 60 s -> 0.12970 V, 300 s -> 0.14999 V.
    """
    if q_n_ah <= 0 or r0_ohm < 0 or r1_ohm <= 0 or c1_f <= 0 or dt_s <= 0:
        raise ValueError("bad electrical parameters.")
    if not (0.0 <= soc_min < soc_max <= 1.0):
        raise ValueError("bad SoC bounds.")
    if not current_profile_a:
        raise ValueError("current_profile_a must be non-empty.")

    tau = r1_ohm * c1_f
    decay = math.exp(-dt_s / tau)
    soc = min(soc_max, max(soc_min, float(soc0)))
    v1 = 0.0
    steps = []
    soc_clipped_events = 0

    for t, raw_i in enumerate(current_profile_a):
        i = float(raw_i)
        if power_max_w is not None and power_max_w > 0:
            # crude V~OCV estimate for current limiting (U)
            v_est = liion_ocv_v(soc)
            i_max = power_max_w / max(v_est, 1e-6)
            i = min(i_max, max(-i_max, i))
        # Peukert effective capacity for this step's current
        q_eff = q_n_ah
        if peukert_k is not None and peukert_h_hours and peukert_h_hours > 0:
            i_ref = q_n_ah / peukert_h_hours
            if abs(i) > 1e-12:
                q_eff = q_n_ah * (abs(i) / i_ref) ** (1.0 - peukert_k)
        eta = 1.0 if i >= 0 else eta_charge
        soc_next = soc - eta * i * dt_s / (3600.0 * q_eff)
        clipped = soc_next < soc_min or soc_next > soc_max
        if clipped:
            soc_clipped_events += 1
            soc_next = min(soc_max, max(soc_min, soc_next))
        ocv = liion_ocv_v(soc_next)
        v1 = v1 * decay + i * r1_ohm * (1.0 - decay)
        v_term = ocv - i * r0_ohm - v1
        steps.append({
            "t": t,
            "current_a": i,
            "soc": soc_next,
            "v1_v": v1,
            "v_ocv": ocv,
            "v_terminal": v_term,
            "soc_clipped": clipped,
        })
        soc = soc_next

    return {
        "steps": steps,
        "final_soc": soc,
        "tau_s": tau,
        "soc_clipped_events": soc_clipped_events,
        "note": ("Thevenin 1-RC exact discretization (spec 9.6); U: OCV table, "
                 "Peukert/power limits optional; no thermal/aging model."),
    }
