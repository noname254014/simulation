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
