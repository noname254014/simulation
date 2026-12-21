"""MOD-WQX: river water quality — Streeter-Phelps DO sag (§7.8, simplified).

Classic Streeter-Phelps: deficit D = DO_sat - DO obeys
    dD/dt = K1 * (L0 - L_BOD_used) - K2 * D  ... standard form uses
    dD/dt = K1 * L - K2 * D  where L is remaining ultimate BOD, decaying
    dL/dt = -K1 * L.

Closed-form (no reaeration temperature correction beyond K2):
    D(t) = (K1 * L0 / (K2 - K1)) * (exp(-K1 t) - exp(-K2 t)) + D0 * exp(-K2 t)
Critical time t_c = ln(K2/K1) / (K2 - K1) (for D0=0).

Parameters K1, K2, L0 are placeholders (U) pending field data.
"""

from __future__ import annotations

import math


def streeter_phelps(
    t: float,
    L0: float,
    K1: float,
    K2: float,
    D0: float = 0.0,
) -> float:
    """Dissolved-oxygen deficit D(t) [mg/L]."""
    if L0 < 0 or K1 <= 0 or K2 <= 0:
        raise ValueError("invalid parameters.")
    if abs(K2 - K1) < 1e-12:
        return D0 * math.exp(-K2 * t) + K1 * L0 * t * math.exp(-K1 * t)
    return (
        K1 * L0 / (K2 - K1) * (math.exp(-K1 * t) - math.exp(-K2 * t))
        + D0 * math.exp(-K2 * t)
    )


def critical_time(L0: float, K1: float, K2: float, D0: float = 0.0) -> float | None:
    """Time of minimum dissolved oxygen (maximum deficit).

    For D0 = 0 and K1 != K2: t_c = ln(K2/K1)/(K2-K1) (requires K1<K2 for a
    sag; if K1>=K2 the deficit is monotonic and no interior minimum exists).
    """
    if K1 <= 0 or K2 <= 0 or abs(K2 - K1) < 1e-12:
        return None
    if K1 >= K2:
        return None  # no sag; deficit grows/monotonic
    if D0 > 0:
        # general: solve derivative = 0 numerically (bisection on derivative)
        # dD/dt = K1*L0/(K2-K1)*(K2 e^{-K2 t} - K1 e^{-K1 t}) - K2 D0 e^{-K2 t}
        lo, hi = 0.0, 1.0
        def dd(t):
            e1, e2 = math.exp(-K1 * t), math.exp(-K2 * t)
            return (K1 * L0 / (K2 - K1)) * (K2 * e2 - K1 * e1) - K2 * D0 * e2
        if dd(0) >= 0:
            return 0.0
        while dd(hi) > 0 and hi < 1e6:
            hi *= 2
        if dd(hi) > 0:
            return None
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if dd(mid) > 0:
                lo = mid
            else:
                hi = mid
        return 0.5 * (lo + hi)
    return math.log(K2 / K1) / (K2 - K1)


def do_profile(
    t_values: list[float],
    L0: float,
    K1: float,
    K2: float,
    DO_sat: float = 9.0,
    D0: float = 0.0,
) -> list[dict]:
    """Return DO (mg/L) and deficit along a reach for each time."""
    return [
        {
            "t_days": t,
            "deficit_mg_L": streeter_phelps(t, L0, K1, K2, D0),
            "DO_mg_L": DO_sat - streeter_phelps(t, L0, K1, K2, D0),
        }
        for t in t_values
    ]
