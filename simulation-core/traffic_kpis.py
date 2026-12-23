"""DOC-02 §3.9 -- quantities derived from the CTM state (mathematical definitions; business KPI names live in [07]).

Cell ``i`` has ``n_i`` PCU, ``lanes_i`` lanes and length ``L_i`` m, so ``rho_i = n_i / (lanes_i L_i)`` [PCU/m/lane].

======================  ======================================================  ==========  =======
function                definition                                              unit        KPI
======================  ======================================================  ==========  =======
``cell_speed``          vf if rho <= rho_crit else max{v_min, w (rho_j-rho)/rho}  m/s         KPI-06
``edge_travel_time``    tau_e = sum L_i / v_i                                   s           DAT-TRF-05
``queue_length``        contiguous length from the edge end with rho > rho_crit m           KPI-10
``spillback``           queue_e >= 0.95 L_e                                     0/1         KPI-10
``tts``                 sum_k sum_i n_i^k dt_c  (+ origin wait, reported apart) PCU s       KPI-05
``ttd``                 sum_k sum_i y_{i->i+1}^k L_i                            PCU m       KPI-04
``cell_delay``          TTS_cell - sum y L_i / vf_i                             PCU s       KPI-01
``mean_network_speed``  TTD / TTS_cell                                          m/s         KPI-06
``experienced_time``    tau_p(t0): t_{k+1} = t_k + tau_{e_k}(t_k)               s           KPI-02/03
``tti``                 sum d tau / sum d tau0                                  -           KPI-03
``macro_emissions``     sum_k EF_k(v_i) (L_i/1000) (s_k y_i / PCE)              g           KPI-13
``vsp``                 v [1.1 a + 9.81 grade + 0.132] + 0.000302 v^3           kW/tonne    KPI-13
======================  ======================================================  ==========  =======

``y_{i->i+1}^k`` is the PCU *count* moved across the cell boundary during step ``k`` (not a rate).  ``v_min = 0.5 m/s`` and
``theta_spill = 0.95`` are U parameters; the emission-factor table (DAT-PRM-11) is U and must be supplied by the caller --
no numbers are invented here, and the result is always labelled ``"proxy"``.  Fail-closed: negative / non-finite inputs and
densities above the jam density raise ``ValueError``.
"""

from __future__ import annotations

import math
from typing import Mapping, Sequence

__all__ = [
    "V_MIN_MPS",
    "THETA_SPILL",
    "cell_density",
    "cell_speed",
    "edge_travel_time",
    "queue_length",
    "spillback",
    "tts",
    "ttd",
    "cell_delay",
    "mean_network_speed",
    "experienced_time",
    "tti",
    "signal_delay_addition",
    "speed_group_ef",
    "macro_emissions",
    "vsp",
]

V_MIN_MPS = 0.5  # U
THETA_SPILL = 0.95  # U


def _f(x: float, name: str, *, positive: bool = False) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name} must be a real number")
    v = float(x)
    if not math.isfinite(v) or v < 0.0 or (positive and v == 0.0):
        raise ValueError(f"{name} must be finite and {'> 0' if positive else '>= 0'}")
    return v


def cell_density(n_pcu: float, lanes: float, length_m: float) -> float:
    """``rho = n / (lanes L)`` [PCU/m/lane]."""
    return _f(n_pcu, "n") / (_f(lanes, "lanes", positive=True) * _f(length_m, "length_m", positive=True))


def cell_speed(
    rho: float,
    rho_crit: float,
    vf_mps: float,
    w_mps: float,
    rho_jam: float,
    *,
    v_min: float = V_MIN_MPS,
) -> float:
    """Cell speed: ``vf`` in free flow, ``max{v_min, w (rho_j - rho)/rho}`` when congested (§3.9)."""
    r, rc, vf, w, rj = _f(rho, "rho"), _f(rho_crit, "rho_crit", positive=True), _f(vf_mps, "vf", positive=True), _f(w_mps, "w", positive=True), _f(rho_jam, "rho_jam", positive=True)
    vmin = _f(v_min, "v_min", positive=True)
    if rc >= rj:
        raise ValueError("rho_crit must be below rho_jam")
    if r > rj * (1.0 + 1e-12):
        raise ValueError("density exceeds the jam density")
    if r <= rc:
        return vf
    return max(vmin, w * (rj - min(r, rj)) / r)


