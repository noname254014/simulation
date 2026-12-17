"""MOD-TRF verification kit for the LWR conservation law (DOC-02 §3.2, §3.3, §12.2).

Pure, deterministic, dependency-free helpers that the production CTM (``simulator._simulate_ctm``, part of
``CODE_SHA256``) is tested against:

* fundamental diagrams: triangular (default, Newell/Daganzo) and Greenshields (verification toy);
* Rankine-Hugoniot shock speed, Godunov demand/supply flux;
* exact Riemann solutions with cell averages (so L1 errors and p_fit can be measured, §12.2.2);
* a standalone Godunov CTM with the CFL gate (INV-02) and an *opt-out* to show what instability looks like;
* sub-step selection of §3.3.1.

Units: ``vf``, ``w`` in m/s, densities in PCU/m, flows in PCU/s unless a name says otherwise.
Everything labelled (C) in the document is reproduced in ``tests/test_lwr_ctm.py``.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

FD = dict[str, Any]


# --------------------------------------------------------------------------- fundamental diagrams
def triangular_fd(
    vf_mps: float,
    qmax_pcu_h: float,
    rho_j_pcu_km: float,
    *,
    w_mps: float | None = None,
    atol: float = 1e-9,
    strict_domain: bool = False,
) -> FD:
    """Triangular FD Q = min{vf rho, w (rho_j - rho)}, rho_c = qmax/vf, w = qmax/(rho_j - rho_c) (§3.2).

    Consistency (checked here, E-DAT-004 otherwise): w <= vf  <=>  rho_c <= rho_j/2; a stored ``w_mps`` must match
    qmax/(rho_j - rho_c) within ``atol``.  ``strict_domain`` additionally enforces the data ranges
    vf in (3, 40] m/s, qmax in [600, 2400] PCU/h/lane, rho_j in [100, 200] PCU/km/lane.
    """
    for name, v in (("vf", vf_mps), ("qmax", qmax_pcu_h), ("rho_j", rho_j_pcu_km)):
        if not (math.isfinite(v) and v > 0):
            raise ValueError(f"{name} must be positive and finite.")
    if strict_domain and not (3.0 < vf_mps <= 40.0 and 600.0 <= qmax_pcu_h <= 2400.0
                              and 100.0 <= rho_j_pcu_km <= 200.0):
        raise ValueError("E-DAT-004: FD parameter outside the allowed domain.")
    qmax = qmax_pcu_h / 3600.0
    rho_j = rho_j_pcu_km / 1000.0
    rho_c = qmax / vf_mps
    if rho_c >= rho_j:
        raise ValueError("E-DAT-004: critical density must be below the jam density.")
    w = qmax / (rho_j - rho_c)
    if w > vf_mps * (1.0 + 1e-12):
        raise ValueError("E-DAT-004: w > vf (rho_c > rho_j/2): the FD is not a valid concave triangle.")
    if w_mps is not None and abs(w_mps - w) > atol:
        raise ValueError("E-DAT-004: stored w is inconsistent with qmax/(rho_j - rho_c).")
    return {"kind": "triangular", "vf": float(vf_mps), "qmax": qmax, "rho_j": rho_j, "rho_c": rho_c, "w": w,
            "w_over_vf": w / vf_mps}


def greenshields_fd(vf_mps: float, rho_j_pcu_km: float) -> FD:
    """Greenshields FD Q = vf rho (1 - rho/rho_j): rho_c = rho_j/2, qmax = vf rho_j/4 (verification only, §3.2)."""
    if not (vf_mps > 0 and rho_j_pcu_km > 0 and math.isfinite(vf_mps) and math.isfinite(rho_j_pcu_km)):
        raise ValueError("vf and rho_j must be positive and finite.")
    rho_j = rho_j_pcu_km / 1000.0
    return {"kind": "greenshields", "vf": float(vf_mps), "qmax": vf_mps * rho_j / 4.0, "rho_j": rho_j,
            "rho_c": rho_j / 2.0, "w": float(vf_mps), "w_over_vf": 1.0}


def _check_density(fd: FD, rho: float) -> None:
    if not (math.isfinite(rho) and -1e-12 <= rho <= fd["rho_j"] * (1.0 + 1e-12)):
        raise ValueError("density outside [0, rho_j].")


def flux(fd: FD, rho: float) -> float:
    """Q(rho) in PCU/s."""
    _check_density(fd, rho)
    if fd["kind"] == "triangular":
        return min(fd["vf"] * rho, fd["w"] * (fd["rho_j"] - rho))
    return fd["vf"] * rho * (1.0 - rho / fd["rho_j"])


def characteristic_speed(fd: FD, rho: float) -> float:
    """Q'(rho) (triangular: +vf below rho_c, -w above; Greenshields: vf (1 - 2 rho/rho_j))."""
    _check_density(fd, rho)
    if fd["kind"] == "triangular":
        return fd["vf"] if rho <= fd["rho_c"] else -fd["w"]
    return fd["vf"] * (1.0 - 2.0 * rho / fd["rho_j"])


