"""MOD-TRFM: microscopic IDM car-following and MOBIL lane change (§3.7).

IDM (Treiber-Hennecke-Helbing): exact formulas from the spec, including the
s* gap, equilibrium spacing/density, semi-implicit Euler integration with
dt_mu = 0.5 s and emergency deceleration clamp b_max.

MOBIL: safety criterion a_tilde_n >= -b_safe and incentive
(a_tilde_c - a_c) + p * [(a_tilde_n - a_n) + (a_tilde_o - a_o)] > a_th + a_bias.

All parameters are U/placeholder pending calibration (ASM-13).

Batch 16/17 audit (DOC-02 3.7): the IDM formulas, the equilibrium table and the semi-implicit step reproduce the doc's
worked examples; ``mobil_lane_change`` did NOT (the new follower's acceleration *before* the change used the subject as its
leader instead of the target-lane leader, the old follower's acceleration *after* the change dropped the subject's length,
and there was no T_lc lock-out).  It is rewritten below; ``idm_equilibrium_spacing`` no longer clamps silently at v >= v0.
The macro<->micro flux matching of 3.7.3 lives in ``microzone.py``.
"""

from __future__ import annotations

import math
from typing import Any, Mapping

VALIDITY_LABEL = {
    "label": "OUTSIDE_VALIDITY_DOMAIN",
    "code": "E-SIM-012",
    "reason": "IDM/MOBIL is not validated for mixed motorcycle flow (ASM-13); every micro result carries this label until validated",
}

# DAT-PRM-01 domains (closed intervals; delta is fixed at 4).  Starting values are U.
IDM_DOMAIN = {"T": (0.8, 2.0), "a": (0.5, 2.5), "b": (1.0, 3.0), "s0": (1.0, 3.0), "l_veh": (3.0, 12.0), "b_max": (6.0, 10.0)}
DEFAULT_MOBIL = {"p": 0.3, "b_safe": 4.0, "a_th": 0.1, "a_bias": 0.0, "t_lc": 3.0}  # DAT-PRM-02
DT_MU_MAX_S = 1.0  # Delta t_mu <= 1 s (smaller than the reaction time)


DEFAULT_IDM = {
    "v0": 13.9,      # m/s desired speed
    "T": 1.2,        # s safe time headway
    "a": 1.2,        # m/s^2 max accel
    "b": 1.8,        # m/s^2 comfortable decel
    "s0": 2.0,       # m min gap at standstill
    "delta": 4.0,    # accel exponent
    "l_veh": 5.0,    # m vehicle length
    "b_max": 9.0,    # m/s^2 emergency decel clamp
}


def idm_acceleration(
    v: float,
    v_lead: float,
    gap: float,
    params: dict[str, float] | None = None,
) -> float:
    """IDM acceleration for follower at speed v behind leader at v_lead.

    gap is the front-to-rear spacing s in metres (inf = free road).
    Returns acceleration clamped below by -b_max.
    """
    p = {**DEFAULT_IDM, **(params or {})}
    dv = v - v_lead
    if math.isinf(gap):
        s_star = p["s0"] + max(0.0, v * p["T"])
        s_term = 0.0
    else:
        s_star = p["s0"] + max(
            0.0, v * p["T"] + v * dv / (2.0 * math.sqrt(p["a"] * p["b"]))
        )
        s_term = (s_star / gap) ** 2 if gap > 0 else float("inf")
    accel = p["a"] * (1.0 - (v / p["v0"]) ** p["delta"] - s_term)
    return max(-p["b_max"], accel)


def idm_equilibrium_spacing(v: float, params: dict[str, float] | None = None) -> float:
    """Equilibrium gap s_e(v) = (s0 + vT)/sqrt(1 - (v/v0)^delta) where the IDM acceleration is zero.

    s_e(v0) = +inf (no finite gap gives equilibrium at the desired speed) and v > v0 has no equilibrium: it raises instead of
    returning the garbage that the old ``max(1e-12, .)`` clamp produced.
    """
    p = {**DEFAULT_IDM, **(params or {})}
    if not math.isfinite(v) or v < 0.0:
        raise ValueError("v must be finite and >= 0")
    if v > p["v0"]:
        raise ValueError("no IDM equilibrium above the desired speed v0")
    if v == p["v0"]:
        return math.inf
    return (p["s0"] + v * p["T"]) / math.sqrt(1.0 - (v / p["v0"]) ** p["delta"])


def idm_equilibrium_flow(v: float, params: dict[str, float] | None = None) -> float:
    """Equilibrium flow per lane in veh/h at speed v: q_e = v/(s_e + l_veh) (0 at v = v0)."""
    p = {**DEFAULT_IDM, **(params or {})}
    s_e = idm_equilibrium_spacing(v, p)
    return v / (s_e + p["l_veh"]) * 3600.0


def idm_jam_density(params: dict[str, float] | None = None) -> float:
    """Jam density in veh/km: 1/(s0 + l_veh)."""
    p = {**DEFAULT_IDM, **(params or {})}
    return 1000.0 / (p["s0"] + p["l_veh"])


