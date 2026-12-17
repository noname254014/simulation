"""MOD-UQ: Method of Manufactured Solutions (MMS) for the 1-D heat/diffusion
equation (§12 numerical verification).

Two layers live here:

* ``exact_solution`` / ``ftcs_heat`` / ``mms_convergence`` -- the *legacy* study used by ``analysis.py``: an
  eigenfunction with source f = 0 on three grids and the L2 norm only.  It is kept unchanged (its output feeds
  stored analysis results) but it is **not** the MMS of DOC-02 section 12.2.1, because only part of the operator is
  exercised and no pass/fail gate is applied.
* ``mms_study`` and the ``*_mms_errors`` solvers further down -- the procedure of section 12.2.1: a smooth
  non-polynomial manufactured solution u_m for which *every* term of the operator is active, the source
  f_m := L[u_m] added to the discretisation, boundary/initial data taken from u_m, >= 4 grids with ratio 2, errors in
  L1/L2/Linf, p_fit = least-squares slope of ln E against ln h, PASS iff |p_fit - p_formal| <= 0.15 on *all* norms.
  A FAIL is a code defect and is never answered by retuning parameters.

Legacy description:

For u_t = D u_xx on [0,L] with Dirichlet BCs, pick exact solution
    u(x,t) = sin(pi x / L) * exp(-D (pi/L)^2 t)
Manufacture source f=0 (it already satisfies the PDE). Discretize with
explicit FTCS; measure L2 error vs grid spacing to estimate convergence
order (expected ~ O(dx^2) in space for fixed small dt, or O(dt)+O(dx^2)).
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence

import lwr
import montecarlo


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


# =============================================================================================================
# DOC-02 section 12.2.1: MMS with a manufactured source, >= 4 grids (ratio 2), L1/L2/Linf, p_fit gate
# =============================================================================================================
_GL3 = ((-math.sqrt(0.6), 5.0 / 18.0), (0.0, 8.0 / 18.0), (math.sqrt(0.6), 5.0 / 18.0))  # weights sum to 1


def cell_average(f: Callable[[float], float], a: float, b: float) -> float:
    """Average of f on [a, b] by 3-point Gauss-Legendre (error O((b-a)^6): far below any scheme error tested)."""
    mid, half = 0.5 * (a + b), 0.5 * (b - a)
    return math.fsum(w * f(mid + half * xi) for xi, w in _GL3)


def error_norms(errors: Sequence[float], h: float) -> dict[str, float]:
    """Grid norms of a pointwise/cell error array: L1 = h sum|e|, L2 = sqrt(h sum e^2), Linf = max|e|."""
    if not errors or not (h > 0.0 and math.isfinite(h)):
        raise ValueError("need a non-empty error array and h > 0.")
    if any(not math.isfinite(e) for e in errors):
        raise ValueError("non-finite error: the discretisation blew up (code defect, not a convergence result).")
    return {"L1": h * math.fsum(abs(e) for e in errors), "L2": math.sqrt(h * math.fsum(e * e for e in errors)),
            "Linf": max(abs(e) for e in errors)}


def heat_manufactured(D: float = 0.1, L: float = 1.0) -> dict[str, Any]:
    """u_t = D u_xx + f with u_m = 1 + sin(2 pi x/L + 0.5) exp(-t):  f = (D k^2 - 1) sin(k x + 0.5) exp(-t), k = 2 pi/L.

    Non-polynomial, time-dependent and non-zero on the boundary, so u_t, u_xx, f and the Dirichlet data are all active.
    """
    k = 2.0 * math.pi / L
    return {
        "u": lambda x, t: 1.0 + math.sin(k * x + 0.5) * math.exp(-t),
        "f": lambda x, t: (D * k * k - 1.0) * math.sin(k * x + 0.5) * math.exp(-t),
        "params": {"D": D, "L": L},
    }


def heat_mms_errors(nx: int, *, D: float = 0.1, L: float = 1.0, t_final: float = 0.1, source_scale: float = 1.0,
                    freeze_boundaries: bool = False) -> dict[str, Any]:
    """FTCS on nx intervals with dt = t_final/ceil(t_final/(0.4 dx^2/D)) (dt ~ dx^2 => p_formal = 2); errors at nodes.

    ``source_scale`` and ``freeze_boundaries`` exist only to inject defects for the negative controls of the test
    suite (a wrong source, boundary data not taken from u_m); production use leaves them at 1.0 / False.
    """
    if nx < 2:
        raise ValueError("nx must be >= 2.")
    man = heat_manufactured(D, L)
    u_m, f_m = man["u"], man["f"]
    dx = L / nx
    steps = max(1, math.ceil(t_final / (0.4 * dx * dx / D)))
    dt = t_final / steps
    r = D * dt / (dx * dx)
    u = [u_m(i * dx, 0.0) for i in range(nx + 1)]
    for n in range(steps):
        t = n * dt
        new = u[:]
        for i in range(1, nx):
            new[i] = u[i] + r * (u[i + 1] - 2.0 * u[i] + u[i - 1]) + dt * source_scale * f_m(i * dx, t)
        t_bc = 0.0 if freeze_boundaries else (n + 1) * dt
        new[0], new[nx] = u_m(0.0, t_bc), u_m(L, t_bc)
        u = new
    norms = error_norms([u[i] - u_m(i * dx, t_final) for i in range(nx + 1)], dx)
    return {"h": dx, "dt": dt, "steps": steps, **norms}


def advection_diffusion_manufactured(a: float = 1.0, D: float = 0.005, k: float = 0.5, L: float = 1.0) -> dict[str, Any]:
    """u_t + a u_x - D u_xx + k u = f, u_m = 1 + 0.5 sin(w (x - 0.3 t)) exp(-t/2), w = 2 pi/L (all four terms active)."""
    w = 2.0 * math.pi / L

    def u(x: float, t: float) -> float:
        return 1.0 + 0.5 * math.sin(w * (x - 0.3 * t)) * math.exp(-0.5 * t)

    def f(x: float, t: float) -> float:
        phase = w * (x - 0.3 * t)
        s, c, e = math.sin(phase), math.cos(phase), math.exp(-0.5 * t)
        u_t = 0.5 * e * (-0.5 * s - 0.3 * w * c)
        u_x = 0.5 * e * w * c
        u_xx = -0.5 * e * w * w * s
        return u_t + a * u_x - D * u_xx + k * u(x, t)

    return {"u": u, "f": f, "params": {"a": a, "D": D, "k": k, "L": L}}


def advection_diffusion_mms_errors(nx: int, *, a: float = 1.0, D: float = 0.005, k: float = 0.5, L: float = 1.0,
                                   t_final: float = 0.5, reaction_sign: float = 1.0) -> dict[str, Any]:
    """Explicit first-order upwind advection + central diffusion + implicit-in-nothing reaction (p_formal = 1).

    dt = t_final/ceil(t_final/(0.5/(a/dx + 2D/dx^2 + k))): monotone (all update weights >= 0) and dt <= 0.5 dx/a, so
    the temporal error is O(dx) as well.  ``reaction_sign=-1`` flips the reaction term of the source (injected defect).
    """
    if not (a > 0.0 and D >= 0.0 and k >= 0.0 and nx >= 2):
        raise ValueError("need a > 0, D >= 0, k >= 0 and nx >= 2.")
    man = advection_diffusion_manufactured(a, D, k, L)
    u_m = man["u"]
    dx = L / nx

    def f_m(x: float, t: float) -> float:
        # the manufactured source, with the (optional) defect on the reaction term only
        return man["f"](x, t) + (reaction_sign - 1.0) * k * u_m(x, t)

    steps = max(1, math.ceil(t_final / (0.5 / (a / dx + 2.0 * D / (dx * dx) + k))))
    dt = t_final / steps
    u = [u_m(i * dx, 0.0) for i in range(nx + 1)]
    for n in range(steps):
        t = n * dt
        new = u[:]
        for i in range(1, nx):
            new[i] = (u[i] - a * dt / dx * (u[i] - u[i - 1]) + D * dt / (dx * dx) * (u[i + 1] - 2.0 * u[i] + u[i - 1])
                      - dt * k * u[i] + dt * f_m(i * dx, t))
        new[0], new[nx] = u_m(0.0, (n + 1) * dt), u_m(L, (n + 1) * dt)
        u = new
    norms = error_norms([u[i] - u_m(i * dx, t_final) for i in range(nx + 1)], dx)
    return {"h": dx, "dt": dt, "steps": steps, **norms}


def lwr_manufactured(L: float = 2000.0, vf_mps: float = 15.0, rho_j_pcu_km: float = 180.0,
                     speed_mps: float = 5.0) -> dict[str, Any]:
    """rho_t + Q(rho)_x = f, Greenshields Q = vf rho (1 - rho/rho_j), subcritical manufactured density
    rho_m = 0.05 + 0.02 sin(w(x-ct)) + 0.01 cos(2w(x-ct)) PCU/m (< rho_c = rho_j/2), f = rho_t + Q'(rho) rho_x."""
    rho_j, w, c = rho_j_pcu_km / 1000.0, 2.0 * math.pi / L, speed_mps
    amp1, amp2, base = 0.02, 0.01, 0.05
    if base + amp1 + amp2 >= 0.5 * rho_j:
        raise ValueError("manufactured density must stay below rho_c so that the Godunov flux is purely upwind.")

    def rho(x: float, t: float) -> float:
        ph = w * (x - c * t)
        return base + amp1 * math.sin(ph) + amp2 * math.cos(2.0 * ph)

    def rho_x(x: float, t: float) -> float:
        ph = w * (x - c * t)
        return w * (amp1 * math.cos(ph) - 2.0 * amp2 * math.sin(2.0 * ph))

    def f(x: float, t: float) -> float:
        r = rho(x, t)
        return -c * rho_x(x, t) + vf_mps * (1.0 - 2.0 * r / rho_j) * rho_x(x, t)

    return {"u": rho, "f": f, "params": {"L": L, "vf": vf_mps, "rho_j": rho_j, "c": c}}


