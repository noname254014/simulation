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


def idm_equilibrium_speed_at_density(
    k_per_m_lane: float, params: dict[str, float] | None = None
) -> float | None:
    """IDM equilibrium speed (m/s) at density k veh/m/lane, or None if jammed.

    Inverts s_e(v) = 1/k - l_veh by bisection on v in [0, v0]; returns None
    when the spacing is below the standstill gap s0 (physically infeasible).
    """
    p = {**DEFAULT_IDM, **(params or {})}
    if k_per_m_lane <= 0:
        return float(p["v0"])
    spacing = 1.0 / k_per_m_lane - float(p["l_veh"])
    if spacing < float(p["s0"]):
        return None  # denser than IDM jam density
    lo, hi = 0.0, float(p["v0"])
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if idm_equilibrium_spacing(mid, p) < spacing:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def ctm_speed_at_density(
    k_per_m_lane: float,
    free_speed_mps: float,
    capacity_pcu_per_hour_per_lane: float,
    jam_pcu_per_km_per_lane: float,
) -> float:
    """CTM triangular speed (m/s) at density k veh/m/lane (§2 fundamental diagram).

    Mirrors simulator._cell_speed_kmh with speed_factor=capacity_factor=1,
    including its 0.5 m/s floor on the congested branch.
    """
    vf = float(free_speed_mps)
    cap_s = float(capacity_pcu_per_hour_per_lane) / 3600.0
    k_jam = float(jam_pcu_per_km_per_lane) / 1000.0
    k_crit = cap_s / vf
    if k_per_m_lane <= k_crit:
        return vf
    w = cap_s / max(1e-12, k_jam - k_crit)
    return max(0.5, w * (k_jam - k_per_m_lane) / max(k_per_m_lane, 1e-12))


def compare_fundamental_diagrams(
    link: dict[str, Any],
    n_points: int = 9,
    idm_params: dict[str, float] | None = None,
) -> dict[str, Any]:
    """Compare CTM triangular FD vs IDM equilibrium FD on one link (§3.7↔§2).

    Samples densities as fractions of the CTM jam density, computes both
    speeds, and reports per-point and summary discrepancies. This is a
    diagnostic consistency check between the macro and micro models —
    NOT a calibration; all parameters remain U/synthetic.
    """
    if n_points < 3:
        raise ValueError("n_points must be >= 3.")
    vf = float(link["free_speed_mps"])
    cap = float(link["capacity_pcu_per_hour_per_lane"])
    k_jam_ctm = float(link["jam_density_pcu_per_km_per_lane"]) / 1000.0
    k_jam_idm = 1.0 / (
        float((idm_params or {}).get("s0", DEFAULT_IDM["s0"]))
        + float((idm_params or {}).get("l_veh", DEFAULT_IDM["l_veh"]))
    )
    k_max = min(k_jam_ctm, k_jam_idm) * 0.98
    rows = []
    for i in range(n_points):
        frac = 0.05 + 0.9 * i / (n_points - 1)
        k = frac * k_max
        v_ctm = ctm_speed_at_density(k, vf, cap, k_jam_ctm * 1000.0)
        v_idm = idm_equilibrium_speed_at_density(k, idm_params)
        rows.append(
            {
                "density_pcu_per_km_per_lane": round(k * 1000.0, 3),
                "v_ctm_mps": round(v_ctm, 4),
                "v_idm_mps": None if v_idm is None else round(v_idm, 4),
                "abs_diff_mps": None if v_idm is None else round(abs(v_ctm - v_idm), 4),
                "rel_diff": (
                    None
                    if v_idm is None or v_ctm <= 0
                    else round(abs(v_ctm - v_idm) / v_ctm, 4)
                ),
            }
        )
    diffs = [r["abs_diff_mps"] for r in rows if r["abs_diff_mps"] is not None]
    return {
        "link_id": link["id"],
        "link_name": link.get("name", link["id"]),
        "lanes": link.get("lanes"),
        "free_speed_mps": vf,
        "k_jam_ctm_pcu_per_km_per_lane": round(k_jam_ctm * 1000.0, 3),
        "k_jam_idm_pcu_per_km_per_lane": round(k_jam_idm * 1000.0, 3),
        "k_crit_ctm_pcu_per_km_per_lane": round(
            (cap / 3600.0) / vf * 1000.0, 3
        ),
        "points": rows,
        "max_abs_diff_mps": max(diffs) if diffs else None,
        "mean_abs_diff_mps": (sum(diffs) / len(diffs)) if diffs else None,
        "validity": "synthetic_U",
        "note": "Macro-micro FD consistency diagnostic only; IDM params "
        "are U placeholders not calibrated to the CTM link parameters.",
    }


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