def idm_step(
    v: float,
    x: float,
    v_lead: float,
    gap: float,
    dt: float = 0.5,
    params: dict[str, float] | None = None,
) -> tuple[float, float]:
    """One semi-implicit Euler step; returns (v_new, x_new)."""
    if dt <= 0:
        raise ValueError("dt must be positive.")
    a = idm_acceleration(v, v_lead, gap, params)
    v_new = max(0.0, v + a * dt)
    return v_new, x + v_new * dt


def idm_param_violations(params: Mapping[str, float] | None = None, v_f_max: float | None = None) -> list[str]:
    """Violations of the DAT-PRM-01 domains (empty list = valid): v0 in (3, v_f_max], delta == 4, the rest in IDM_DOMAIN."""
    p = {**DEFAULT_IDM, **(params or {})}
    out: list[str] = []
    for k, (lo, hi) in IDM_DOMAIN.items():
        if not (math.isfinite(p[k]) and lo <= p[k] <= hi):
            out.append(f"{k}={p[k]} outside [{lo}, {hi}]")
    if not (math.isfinite(p["v0"]) and p["v0"] > 3.0 and (v_f_max is None or p["v0"] <= v_f_max)):
        out.append(f"v0={p['v0']} outside (3, {v_f_max if v_f_max is not None else 'v_f,max'}]")
    if p["delta"] != 4:
        out.append(f"delta={p['delta']} must be 4 (fixed, T)")
    return out


def idm_s_star(v: float, v_lead: float, params: Mapping[str, float] | None = None) -> float:
    """Desired dynamic gap s* = s0 + max(0, vT + v dv / (2 sqrt(ab))), dv = v - v_lead (the doc's table: 14.000 and 24.206)."""
    p = {**DEFAULT_IDM, **(params or {})}
    return p["s0"] + max(0.0, v * p["T"] + v * (v - v_lead) / (2.0 * math.sqrt(p["a"] * p["b"])))


def idm_equilibrium_speed(spacing: float, params: Mapping[str, float] | None = None) -> float:
    """Inverse of s_e: the speed v in [0, v0) with s_e(v) = spacing (bisection; s_e is strictly increasing from s0 to +inf).

    spacing <= s0 returns 0.  Used for the insertion speed v_ins = equilibrium speed of the last macro cell (3.7.3).
    """
    p = {**DEFAULT_IDM, **(params or {})}
    if not (spacing > 0.0) or math.isnan(spacing):
        raise ValueError("spacing must be positive")
    if spacing <= p["s0"]:
        return 0.0
    if math.isinf(spacing):
        return p["v0"]
    lo, hi = 0.0, p["v0"]
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if idm_equilibrium_spacing(mid, p) < spacing:
            lo = mid
        else:
            hi = mid
        if hi - lo <= 1e-15 * p["v0"]:
            break
    return 0.5 * (lo + hi)


def idm_max_equilibrium_flow(params: Mapping[str, float] | None = None) -> dict[str, float]:
    """Capacity of the IDM fundamental diagram: max_v q_e(v) [veh/h/lane] and the speed that attains it (doc: 1698.1 at 9.27 m/s).

    q_e(v) = v/(s_e(v)+l) rises from 0 to a single maximum and returns to 0 at v0: golden-section search (200 iterations).
    """
    p = {**DEFAULT_IDM, **(params or {})}
    lo, hi = 0.0, p["v0"]
    g = (math.sqrt(5.0) - 1.0) / 2.0
    c, d = hi - g * (hi - lo), lo + g * (hi - lo)
    fc, fd = idm_equilibrium_flow(c, p), idm_equilibrium_flow(d, p)
    for _ in range(200):
        if fc < fd:
            lo, c, fc = c, d, fd
            d = lo + g * (hi - lo)
            fd = idm_equilibrium_flow(d, p)
        else:
            hi, d, fd = d, c, fc
            c = hi - g * (hi - lo)
            fc = idm_equilibrium_flow(c, p)
        if hi - lo < 1e-13:
            break
    v_star = 0.5 * (lo + hi)
    return {"q_max_veh_h": idm_equilibrium_flow(v_star, p), "v_star": v_star}


def macro_consistency(
    params: Mapping[str, float] | None,
    q_max_macro_h: float,
    rho_j_macro_km: float,
    tol: float = 0.10,
) -> dict[str, Any]:
    """Preflight of 3.7.1 (U): q_e^max and rho_j^IDM must lie within +-10 % of the CTM q_max and rho_j of the same road class.

    Otherwise the zone boundary creates a spurious bottleneck => E-SIM-012.  Doc example: -5.7 % and -4.8 % against 1800 PCU/h
    and 150 PCU/km.  (Per lane; macro values in PCU, the micro vehicles here are cars.)
    """
    if not (q_max_macro_h > 0.0 and rho_j_macro_km > 0.0 and tol > 0.0):
        raise ValueError("macro capacity, jam density and tolerance must be positive")
    q = idm_max_equilibrium_flow(params)["q_max_veh_h"]
    rho_j = idm_jam_density(dict(params) if params is not None else None)
    dq, dr = q / q_max_macro_h - 1.0, rho_j / rho_j_macro_km - 1.0
    ok = abs(dq) <= tol and abs(dr) <= tol
    return {"ok": ok, "q_max_idm": q, "rho_j_idm": rho_j, "rel_dev_q": dq, "rel_dev_rho_j": dr, "tol": tol, "code": None if ok else "E-SIM-012"}