def demand(fd: FD, rho: float) -> float:
    """D(rho) = Q(rho) for rho <= rho_c else qmax."""
    return flux(fd, rho) if rho <= fd["rho_c"] else fd["qmax"]


def supply(fd: FD, rho: float) -> float:
    """Sup(rho) = qmax for rho <= rho_c else Q(rho)."""
    return fd["qmax"] if rho <= fd["rho_c"] else flux(fd, rho)


def godunov_flux(fd: FD, rho_left: float, rho_right: float) -> float:
    """F(rho_L, rho_R) = min{D(rho_L), Sup(rho_R)} (§3.2)."""
    return min(demand(fd, rho_left), supply(fd, rho_right))


def shock_speed(fd: FD, rho_left: float, rho_right: float) -> float:
    """Rankine-Hugoniot speed s = (Q(rho_R) - Q(rho_L)) / (rho_R - rho_L); rho_L upstream, rho_R downstream."""
    if rho_left == rho_right:
        raise ValueError("no discontinuity: rho_L == rho_R.")
    return (flux(fd, rho_right) - flux(fd, rho_left)) / (rho_right - rho_left)


def is_entropy_shock(rho_left: float, rho_right: float) -> bool:
    """For concave Q a shock is admissible only if rho_L < rho_R (§3.2)."""
    return rho_left < rho_right


# --------------------------------------------------------------------------- exact Riemann solution
def riemann_waves(fd: FD, rho_left: float, rho_right: float) -> list[dict[str, Any]]:
    """Wave structure of the Riemann problem (§3.2 table), ordered left to right.

    Each entry: {"type": "contact" | "shock" | "fan", "speed" or "speed_left"/"speed_right", "left", "right"}.
    Triangular FD: free->free contact at +vf, congested->congested contact at -w, free->congested shock,
    congested->free a fan made of the waves -w and +vf with the state rho_c (flow = qmax) in between.
    """
    _check_density(fd, rho_left)
    _check_density(fd, rho_right)
    if rho_left == rho_right:
        return []
    if fd["kind"] == "triangular":
        rc = fd["rho_c"]
        same_branch = (rho_left <= rc and rho_right <= rc) or (rho_left >= rc and rho_right >= rc)
        if rho_left < rho_right:
            kind = "contact" if same_branch else "shock"
            return [{"type": kind, "speed": shock_speed(fd, rho_left, rho_right), "left": rho_left, "right": rho_right}]
        if same_branch:
            return [{"type": "contact", "speed": shock_speed(fd, rho_left, rho_right), "left": rho_left,
                     "right": rho_right}]
        return [
            {"type": "contact", "speed": -fd["w"], "left": rho_left, "right": rc},
            {"type": "contact", "speed": fd["vf"], "left": rc, "right": rho_right},
        ]
    if rho_left < rho_right:
        return [{"type": "shock", "speed": shock_speed(fd, rho_left, rho_right), "left": rho_left, "right": rho_right}]
    return [{"type": "fan", "speed_left": characteristic_speed(fd, rho_left),
             "speed_right": characteristic_speed(fd, rho_right), "left": rho_left, "right": rho_right}]


def riemann_density(fd: FD, rho_left: float, rho_right: float, xi: float) -> float:
    """Exact density at similarity coordinate xi = (x - x0)/t."""
    waves = riemann_waves(fd, rho_left, rho_right)
    if not waves:
        return rho_left
    state = rho_left
    for wave in waves:
        if wave["type"] == "fan":
            if xi < wave["speed_left"]:
                return state
            if xi <= wave["speed_right"]:
                return 0.5 * fd["rho_j"] * (1.0 - xi / fd["vf"])
            state = wave["right"]
        else:
            if xi < wave["speed"]:
                return state
            state = wave["right"]
    return state