def simulate_platoon(
    n_vehicles: int,
    link_length_m: float,
    duration_s: float,
    leader_speed_mps: float | list[float],
    dt: float = 0.5,
    spacing_m: float | None = None,
    params: dict[str, float] | None = None,
    detector_x_m: float | None = None,
    leader_start_m: float | None = None,
) -> dict[str, Any]:
    """Single-lane IDM platoon simulation on a fixed-length link (§3.7).

    Vehicle 0 is the prescribed leader moving at `leader_speed_mps`
    (constant or per-step profile, m/s). Followers integrate IDM with
    semi-implicit Euler at `dt` (default 0.5 s per spec). Vehicles are
    initialized in equilibrium spacing at the leader speed; spacing_m
    overrides the initial bumper gap.

    A vehicle "exits" when its front passes link_length_m and is removed.
    detector_x_m (default: 90% of link length) counts front crossings to
    estimate downstream flow in veh/h. Overlap steps (gap < 0) are counted
    per the spec's numerical-incident rule.

    Returns per-step series plus summary; all parameters U/synthetic.
    """
    if n_vehicles < 2:
        raise ValueError("n_vehicles must be >= 2 (leader + followers).")
    if link_length_m <= 0 or duration_s <= 0 or dt <= 0:
        raise ValueError("link_length_m, duration_s and dt must be positive.")
    p = {**DEFAULT_IDM, **(params or {})}
    l_veh = float(p["l_veh"])

    speeds_profile = (
        [float(leader_speed_mps)] * 10_000
        if isinstance(leader_speed_mps, (int, float))
        else [float(v) for v in leader_speed_mps]
    )
    if not speeds_profile or any(v < 0 for v in speeds_profile):
        raise ValueError("leader speed profile must be non-negative.")

    v0 = speeds_profile[0]
    gap0 = (
        float(spacing_m)
        if spacing_m is not None
        else idm_equilibrium_spacing(max(v0, 1e-6), p)
    )
    if gap0 < 0:
        raise ValueError("spacing_m must be non-negative.")
    pitch = gap0 + l_veh
    total_len = pitch * (n_vehicles - 1) + 2 * l_veh
    if total_len > link_length_m:
        raise ValueError(
            f"platoon length {total_len:.1f} m exceeds link {link_length_m:.1f} m; "
            "increase link_length_m, spacing, or reduce n_vehicles."
        )

    x_lead0 = (
        float(leader_start_m)
        if leader_start_m is not None
        else link_length_m - l_veh
    )
    if not (l_veh <= x_lead0 <= link_length_m):
        raise ValueError("leader_start_m must place the leader front inside the link.")
    xs = [x_lead0 - i * pitch for i in range(n_vehicles)]
    vs = [v0] * n_vehicles
    det_x = float(detector_x_m) if detector_x_m is not None else 0.9 * link_length_m
    if not (0.0 < det_x < link_length_m):
        raise ValueError("detector_x_m must lie inside the link.")

    n_steps = int(round(duration_s / dt))
    crossings = 0
    crossing_times: list[float] = []
    detected = [False] * n_vehicles
    overlap_steps = 0
    min_gap = float("inf")
    series = []
    record_every = max(1, int(round(1.0 / dt)))  # ~1 s resolution

    for step in range(n_steps):
        t = step * dt
        v_lead_cmd = speeds_profile[min(step, len(speeds_profile) - 1)]
        prev_xs = list(xs)

        # leader prescribed motion (xs[i] is the front-bumper position)
        vs[0] = v_lead_cmd
        xs[0] += v_lead_cmd * dt

        # followers front-to-back (Gauss-Seidel, deterministic)
        for i in range(1, n_vehicles):
            gap = xs[i - 1] - xs[i] - l_veh
            min_gap = min(min_gap, gap)
            if gap < 0:
                overlap_steps += 1
            v_new, x_new = idm_step(
                vs[i], xs[i], vs[i - 1], gap, dt=dt, params=p
            )
            vs[i], xs[i] = v_new, x_new

        # detector crossings: front bumper passes det_x downstream, once per vehicle
        for i in range(n_vehicles):
            if not detected[i] and prev_xs[i] <= det_x < xs[i]:
                detected[i] = True
                crossings += 1
                denom = xs[i] - prev_xs[i]
                frac = (det_x - prev_xs[i]) / denom if denom > 0 else 1.0
                crossing_times.append(t + frac * dt)

        if step % record_every == 0 or step == n_steps - 1:
            # vehicle counts as on-link while any part overlaps [0, link_length_m]
            on_link = [
                i
                for i in range(n_vehicles)
                if xs[i] - l_veh < link_length_m and xs[i] > 0.0
            ]
            series.append(
                {
                    "t_s": round(t + dt, 6),
                    "n_on_link": len(on_link),
                    "mean_speed_mps": (
                        sum(vs[i] for i in on_link) / len(on_link) if on_link else 0.0
                    ),
                    "min_gap_m": min_gap if math.isfinite(min_gap) else None,
                }
            )

    # flow from inter-crossing times: q = (n-1) / (t_last - t_first) * 3600
    if len(crossing_times) >= 2 and crossing_times[-1] > crossing_times[0]:
        detector_flow = (
            (len(crossing_times) - 1)
            / (crossing_times[-1] - crossing_times[0])
            * 3600.0
        )
    else:
        detector_flow = 0.0
    mean_speeds = [p["mean_speed_mps"] for p in series if p["n_on_link"] > 0]

    return {
        "n_vehicles": n_vehicles,
        "link_length_m": link_length_m,
        "duration_s": duration_s,
        "dt_s": dt,
        "leader_speed_mps": (
            float(leader_speed_mps)
            if isinstance(leader_speed_mps, (int, float))
            else "profile"
        ),
        "detector_x_m": det_x,
        "series": series,
        "detector_crossings": crossings,
        "detector_flow_veh_per_h": detector_flow,
        "first_crossing_s": crossing_times[0] if crossing_times else None,
        "last_crossing_s": crossing_times[-1] if crossing_times else None,
        "mean_speed_mps": (
            sum(mean_speeds) / len(mean_speeds) if mean_speeds else 0.0
        ),
        "overlap_steps": overlap_steps,
        "min_gap_m": min_gap if math.isfinite(min_gap) else None,
        "validity": "synthetic_U",
        "note": "Single-lane IDM platoon; leader prescribed; no lane changes, "
        "no inflow boundary; downstream exit only. U parameters.",
    }