def lwr_godunov_mms_errors(nx: int, *, L: float = 2000.0, t_final: float = 30.0, cfl: float = 0.5,
                           vf_mps: float = 15.0, rho_j_pcu_km: float = 180.0, source_scale: float = 1.0
                           ) -> dict[str, Any]:
    """Godunov/CTM cell-average scheme n^{k+1} = n^k - dt/dx (F_{i+1/2} - F_{i-1/2}) + dt fbar_i^k, ghost cells from the
    exact solution, errors in cell averages (p_formal = 1: first-order upwind on a smooth subcritical solution)."""
    if not (nx >= 2 and 0.0 < cfl <= 1.0):
        raise ValueError("need nx >= 2 and 0 < cfl <= 1.")
    fd = lwr.greenshields_fd(vf_mps, rho_j_pcu_km)
    man = lwr_manufactured(L, vf_mps, rho_j_pcu_km)
    rho_m, f_m = man["u"], man["f"]
    dx = L / nx
    steps = max(1, math.ceil(t_final / (cfl * dx / vf_mps)))
    dt = t_final / steps
    u = [cell_average(lambda x: rho_m(x, 0.0), i * dx, (i + 1) * dx) for i in range(nx)]
    for n in range(steps):
        t = n * dt
        left = cell_average(lambda x: rho_m(x, t), -dx, 0.0)
        right = cell_average(lambda x: rho_m(x, t), L, L + dx)
        full = [left, *u, right]
        flux = [lwr.godunov_flux(fd, full[i], full[i + 1]) for i in range(len(full) - 1)]
        u = [u[i] - dt / dx * (flux[i + 1] - flux[i]) + dt * source_scale * cell_average(lambda x: f_m(x, t), i * dx, (i + 1) * dx)
             for i in range(nx)]
    exact = [cell_average(lambda x: rho_m(x, t_final), i * dx, (i + 1) * dx) for i in range(nx)]
    norms = error_norms([u[i] - exact[i] for i in range(nx)], dx)
    return {"h": dx, "dt": dt, "steps": steps, **norms}