def riemann_cell_averages(
    fd: FD, rho_left: float, rho_right: float, x_edges: Sequence[float], t: float, x0: float
) -> list[float]:
    """Exact cell averages at time t > 0 of the Riemann solution with the discontinuity initially at x0."""
    if t <= 0:
        raise ValueError("t must be positive.")
    waves = riemann_waves(fd, rho_left, rho_right)
    # breakpoints (position) and piece descriptors: constant value or linear fan
    pieces: list[tuple[float, float, Any]] = []  # (x_start, x_end, ("c", value) | ("fan",))
    lo = -math.inf
    state = rho_left
    for wave in waves:
        if wave["type"] == "fan":
            xa, xb = x0 + wave["speed_left"] * t, x0 + wave["speed_right"] * t
            pieces.append((lo, xa, ("c", state)))
            pieces.append((xa, xb, ("fan",)))
            lo, state = xb, wave["right"]
        else:
            xs = x0 + wave["speed"] * t
            pieces.append((lo, xs, ("c", state)))
            lo, state = xs, wave["right"]
    pieces.append((lo, math.inf, ("c", state)))

    def integral(a: float, b: float) -> float:
        total = 0.0
        for p_lo, p_hi, desc in pieces:
            s, e = max(a, p_lo), min(b, p_hi)
            if e <= s:
                continue
            if desc[0] == "c":
                total += desc[1] * (e - s)
            else:  # rho = rho_j/2 (1 - (x - x0)/(vf t)) integrated exactly
                c = 0.5 * fd["rho_j"]
                total += c * ((e - s) - ((e - x0) ** 2 - (s - x0) ** 2) / (2.0 * fd["vf"] * t))
        return total

    return [integral(x_edges[i], x_edges[i + 1]) / (x_edges[i + 1] - x_edges[i]) for i in range(len(x_edges) - 1)]


def queue_tail_example(fd: FD, q_arrival_pcu_h: float, q_bottleneck_pcu_h: float, t_s: float) -> dict[str, float]:
    """Queue growing from a capacity bottleneck (§3.2 example (C)): state before = free flow with flow q_a, queue
    state rho_q = rho_j - q_b / w, shock speed s = (q_b - q_a)/(rho_q - rho_a); the tail moves back |s| t."""
    if fd["kind"] != "triangular":
        raise ValueError("triangular FD required.")
    qa, qb = q_arrival_pcu_h / 3600.0, q_bottleneck_pcu_h / 3600.0
    if not (0 < qb < qa <= fd["qmax"]):
        raise ValueError("need 0 < q_bottleneck < q_arrival <= qmax.")
    rho_a = qa / fd["vf"]
    rho_q = fd["rho_j"] - qb / fd["w"]
    s = (qb - qa) / (rho_q - rho_a)
    return {"rho_arrival_pcu_km": rho_a * 1000.0, "rho_queue_pcu_km": rho_q * 1000.0, "shock_speed_mps": s,
            "shock_speed_kmh": s * 3.6, "tail_displacement_m": -s * t_s,
            "discharge_wave_speed_mps": (fd["qmax"] - qb) / (fd["rho_c"] - rho_q)}


# --------------------------------------------------------------------------- CTM (Godunov) and time stepping
def cfl_number(fd: FD, dt_s: float, dx_m: float) -> float:
    """max(|Q'|) dt/dx over the FD: max(lambda, omega) for the triangle."""
    if dt_s <= 0 or dx_m <= 0:
        raise ValueError("dt and dx must be positive.")
    return max(fd["vf"], fd["w"]) * dt_s / dx_m


