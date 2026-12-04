"""WTR sector pack lite — gravity water-distribution network (doc 20 §WTR).

Reduced EPANET-style solver for fixed-demand junctions fed by one or more
fixed-head reservoirs, connected by Hazen–Williams pipes. This is NOT a
full EPANET/WNTR replacement: demands are fixed (no pressure-dependent
demand), pumps are out of scope, and the solver is Newton–Raphson on node
piezometric heads with an analytic Jacobian.

Hazen–Williams (SI):
    hf = 10.67 * L * |Q|^1.852 / (C^1.852 * d^4.87)
    Q  = sign(dh) * (K * |dh|)^(1/1.852),  K = C^1.852 * d^4.87 / (10.67 * L)

All inputs/outputs carry U (unverified) status — synthetic parameters only.
"""

from __future__ import annotations

import math
from typing import Any

GAMMA_W = 9810.0  # N/m^3, specific weight of water (U)
HW_EXP = 1.852
HW_COEF = 10.67
MIN_PRESSURE_HEAD_M = 15.0  # typical minimum service pressure head (U)


def _hw_conductance(diameter_m: float, length_m: float, c_hw: float) -> float:
    """K such that Q = sign(dh) * (K * |dh|)^(1/1.852) [m^3/s]."""
    if diameter_m <= 0 or length_m <= 0 or c_hw <= 0:
        raise ValueError("diameter_m, length_m and c_hw must be positive.")
    return (c_hw**HW_EXP) * (diameter_m**4.87) / (HW_COEF * length_m)


def pipe_flow_m3s(dh_m: float, k: float) -> float:
    """Signed Hazen–Williams flow for head difference ``dh_m`` (m)."""
    if dh_m == 0.0:
        return 0.0
    return math.copysign((k * abs(dh_m)) ** (1.0 / HW_EXP), dh_m)


def _flow_and_deriv(dh_m: float, k: float) -> tuple[float, float]:
    """Q and dQ/d(dh) for one pipe; derivative clamped near dh=0."""
    q = pipe_flow_m3s(dh_m, k)
    if abs(dh_m) < 1e-6:
        # derivative -> +inf at dh=0; use a small finite slope for stability
        eps = 1e-6
        dq = (pipe_flow_m3s(eps, k) - pipe_flow_m3s(-eps, k)) / (2 * eps)
        return q, dq
    return q, q / (HW_EXP * dh_m)