def _idm_for_mobil(v: float, v_lead: float, gap: float, params: Mapping[str, float] | None = None) -> float:
    return idm_acceleration(v, v_lead, gap, dict(params) if params is not None else None)


def mobil_lane_change(
    *,
    v: float,
    # current lane: leader and the *old follower* (o)
    lead_v: float,
    lead_gap: float,
    follower_v: float,
    follower_gap: float,
    # target lane: leader and the *new follower* (n); gaps are front-to-rear and measured from the subject's position
    t_lead_v: float,
    t_lead_gap: float,
    t_follower_v: float,
    t_follower_gap: float,
    p: float = 0.3,
    b_safe: float = 4.0,
    a_th: float = 0.1,
    a_bias: float = 0.0,
    l_veh: float | None = None,
    idm_params: Mapping[str, float] | None = None,
    time_since_last_change: float | None = None,
    t_lc: float = 3.0,
) -> dict[str, Any]:
    """MOBIL (DOC-02 3.7.2): safety a~_n >= -b_safe, incentive (a~_c - a_c) + p[(a~_n - a_n) + (a~_o - a_o)] > a_th (+ a_bias).

    Notation of the doc: c = subject, n = NEW follower (target lane), o = OLD follower (current lane); ``a`` before and ``a~`` after.
    A missing neighbour is ``math.inf`` in its gap (no leader = free road; no follower contributes 0 and cannot be endangered).

    * a_n   : the new follower behind the (future) subject, *before* the change: its leader is the target-lane leader, at the gap
              t_follower_gap + l_veh + t_lead_gap.
    * a~_n  : the same follower *after* the change: its leader is the subject, at t_follower_gap.
    * a_o   : the old follower before: its leader is the subject, at follower_gap.
    * a~_o  : the old follower after: its leader becomes the old leader, at follower_gap + l_veh + lead_gap.
    Doc example (v=10; leaders 8 m/s @15 m and 11 m/s @40 m; followers 10 m/s @20 m): a_c = -1.4298, a~_c = 0.7943, a_n = 0.8466,
    a~_n = 0.2905, a_o = 0.2905, a~_o = 0.5539, incentive 2.1363.

    ``time_since_last_change < t_lc`` blocks the change (lock-out T_lc).  Non-positive gaps in the target lane are "no room".
    """
    ip = {**DEFAULT_IDM, **(idm_params or {})}
    ln = float(ip["l_veh"] if l_veh is None else l_veh)
    inf = math.inf

    def total(gap_a: float, gap_b: float) -> float:
        return inf if (math.isinf(gap_a) or math.isinf(gap_b)) else gap_a + ln + gap_b

    has_n = not math.isinf(t_follower_gap)
    has_o = not math.isinf(follower_gap)
    a_c = _idm_for_mobil(v, lead_v, lead_gap, ip)
    a_c_t = _idm_for_mobil(v, t_lead_v, t_lead_gap, ip)
    if has_n:
        a_n = _idm_for_mobil(t_follower_v, t_lead_v, total(t_follower_gap, t_lead_gap), ip)
        a_n_t = _idm_for_mobil(t_follower_v, v, t_follower_gap, ip)
    else:
        a_n = a_n_t = 0.0
    if has_o:
        a_o = _idm_for_mobil(follower_v, v, follower_gap, ip)
        a_o_t = _idm_for_mobil(follower_v, lead_v, total(follower_gap, lead_gap), ip)
    else:
        a_o = a_o_t = 0.0

    no_room = t_lead_gap <= 0.0 or t_follower_gap <= 0.0
    safety = (not no_room) and (a_n_t >= -b_safe)
    incentive = (a_c_t - a_c) + p * ((a_n_t - a_n) + (a_o_t - a_o))
    threshold = a_th + a_bias
    locked = time_since_last_change is not None and time_since_last_change < t_lc
    change = bool(safety and (not locked) and incentive > threshold)
    reason = "locked" if locked else "no_room" if no_room else "unsafe" if not safety else "incentive" if change else "no_gain"
    return {
        "change_lane": change,
        "safety_ok": bool(safety),
        "incentive": incentive,
        "threshold": threshold,
        "reason": reason,
        "accels": {
            "a_c": a_c, "a_c_target": a_c_t,
            "a_n": a_n, "a_n_target": a_n_t,
            "a_o": a_o, "a_o_target": a_o_t,
        },
        "validity": VALIDITY_LABEL,
    }
