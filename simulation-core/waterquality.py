"""MOD-WQX: river water quality — Streeter-Phelps DO sag (§7.8).

Classic Streeter-Phelps: deficit D = DO_sat - DO obeys
    dD/dt = K1 * L - K2 * D,   dL/dt = -K1 * L   (L = remaining ultimate BOD).

Closed form (K1 = k_d deoxygenation, K2 = k_r reaeration, per day; D0 = initial deficit):
    D(t) = K1 L0 / (K2 - K1) (exp(-K1 t) - exp(-K2 t)) + D0 exp(-K2 t)
    D(t) = (K1 L0 t + D0) exp(-K1 t)                         when K1 = K2
Critical time (maximum deficit), valid for any ordering of K1 and K2:
    t_c = 1/(K2 - K1) ln[ K2/K1 (1 - D0 (K2 - K1)/(K1 L0)) ]
        = log1p(delta u)/(K2 - K1),  delta = (K2-K1)/K1,  u = 1 - K2 D0/(K1 L0)
    t_c = u / K1 = 1/K - D0/(K L0)                           when K1 = K2
    t_c = 0 if K1 L0 <= K2 D0 (D decreases monotonically from t = 0).
At t_c: D_c = (K1/K2) L0 exp(-K1 t_c).

Parameters K1, K2, L0 are placeholders (U) pending field data.
"""

from __future__ import annotations

import math


def _check(L0: float, K1: float, K2: float, D0: float) -> None:
    for name, v in (("L0", L0), ("K1", K1), ("K2", K2), ("D0", D0)):
        if not math.isfinite(v):
            raise ValueError(f"{name} must be finite.")
    if L0 < 0 or D0 < 0 or K1 <= 0 or K2 <= 0:
        raise ValueError("invalid parameters.")


def streeter_phelps(
    t: float,
    L0: float,
    K1: float,
    K2: float,
    D0: float = 0.0,
) -> float:
    """Dissolved-oxygen deficit D(t) [mg/L], t in days."""
    _check(L0, K1, K2, D0)
    if not math.isfinite(t) or t < 0:
        raise ValueError("t must be a finite, non-negative time.")
    d = K2 - K1
    # (e^{-K1 t} - e^{-K2 t}) / (K2 - K1) = e^{-K1 t} * (1 - e^{-d t}) / d, with limit t as d -> 0
    ratio = t if d == 0.0 else -math.expm1(-d * t) / d
    return K1 * L0 * math.exp(-K1 * t) * ratio + D0 * math.exp(-K2 * t)


def critical_time(L0: float, K1: float, K2: float, D0: float = 0.0) -> float:
    """Time t_c [days] of the maximum deficit (minimum dissolved oxygen); 0 if D only decreases."""
    _check(L0, K1, K2, D0)
    if K1 * L0 <= K2 * D0:
        return 0.0
    u = 1.0 - K2 * D0 / (K1 * L0)
    if K2 == K1:
        return u / K1
    delta = (K2 - K1) / K1
    return math.log1p(delta * u) / (K2 - K1)


def critical_deficit(L0: float, K1: float, K2: float, D0: float = 0.0) -> dict[str, float]:
    """Maximum deficit D_c [mg/L] and the time t_c [days] at which it occurs."""
    t_c = critical_time(L0, K1, K2, D0)
    return {"t_c_days": t_c, "D_c_mg_L": streeter_phelps(t_c, L0, K1, K2, D0)}


def temperature_corrected_rate(
    k20: float, temperature_c: float, theta: float
) -> float:
    """k_T = k_20 theta^(T - 20); theta_d = 1.047 (deoxygenation), theta_r = 1.024 (reaeration)."""
    if k20 <= 0 or theta <= 0 or not math.isfinite(temperature_c):
        raise ValueError("invalid parameters.")
    return k20 * theta ** (temperature_c - 20.0)


def do_profile(
    t_values: list[float],
    L0: float,
    K1: float,
    K2: float,
    DO_sat: float = 9.0,
    D0: float = 0.0,
) -> list[dict]:
    """Return DO (mg/L) and deficit along a reach for each time."""
    rows = []
    for t in t_values:
        deficit = streeter_phelps(t, L0, K1, K2, D0)
        rows.append({"t_days": t, "deficit_mg_L": deficit, "DO_mg_L": DO_sat - deficit})
    return rows