def mms_study(error_fn: Callable[..., dict[str, Any]], grids: Sequence[int], p_formal: float, *, tol: float = 0.15,
              min_levels: int = 4, **kwargs: Any) -> dict[str, Any]:
    """Step 3-5 of the section 12.2.1 procedure for one solver.

    ``error_fn(n, **kwargs)`` returns ``{"h", "L1", "L2", "Linf", ...}``; ``grids`` are interval/cell counts with ratio
    exactly 2 (n_{k+1} = 2 n_k), at least ``min_levels`` of them.  PASS iff |p_fit - p_formal| <= tol on **all three**
    norms; FAIL means a code defect and the study says so (never "retune parameters").
    """
    n = [int(g) for g in grids]
    if len(n) < min_levels:
        raise ValueError(f"need at least {min_levels} grids (section 12.2.1).")
    if any(b != 2 * a for a, b in zip(n, n[1:])) or n[0] < 2:
        raise ValueError("grids must be a refinement sequence with ratio exactly 2.")
    rows = [error_fn(g, **kwargs) for g in n]
    h = [row["h"] for row in rows]
    out: dict[str, Any] = {"grids": n, "h": h, "dt": [row["dt"] for row in rows], "p_formal": p_formal, "tolerance": tol,
                           "errors": {}, "p_obs": {}, "p_fit": {}, "deviation": {}, "passed_by_norm": {}}
    for norm in ("L1", "L2", "Linf"):
        errs = [row[norm] for row in rows]
        gate = montecarlo.convergence_gate(h, errs, p_formal, tol=tol, min_levels=min_levels)
        out["errors"][norm] = errs
        out["p_obs"][norm] = montecarlo.observed_orders(errs, 2.0)
        out["p_fit"][norm] = gate["p_fit"]
        out["deviation"][norm] = gate["deviation"]
        out["passed_by_norm"][norm] = gate["passed"]
    out["passed"] = all(out["passed_by_norm"].values())
    out["status"] = "PASS" if out["passed"] else "FAIL: code defect (fix the scheme, never retune parameters)"
    return out


def standard_mms_suite(grids_heat: Sequence[int] = (10, 20, 40, 80, 160),
                       grids_other: Sequence[int] = (20, 40, 80, 160, 320)) -> dict[str, dict[str, Any]]:
    """Heat/FTCS (p = 2), advection-diffusion-reaction/upwind (p = 1) and LWR/Godunov (p = 1) with their gates."""
    return {
        "heat_ftcs": mms_study(heat_mms_errors, grids_heat, 2.0),
        "advection_diffusion_upwind": mms_study(advection_diffusion_mms_errors, grids_other, 1.0),
        "lwr_godunov": mms_study(lwr_godunov_mms_errors, grids_other, 1.0),
    }