def edge_travel_time(lengths_m: Sequence[float], speeds_mps: Sequence[float]) -> float:
    """``tau_e = sum_i L_i / v_i`` (instantaneous, not experienced)."""
    if len(lengths_m) != len(speeds_mps) or not lengths_m:
        raise ValueError("lengths and speeds must be non-empty and aligned")
    return math.fsum(_f(L, "L", positive=True) / _f(v, "v", positive=True) for L, v in zip(lengths_m, speeds_mps))


def queue_length(rho: Sequence[float], rho_crit: Sequence[float], lengths_m: Sequence[float]) -> float:
    """Length of the contiguous congested run counted from the **end** of the edge (cells listed upstream -> downstream)."""
    if not (len(rho) == len(rho_crit) == len(lengths_m)) or not rho:
        raise ValueError("rho, rho_crit and lengths must be non-empty and aligned")
    total = 0.0
    for r, rc, L in zip(reversed(rho), reversed(rho_crit), reversed(lengths_m)):
        if _f(r, "rho") > _f(rc, "rho_crit", positive=True):
            total += _f(L, "L", positive=True)
        else:
            break
    return total


def spillback(queue_m: float, edge_length_m: float, theta: float = THETA_SPILL) -> bool:
    """``queue_e >= theta L_e`` (KPI-10 spillback indicator)."""
    th = _f(theta, "theta", positive=True)
    if th > 1.0:
        raise ValueError("theta must lie in (0, 1]")
    return _f(queue_m, "queue") >= th * _f(edge_length_m, "edge length", positive=True)


def tts(n_history: Sequence[Sequence[float]], dt_c_s: float, *, origin_wait_pcu_s: float = 0.0, mean_pce: float | None = None) -> dict[str, float]:
    """``TTS = sum_k sum_i n_i^k dt_c`` [PCU s]; the virtual-origin waiting is reported separately; ``mean_pce`` converts to
    vehicle-hours (``TTS / (3600 PCE-bar)``)."""
    dt = _f(dt_c_s, "dt_c", positive=True)
    s = math.fsum(_f(n, "n") for row in n_history for n in row) * dt
    out = {"tts_cells_pcu_s": s, "origin_wait_pcu_s": _f(origin_wait_pcu_s, "origin wait")}
    if mean_pce is not None:
        out["tts_cells_veh_h"] = s / (3600.0 * _f(mean_pce, "mean PCE", positive=True))
    return out


def ttd(y_history: Sequence[Sequence[float]], lengths_m: Sequence[float]) -> float:
    """``TTD = sum_k sum_i y_{i->i+1}^k L_i`` [PCU m]; every crossing of a cell boundary counts one cell length."""
    total = 0.0
    for row in y_history:
        if len(row) != len(lengths_m):
            raise ValueError("every y row needs one entry per cell")
        total += math.fsum(_f(y, "y") * _f(L, "L", positive=True) for y, L in zip(row, lengths_m))
    return total


def cell_delay(tts_cells_pcu_s: float, y_history: Sequence[Sequence[float]], lengths_m: Sequence[float], vf_mps: Sequence[float]) -> float:
    """In-cell delay ``TTS_cell - sum_k sum_i y_{i->i+1}^k L_i / vf_i`` [PCU s] (add origin and signal delay separately)."""
    if len(vf_mps) != len(lengths_m):
        raise ValueError("vf and lengths must be aligned")
    free = 0.0
    for row in y_history:
        if len(row) != len(lengths_m):
            raise ValueError("every y row needs one entry per cell")
        free += math.fsum(_f(y, "y") * _f(L, "L", positive=True) / _f(v, "vf", positive=True) for y, L, v in zip(row, lengths_m, vf_mps))
    return _f(tts_cells_pcu_s, "TTS") - free


def mean_network_speed(ttd_pcu_m: float, tts_cells_pcu_s: float) -> float:
    """``TTD / TTS_cell`` [m/s]: distance-weighted network speed."""
    return _f(ttd_pcu_m, "TTD") / _f(tts_cells_pcu_s, "TTS", positive=True)


