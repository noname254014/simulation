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
