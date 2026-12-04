"""MOD-TRFM: microscopic IDM car-following and MOBIL lane change (§3.7).

IDM (Treiber-Hennecke-Helbing): exact formulas from the spec, including the
s* gap, equilibrium spacing/density, semi-implicit Euler integration with
dt_mu = 0.5 s and emergency deceleration clamp b_max.

MOBIL: safety criterion a_tilde_n >= -b_safe and incentive
(a_tilde_c - a_c) + p * [(a_tilde_n - a_n) + (a_tilde_o - a_o)] > a_th + a_bias.

All parameters are U/placeholder pending calibration (ASM-13).
"""

from __future__ import annotations

import math
from typing import Any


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
    """Equilibrium gap s_e(v) where IDM acceleration is zero."""
    p = {**DEFAULT_IDM, **(params or {})}
    denom = math.sqrt(max(1e-12, 1.0 - (v / p["v0"]) ** p["delta"]))
    return (p["s0"] + v * p["T"]) / denom


def idm_equilibrium_flow(v: float, params: dict[str, float] | None = None) -> float:
    """Equilibrium flow per lane in veh/h at speed v."""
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


def _idm_for_mobil(v: float, v_lead: float, gap: float) -> float:
    return idm_acceleration(v, v_lead, gap)


def mobil_lane_change(
    *,
    v: float,
    # current lane
    lead_v: float,
    lead_gap: float,
    follower_v: float,
    follower_gap: float,
    # target lane
    t_lead_v: float,
    t_lead_gap: float,
    t_follower_v: float,
    t_follower_gap: float,
    p: float = 0.3,
    b_safe: float = 4.0,
    a_th: float = 0.1,
    a_bias: float = 0.0,
) -> dict[str, Any]:
    """MOBIL incentive/safety check; returns decision plus diagnostics."""
    # Accelerations before the change (current lane)
    a_c = _idm_for_mobil(v, lead_v, lead_gap)
    a_n = _idm_for_mobil(follower_v, v, follower_gap)  # old follower behind us
    a_o = _idm_for_mobil(t_follower_v, v, t_follower_gap)  # new follower behind us
    # Hypothetical accelerations after moving to target lane
    a_c_t = _idm_for_mobil(v, t_lead_v, t_lead_gap)
    a_n_t = _idm_for_mobil(t_follower_v, t_lead_v if math.isinf(t_lead_gap) else v, t_follower_gap)
    # new follower's leader becomes our old position at speed v with gap t_follower_gap
    a_n_t = _idm_for_mobil(t_follower_v, v, t_follower_gap)
    # old follower loses its leader: leader becomes old lead at gap+follower_gap approx
    old_lead_gap_after = lead_gap + follower_gap if not (math.isinf(lead_gap) or math.isinf(follower_gap)) else float("inf")
    a_o_t = _idm_for_mobil(follower_v, lead_v, old_lead_gap_after)

    safety = a_n_t >= -b_safe
    incentive = (a_c_t - a_c) + p * ((a_n_t - a_n) + (a_o_t - a_o))
    change = safety and incentive > a_th + a_bias
    return {
        "change_lane": change,
        "safety_ok": safety,
        "incentive": incentive,
        "threshold": a_th + a_bias,
        "accels": {
            "a_c": a_c, "a_c_target": a_c_t,
            "a_n": a_n, "a_n_target": a_n_t,
            "a_o": a_o, "a_o_target": a_o_t,
        },
        "note": "MOBIL simplified: instant lane change, no mandatory cooldown T_lc.",
    }