def ctm_substeps(
    h_s: float,
    cell_lengths_m: Sequence[float],
    max_speeds_mps: Sequence[float],
    *,
    dt_cap_s: float = 5.0,
    safety: float = 0.9,
    rollbacks: int = 0,
) -> dict[str, float]:
    """dt_c* = min{5 s, 0.9 min_i L_i / max(vf_i, w_i)}, n_sub = ceil(h/dt_c*), dt_c = h/n_sub (§3.3.1).

    Each rollback (R1) doubles n_sub, at most 3 times (x8).  ``max_speeds_mps`` holds max(vf_i, w_i) per cell.
    """
    if h_s <= 0 or len(cell_lengths_m) != len(max_speeds_mps) or not cell_lengths_m:
        raise ValueError("need h > 0 and aligned non-empty cell arrays.")
    if not 0 <= rollbacks <= 3:
        raise ValueError("at most 3 rollbacks (x8).")
    if any(L <= 0 for L in cell_lengths_m) or any(v <= 0 for v in max_speeds_mps):
        raise ValueError("lengths and speeds must be positive.")
    dt_star = min(dt_cap_s, safety * min(L / v for L, v in zip(cell_lengths_m, max_speeds_mps)))
    n_sub = math.ceil(h_s / dt_star - 1e-12) * (2**rollbacks)
    return {"dt_star_s": dt_star, "n_sub": n_sub, "dt_c_s": h_s / n_sub}


def _step_unvalidated(fd: FD, rho: Sequence[float], dx_m: float, dt_s: float, gl: float, gr: float) -> list[float]:
    """Godunov update n_i+ = n_i + y_in - y_out in density form, F = min{D(rho_L), Sup(rho_R)}, without density checks."""

    def demand_(a: float) -> float:
        if a > fd["rho_c"]:
            return fd["qmax"]
        return min(fd["vf"] * a, fd["qmax"]) if fd["kind"] == "triangular" else fd["vf"] * a * (1.0 - a / fd["rho_j"])

    def supply_(b: float) -> float:
        if b <= fd["rho_c"]:
            return fd["qmax"]
        return fd["w"] * (fd["rho_j"] - b) if fd["kind"] == "triangular" else fd["vf"] * b * (1.0 - b / fd["rho_j"])

    ext = [gl, *rho, gr]
    fl = [min(demand_(ext[i]), supply_(ext[i + 1])) for i in range(len(ext) - 1)]
    r = dt_s / dx_m
    return [rho[i] - r * (fl[i + 1] - fl[i]) for i in range(len(rho))]


def godunov_step(fd: FD, rho: Sequence[float], dx_m: float, dt_s: float, rho_ghost_left: float,
                 rho_ghost_right: float) -> list[float]:
    """One validated Godunov/CTM step (densities must lie in [0, rho_j]) with ghost states at both ends."""
    for v in (*rho, rho_ghost_left, rho_ghost_right):
        _check_density(fd, v)
    return _step_unvalidated(fd, rho, dx_m, dt_s, rho_ghost_left, rho_ghost_right)


def godunov_run(
    fd: FD,
    rho0: Sequence[float],
    dx_m: float,
    dt_s: float,
    n_steps: int,
    *,
    ghost_left: float | None = None,
    ghost_right: float | None = None,
    enforce_cfl: bool = True,
) -> dict[str, Any]:
    """Run ``n_steps`` Godunov steps; ghosts default to zero-gradient (copy of the end cells).

    ``enforce_cfl`` raises ``RuntimeError("E-SIM-004 ...")`` when CFL > 1 (INV-02); setting it False is only for
    demonstrating the instability of section 3.3.5 (mass stays conserved while the solution becomes meaningless;
    densities are then reported unclipped, so INV-06 must be evaluated on ``rho_min`` / ``rho_max``).
    """
    if n_steps < 0:
        raise ValueError("n_steps must be non-negative.")
    cfl = cfl_number(fd, dt_s, dx_m)
    if enforce_cfl and cfl > 1.0 + 1e-12:
        raise RuntimeError(f"E-SIM-004: CFL = {cfl:.4f} > 1")
    rho = [float(v) for v in rho0]
    if not rho:
        raise ValueError("rho0 must not be empty.")
    if enforce_cfl:
        for v in rho:
            _check_density(fd, v)
    rho_min, rho_max = min(rho), max(rho)
    for _ in range(n_steps):
        gl = rho[0] if ghost_left is None else ghost_left
        gr = rho[-1] if ghost_right is None else ghost_right
        rho = _step_unvalidated(fd, rho, dx_m, dt_s, gl, gr)
        rho_min, rho_max = min(rho_min, min(rho)), max(rho_max, max(rho))
    return {"rho": rho, "mass_pcu": math.fsum(rho) * dx_m, "rho_min": rho_min, "rho_max": rho_max, "cfl": cfl,
            "n_steps": n_steps}
