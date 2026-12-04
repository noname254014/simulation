"""MOD-UQ: Method of Manufactured Solutions (MMS) for the 1-D heat/diffusion
equation (§12 numerical verification).

For u_t = D u_xx on [0,L] with Dirichlet BCs, pick exact solution
    u(x,t) = sin(pi x / L) * exp(-D (pi/L)^2 t)
Manufacture source f=0 (it already satisfies the PDE). Discretize with
explicit FTCS; measure L2 error vs grid spacing to estimate convergence
order (expected ~ O(dx^2) in space for fixed small dt, or O(dt)+O(dx^2)).
"""

from __future__ import annotations

import math
from typing import Any


def exact_solution(x: float, t: float, D: float, L: float) -> float:
    return math.sin(math.pi * x / L) * math.exp(-D * (math.pi / L) ** 2 * t)


def ftcs_heat(
    nx: int,
    D: float,
    L: float,
    t_final: float,
    dt: float | None = None,
) -> tuple[list[float], float]:
    """Solve u_t = D u_xx, u(0)=u(L)=0, u(x,0)=sin(pi x/L).

    Returns (u at t_final on interior+boundary grid, actual dt used).
    """
    dx = L / nx
    if dt is None:
        dt = 0.4 * dx * dx / D  # stability margin
    if dt > 0.5 * dx * dx / D:
        raise ValueError("dt violates FTCS stability")
    u = [math.sin(math.pi * i * dx / L) for i in range(nx + 1)]
    steps = int(round(t_final / dt))
    dt = t_final / steps if steps else dt
    r = D * dt / (dx * dx)
    for _ in range(steps):
        unew = [0.0] * (nx + 1)
        for i in range(1, nx):
            unew[i] = u[i] + r * (u[i + 1] - 2 * u[i] + u[i - 1])
        u = unew
    return u, dt


def mms_convergence(
    D: float = 0.01,
    L: float = 1.0,
    t_final: float = 0.1,
    grid_sizes: tuple[int, ...] = (20, 40, 80),
) -> dict[str, Any]:
    """Run MMS on three grids; return L2 errors and observed order."""
    errors = []
    for nx in grid_sizes:
        u_num, dt = ftcs_heat(nx, D, L, t_final)
        dx = L / nx
        # L2 error at t_final
        se = 0.0
        for i in range(nx + 1):
            x = i * dx
            exact = exact_solution(x, t_final, D, L)
            se += (u_num[i] - exact) ** 2
        l2 = math.sqrt(se / (nx + 1))
        errors.append({"nx": nx, "dx": dx, "dt": dt, "l2_error": l2})
    # observed order between successive refinements (ratio 2)
    orders = []
    for a, b in zip(errors, errors[1:]):
        if a["l2_error"] > 0 and b["l2_error"] > 0:
            orders.append(math.log(a["l2_error"] / b["l2_error"]) / math.log(2.0))
    return {
        "errors": errors,
        "observed_orders": orders,
        "expected_order_note": (
            "FTCS is O(dt)+O(dx^2); with dt~dx^2 the observed order should be "
            "close to 2 for diffusion-dominated decay."
        ),
        "parameters": {"D": D, "L": L, "t_final": t_final},
    }


def mms_catalog() -> dict:
    """Registry of the 10 manufactured/benchmark problems (spec 12.2.1).

    Maps each TST-MMS id to its reference solution, tolerance and the
    module/test that verifies it. Values are the spec's worked examples (C);
    keep this table in sync with 02_MATH_AND_PHYSICS.md section 12.2.1.
    """
    return {
        "TST-MMS-01": {
            "problem": "LWR Riemann (shock, rarefaction, contact)",
            "reference": "Rankine-Hugoniot; rho 30->140 PCU/km gives s=-2.3482 m/s",
            "tolerance": "observed order per 12.2.2",
            "module": "simulator.py CTM",
        },
        "TST-MMS-02": {
            "problem": "Greenshields fundamental diagram",
            "reference": "q_max = v_f*rho_j/4 at rho_j/2 (2250 veh/h/lane)",
            "tolerance": "rtol 1e-6",
            "module": "simulator.py FD",
        },
        "TST-MMS-03": {
            "problem": "Manning full circular pipe",
            "reference": "D=1m,n=0.013,S0=0.002 -> V=1.365 m/s, Q=1.0722 m3/s",
            "tolerance": "rtol 1e-6",
            "module": "hydrology.py",
        },
        "TST-MMS-04": {
            "problem": "SCS-CN runoff",
            "reference": "Q(P,CN) table, e.g. P=100mm",
            "tolerance": "atol 0.01 mm",
            "module": "hydrology.py",
        },
        "TST-MMS-05": {
            "problem": "Braess paradox",
            "reference": "UE 65->80 min/veh after shortcut; SO 64.6875",
            "tolerance": "rtol 1e-6",
            "module": "games.py / assignment.py",
        },
        "TST-MMS-06": {
            "problem": "Pigou price of anarchy",
            "reference": "UE 1, SO 0.75 -> PoA = 4/3",
            "tolerance": "rtol 1e-6",
            "module": "games.py",
        },
        "TST-MMS-07": {
            "problem": "Erlang-C gates",
            "reference": "c=4,5,6 -> P_wait = 0.5964, 0.2886, 0.1271",
            "tolerance": "atol 1e-4",
            "module": "metro.erlang_c",
        },
        "TST-MMS-08": {
            "problem": "Webster signal timing",
            "reference": "C_o = 57.50 s; g = (26.54, 18.96) s",
            "tolerance": "atol 0.01 s",
            "module": "signals.webster_plan",
        },
        "TST-MMS-09": {
            "problem": "UE two-route BPR",
            "reference": "x1* = 2712.651 PCU/h",
            "tolerance": "<=0.1% demand after 2000 MSA iterations",
            "module": "assignment.py",
        },
        "TST-MMS-10": {
            "problem": "M/M/1 and Little's law",
            "reference": "rho=0.8 -> L=4, W=5, L=lambda*W",
            "tolerance": "rtol 1e-6",
            "module": "metro.erlang_c (c=1) / queue theory",
        },
        "_meta": {
            "convergence_rule": "spec 12.2.2: >=4 grids ratio 2, aligned discontinuities, judge by p_fit",
            "richardson_gci": "spec 12.2.3: Fs=1.25 (>=3 grids), 3.0 (2 grids)",
        },
    }