def experienced_time(
    edge_times: Mapping[object, Sequence[float]],
    route: Sequence[object],
    t0_s: float,
    dt_s: float,
    *,
    t_start_s: float = 0.0,
) -> dict[str, object]:
    """Experienced travel time ``tau_p(t0) = sum_k tau_{e_k}(t_k)`` with ``t_{k+1} = t_k + tau_{e_k}(t_k)`` (§3.9).

    ``edge_times[e]`` is the piecewise-constant series ``tau_e`` on windows ``[t_start + j dt, t_start + (j+1) dt)``; a time
    beyond the last window raises (no silent extrapolation).  Returns the total, the arrival times and the window indices.
    """
    dt = _f(dt_s, "dt", positive=True)
    t = _f(t0_s, "t0")
    t_begin = _f(t_start_s, "t_start")
    if t < t_begin:
        raise ValueError("t0 is earlier than the first window")
    arrivals = [t]
    windows: list[int] = []
    for e in route:
        series = edge_times[e]
        j = int(math.floor((t - t_begin) / dt + 1e-12))
        if j >= len(series):
            raise ValueError(f"time {t} s is beyond the series of edge {e!r}")
        tau = _f(series[j], "tau_e", positive=True)
        windows.append(j)
        t += tau
        arrivals.append(t)
    return {"time_s": t - arrivals[0], "arrival_times_s": arrivals, "windows": windows}


def tti(demands: Sequence[float], tau_s: Sequence[float], tau_free_s: Sequence[float]) -> float:
    """``TTI = sum d_od tau_od / sum d_od tau0_od`` (>= 1 when tau >= tau0)."""
    if not (len(demands) == len(tau_s) == len(tau_free_s)) or not demands:
        raise ValueError("demands, tau and tau0 must be non-empty and aligned")
    num = math.fsum(_f(d, "d") * _f(t, "tau") for d, t in zip(demands, tau_s))
    den = math.fsum(_f(d, "d") * _f(t, "tau0", positive=True) for d, t in zip(demands, tau_free_s))
    if den <= 0.0:
        raise ValueError("no demand")
    return num / den


def signal_delay_addition(webster_d1_s: float, saturation_x: float) -> float:
    """Average-mode signal delay (§3.9, last paragraph): add the uniform delay ``d1`` only for edges with ``X_e < 1``; for
    ``X_e >= 1`` the CTM queue already carries the delay (no double count)."""
    return _f(webster_d1_s, "d1") if _f(saturation_x, "X_e") < 1.0 else 0.0


def speed_group_ef(table: Sequence[tuple[float, float]], v_mps: float) -> float:
    """Emission factor [g/km] from a speed-group table ``[(upper_speed_mps, EF), ...]`` sorted by speed (DAT-PRM-11, U): the
    first group whose upper bound is ``>= v``; a speed above the last bound uses the last group (reported by the caller)."""
    if not table:
        raise ValueError("empty emission-factor table")
    ups = [_f(u, "upper bound", positive=True) for u, _ in table]
    if any(b <= a for a, b in zip(ups, ups[1:])):
        raise ValueError("speed groups must be strictly increasing")
    v = _f(v_mps, "v")
    for (u, ef) in table:
        if v <= u:
            return _f(ef, "EF")
    return _f(table[-1][1], "EF")


def macro_emissions(
    classes: Sequence[Mapping[str, object]],
    v_cell_mps: float,
    length_m: float,
    y_pcu: float,
    mean_pce: float,
) -> dict[str, object]:
    """``Delta E_i = sum_k EF_k(v_i) (L_i/1000) (s_k y_i / PCE-bar)`` [g].

    ``classes`` = ``[{"share": s_k, "ef": callable(v) -> g/km | table}, ...]`` with ``sum s_k = 1`` (checked).  The result is a
    proxy (EF table is U) and ignores acceleration emissions (Jensen: biased low in stop-and-go).
    """
    shares = [_f(c["share"], "share") for c in classes]  # type: ignore[arg-type]
    if not classes or abs(math.fsum(shares) - 1.0) > 1e-9:
        raise ValueError("class shares must sum to one")
    L_km = _f(length_m, "length_m", positive=True) / 1000.0
    veh = _f(y_pcu, "y") / _f(mean_pce, "mean PCE", positive=True)
    total = 0.0
    for c, s in zip(classes, shares):
        ef = c["ef"]
        e = ef(v_cell_mps) if callable(ef) else speed_group_ef(ef, v_cell_mps)  # type: ignore[arg-type]
        total += _f(e, "EF") * L_km * s * veh
    return {"grams": total, "label": "proxy"}


def vsp(v_mps: float, a_mps2: float, grade: float = 0.0) -> float:
    """Vehicle-specific power [kW/tonne] (Jimenez-Palacios 1999, light petrol car; T):
    ``VSP = v [1.1 a + 9.81 grade + 0.132] + 0.000302 v^3``."""
    v = _f(v_mps, "v")
    for name, x in (("a", a_mps2), ("grade", grade)):
        if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(float(x)):
            raise ValueError(f"{name} must be finite")
    return v * (1.1 * float(a_mps2) + 9.81 * float(grade) + 0.132) + 0.000302 * v**3