def validate_network(
    nodes: list[dict[str, Any]], links: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Validate and index nodes/links; raises ValueError on bad input."""
    node_map: dict[str, dict[str, Any]] = {}
    for n in nodes:
        nid = n.get("id")
        if not isinstance(nid, str) or not nid:
            raise ValueError("every node needs a non-empty string id.")
        if nid in node_map:
            raise ValueError(f"duplicate node id {nid!r}.")
        elev = float(n.get("elevation_m", 0.0))
        demand = float(n.get("demand_m3s", 0.0))
        head = n.get("fixed_head_m")
        node_map[nid] = {
            "id": nid,
            "elevation_m": elev,
            "demand_m3s": demand,
            "fixed_head_m": float(head) if head is not None else None,
        }
    reservoirs = [n["id"] for n in node_map.values() if n["fixed_head_m"] is not None]
    if not reservoirs:
        raise ValueError("network needs at least one fixed-head reservoir node.")
    link_map: dict[str, dict[str, Any]] = {}
    for lk in links:
        lid = lk.get("id")
        if not isinstance(lid, str) or not lid:
            raise ValueError("every link needs a non-empty string id.")
        if lid in link_map:
            raise ValueError(f"duplicate link id {lid!r}.")
        src, dst = lk.get("from"), lk.get("to")
        if src not in node_map or dst not in node_map:
            raise ValueError(f"link {lid!r} references unknown node.")
        if src == dst:
            raise ValueError(f"link {lid!r} is a self-loop.")
        d_m = float(lk.get("diameter_mm", 0.0)) / 1000.0
        length_m = float(lk.get("length_m", 0.0))
        c_hw = float(lk.get("c_hw", 0.0))
        k = _hw_conductance(d_m, length_m, c_hw)
        link_map[lid] = {
            "id": lid,
            "from": src,
            "to": dst,
            "diameter_m": d_m,
            "length_m": length_m,
            "c_hw": c_hw,
            "k": k,
        }
    return node_map, link_map


def solve_network(
    nodes: list[dict[str, Any]],
    links: list[dict[str, Any]],
    *,
    max_iter: int = 60,
    tol_m: float = 1e-9,
) -> dict[str, Any]:
    """Solve fixed-demand WDN via Newton–Raphson on junction heads.

    Unknowns: piezometric head H_j (m) at every non-reservoir node.
    Equations: sum of signed pipe flows leaving j = demand_j.
    Reservoir nodes keep their declared ``fixed_head_m``.

    Returns per-node heads/pressures, per-link flows/headloss/velocities,
    convergence info, and service warnings. Deterministic.
    """
    node_map, link_map = validate_network(nodes, links)
    unknown = [n for n in node_map.values() if n["fixed_head_m"] is None]
    if not unknown:
        raise ValueError("network has no demand junctions to solve.")

    # adjacency: node -> list of (link, other_node, sign +1 if link.from==node)
    adj: dict[str, list[tuple[dict[str, Any], str, float]]] = {
        nid: [] for nid in node_map
    }
    for lk in link_map.values():
        adj[lk["from"]].append((lk, lk["to"], 1.0))
        adj[lk["to"]].append((lk, lk["from"], -1.0))

    idx = {n["id"]: i for i, n in enumerate(unknown)}
    n_unk = len(unknown)

    def heads_vec(h: list[float]) -> dict[str, float]:
        hd = {n["id"]: n["fixed_head_m"] for n in node_map.values() if n["fixed_head_m"] is not None}
        for n in unknown:
            hd[n["id"]] = h[idx[n["id"]]]
        return hd

    def residual_and_jacobian(h: list[float]):
        hd = heads_vec(h)
        res = [0.0] * n_unk
        jac = [[0.0] * n_unk for _ in range(n_unk)]
        for nid, rows in adj.items():
            if nid not in idx:
                continue  # reservoir: head fixed, no equation
            i = idx[nid]
            # balance: demand + net_signed_outflow = 0
            # net_signed_outflow = sum of flows leaving nid (negative = entering)
            acc = node_map[nid]["demand_m3s"]
            for lk, other, sign in rows:
                dh = sign * (hd[nid] - hd[other])
                q, dq = _flow_and_deriv(dh, lk["k"])
                flow_leaving = q if lk["from"] == nid else -q
                acc += flow_leaving
                # d(flow_leaving)/dH_nid = dq ; /dH_other = -dq  (both cases)
                jac[i][i] += dq
                j = idx.get(other)
                if j is not None:
                    jac[i][j] -= dq
            res[i] = acc
        return res, jac, hd

    # initial guess: just below the highest reservoir head, floored by elevation
    res_heads = [n["fixed_head_m"] for n in node_map.values() if n["fixed_head_m"] is not None]
    top = max(res_heads) if res_heads else 0.0
    h = [max(n["elevation_m"] + 5.0, top - 10.0) for n in unknown]

    converged = False
    iterations = 0
    max_residual = float("inf")
    for it in range(1, max_iter + 1):
        res, jac, hd = residual_and_jacobian(h)
        max_residual = max(abs(r) for r in res)
        if max_residual <= tol_m:
            converged = True
            iterations = it
            break
        # solve J * delta = -res  (Gaussian elimination, small dense systems)
        a = [row[:] + [-res[i]] for i, row in enumerate(jac)]
        for col in range(n_unk):
            piv = max(range(col, n_unk), key=lambda r: abs(a[r][col]))
            if abs(a[piv][col]) < 1e-12:
                raise RuntimeError(
                    "Water-network Jacobian is singular; check connectivity."
                )
            a[col], a[piv] = a[piv], a[col]
            for r in range(col + 1, n_unk):
                f = a[r][col] / a[col][col]
                for c in range(col, n_unk + 1):
                    a[r][c] -= f * a[col][c]
        delta = [0.0] * n_unk
        for r in range(n_unk - 1, -1, -1):
            delta[r] = (a[r][n_unk] - sum(a[r][c] * delta[c] for c in range(r + 1, n_unk))) / a[r][r]
        # damped update to keep heads above ground
        step = 1.0
        for i, n in enumerate(unknown):
            floor = n["elevation_m"] + 0.5
            h[i] = max(h[i] + step * delta[i], floor)
        iterations = it
    else:
        iterations = max_iter

    hd = heads_vec(h)

    # per-link results
    link_results = []
    min_pressure_head = float("inf")
    low_pressure_links = []
    for lk in link_map.values():
        dh = hd[lk["from"]] - hd[lk["to"]]
        q = pipe_flow_m3s(dh, lk["k"])
        hf = abs(dh)  # headloss equals |head drop| by construction
        area = math.pi * (lk["diameter_m"] / 2) ** 2
        velocity = abs(q) / area if area > 0 else 0.0
        link_results.append(
            {
                "id": lk["id"],
                "from": lk["from"],
                "to": lk["to"],
                "flow_m3s": round(q, 9),
                "flow_lps": round(q * 1000.0, 6),
                "headloss_m": round(hf, 6),
                "velocity_mps": round(velocity, 6),
                "diameter_mm": round(lk["diameter_m"] * 1000.0, 3),
            }
        )

    node_results = []
    for n in node_map.values():
        head = hd[n["id"]]
        pressure_head = head - n["elevation_m"]
        is_res = n["fixed_head_m"] is not None
        min_pressure_head = min(min_pressure_head, pressure_head) if not is_res else min_pressure_head
        if not is_res and pressure_head < MIN_PRESSURE_HEAD_M:
            low_pressure_links.append(n["id"])
        node_results.append(
            {
                "id": n["id"],
                "elevation_m": n["elevation_m"],
                "demand_m3s": n["demand_m3s"],
                "head_m": round(head, 6),
                "pressure_head_m": round(pressure_head, 6),
                "pressure_kpa": round(pressure_head * GAMMA_W / 1000.0, 4),
                "reservoir": is_res,
            }
        )

    # continuity residual check: net flow into each junction == demand
    continuity_max = 0.0
    for n in unknown:
        nid = n["id"]
        net_in = 0.0
        for lk, other, _sign in adj[nid]:
            q = pipe_flow_m3s(hd[lk["from"]] - hd[lk["to"]], lk["k"])
            net_in += q if lk["to"] == nid else -q
        continuity_max = max(continuity_max, abs(net_in - n["demand_m3s"]))

    return {
        "converged": converged,
        "iterations": iterations,
        "max_residual_m3s": max_residual,
        "continuity_max_error_m3s": continuity_max,
        "nodes": node_results,
        "links": link_results,
        "min_pressure_head_m": (
            round(min_pressure_head, 6) if min_pressure_head != float("inf") else None
        ),
        "low_pressure_nodes": low_pressure_links,
        "min_pressure_threshold_m": MIN_PRESSURE_HEAD_M,
        "method": "Newton-Raphson on junction heads, Hazen-Williams pipes",
        "note": (
            "WTR sector-pack lite: fixed demands, gravity flow, single/multi "
            "reservoir. Not EPANET/WNTR; U parameters — synthetic only."
        ),
    }


def default_hanoi_lite_network() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Small synthetic trunk-main + branch network (U parameters)."""
    nodes = [
        {"id": "res-01", "elevation_m": 25.0, "fixed_head_m": 45.0},
        {"id": "j-01", "elevation_m": 20.0, "demand_m3s": 0.020},
        {"id": "j-02", "elevation_m": 18.0, "demand_m3s": 0.015},
        {"id": "j-03", "elevation_m": 16.0, "demand_m3s": 0.012},
        {"id": "j-04", "elevation_m": 14.0, "demand_m3s": 0.010},
    ]
    links = [
        {"id": "p-01", "from": "res-01", "to": "j-01", "diameter_mm": 300, "length_m": 1200, "c_hw": 130},
        {"id": "p-02", "from": "j-01", "to": "j-02", "diameter_mm": 250, "length_m": 900, "c_hw": 130},
        {"id": "p-03", "from": "j-02", "to": "j-03", "diameter_mm": 200, "length_m": 700, "c_hw": 120},
        {"id": "p-04", "from": "j-03", "to": "j-04", "diameter_mm": 150, "length_m": 600, "c_hw": 120},
        {"id": "p-05", "from": "j-01", "to": "j-03", "diameter_mm": 200, "length_m": 1100, "c_hw": 120},
    ]
    return nodes, links
