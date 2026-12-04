"""MOD-AIR: Gaussian plume dispersion and AQI (§10, simplified).

Gaussian plume (point source, steady state, no deposition):
    C(x,y,z) = Q / (2 pi u sigma_y sigma_z)
               * exp(-y^2/(2 sigma_y^2))
               * [exp(-(z-H)^2/(2 sigma_z^2)) + exp(-(z+H)^2/(2 sigma_z^2))]
Briggs rural/urban sigma parameterizations (Pasquill-Gifford classes A-F).
AQI: US EPA breakpoints for PM2.5 and PM10 (synthetic use only).
"""

from __future__ import annotations

import math
from typing import Any

# Briggs sigma coefficients: sigma = a * x^b / (1 + x/c) style approximations.
# Use common urban/rural table (Bhimajyoti? simplified): sigma_y = a x / sqrt(1+x/b)...
# We use the standard power-law fits: sigma = alpha * x^beta (x in metres).
_SIGMA = {
    # class: (a_y, b_y, a_z, b_z) for sigma = a * x^b, x>= some range
    "A": (0.22, 0.94, 0.20, 0.76),
    "B": (0.16, 0.92, 0.14, 0.73),
    "C": (0.11, 0.91, 0.10, 0.71),
    "D": (0.08, 0.89, 0.07, 0.67),
    "E": (0.06, 0.89, 0.05, 0.65),
    "F": (0.04, 0.89, 0.03, 0.63),
}


def sigma_pg(x_m: float, stability: str, component: str = "y") -> float:
    """Pasquill-Gifford/Briggs sigma (m) at downwind distance x (m).

    Power-law fit sigma = a * x^b valid for x > ~100 m; clamped for small x.
    """
    if stability not in _SIGMA:
        raise ValueError(f"unknown stability class {stability!r}")
    if x_m <= 0:
        return 0.0
    a, b = _SIGMA[stability][0 if component == "y" else 2], _SIGMA[stability][1 if component == "y" else 3]
    return a * x_m ** b


def gaussian_plume(
    Q: float,           # emission rate (mass/time)
    u: float,           # wind speed m/s (>0)
    x: float, y: float, z: float,   # receptor coords (m); z height above ground
    H: float,           # effective stack height (m)
    stability: str,
    unit_scale: float = 1.0,
) -> float:
    """Ground-level/height concentration at receptor (Q/u-consistent units)."""
    if u <= 0:
        raise ValueError("wind speed must be positive.")
    if x <= 0:
        return 0.0  # plume only travels downwind
    sy = sigma_pg(x, stability, "y")
    sz = sigma_pg(x, stability, "z")
    if sy <= 0 or sz <= 0:
        return 0.0
    exp_y = math.exp(-(y * y) / (2 * sy * sy))
    term1 = math.exp(-((z - H) ** 2) / (2 * sz * sz))
    term2 = math.exp(-((z + H) ** 2) / (2 * sz * sz))
    c = Q / (2 * math.pi * u * sy * sz) * exp_y * (term1 + term2)
    return c * unit_scale


def aqi_pm25(c_ugm3: float) -> dict[str, Any]:
    """US EPA AQI for PM2.5 (24h) — simplified linear segments.
    """
    # (C_low, C_high, I_low, I_high)
    breakpoints = [
        (0.0, 12.0, 0, 50),
        (12.1, 35.4, 51, 100),
        (35.5, 55.4, 101, 150),
        (55.5, 150.4, 151, 200),
        (150.5, 250.4, 201, 300),
        (250.5, 500.4, 301, 500),
    ]
    return _aqi_from_breakpoints(c_ugm3, breakpoints, "PM2.5")


def aqi_pm10(c_ugm3: float) -> dict[str, Any]:
    breakpoints = [
        (0.0, 54.0, 0, 50),
        (55.0, 154.0, 51, 100),
        (155.0, 254.0, 101, 150),
        (255.0, 354.0, 151, 200),
        (355.0, 424.0, 201, 300),
        (425.0, 604.0, 301, 500),
    ]
    return _aqi_from_breakpoints(c_ugm3, breakpoints, "PM10")


def _aqi_from_breakpoints(c: float, bp: list, name: str) -> dict[str, Any]:
    if c <= bp[0][0]:
        aqi = 0
    else:
        aqi = 500
        for clo, chi, ilo, ihi in bp:
            if clo <= c <= chi:
                aqi = (ihi - ilo) / (chi - clo) * (c - clo) + ilo
                break
            if c > chi:
                continue
        # above top breakpoint stays 500
    category = (
        "Good" if aqi <= 50 else "Moderate" if aqi <= 100 else
        "Unhealthy for Sensitive Groups" if aqi <= 150 else
        "Unhealthy" if aqi <= 200 else "Very Unhealthy" if aqi <= 300 else "Hazardous"
    )
    return {"pollutant": name, "concentration_ugm3": c, "aqi": round(aqi, 1), "category": category}


# ---------------------------------------------------------------------------
# Batch-6 additions (spec section 10): urban Briggs sigmas, ground-level
# plume formulas, Leighton NO-NO2-O3 equilibrium, AQI Vietnam + NowCast.
# ---------------------------------------------------------------------------

# Urban Briggs sigma coefficients per spec 10.3 (classes A-B, C, D).
# sigma_y = a * x * (1 + b*x)^(-1/2); sigma_z = c * x * (1 + d*x)^(e)
_BRIGGS_URBAN = {
    "AB": {"sy": (0.32, 0.0004, -0.5), "sz": (0.24, 0.0010, 0.5)},
    "C":  {"sy": (0.22, 0.0004, -0.5), "sz": (0.20, 0.0, 0.0)},
    "D":  {"sy": (0.16, 0.0004, -0.5), "sz": (0.14, 0.0003, -0.5)},
}


def brigg_urban_sigma(x_m: float, stability_group: str, component: str = "y") -> float:
    """Urban Briggs dispersion coefficient (m) at downwind distance x (m).

    stability_group in {"AB", "C", "D"} (E-F prohibited per spec policy).
    Golden table (spec 10.3): x=100/500/1000 m.
    """
    if stability_group not in _BRIGGS_URBAN:
        raise ValueError("stability group must be 'AB', 'C' or 'D' (E-F unverified).")
    if x_m <= 0:
        return 0.0
    p = _BRIGGS_URBAN[stability_group]["sy" if component == "y" else "sz"]
    a, b, e = p
    return a * x_m * (1.0 + b * x_m) ** e


def gauss_ground_conc(
    Q_g_s: float,
    u: float,
    x: float,
    y: float = 0.0,
    H: float = 0.0,
    stability_group: str = "D",
) -> float:
    """Ground-level concentration (ug/m^3) from elevated point source.

    C = Q/(pi u sy sz) * exp(-y^2/2sy^2) * exp(-H^2/2sz^2)
    Q in g/s; result converted g/m^3 -> ug/m^3 (x1e6).
    Golden: Q=1 g/s, u=3, x=200, y=0, H=0 -> C: 62.7 (class C), 126.7 (class D).
    """
    if u < 1.0:
        raise ValueError("wind speed < 1 m/s not supported (calm-wind regime).")
    if x <= 0:
        return 0.0
    sy = brigg_urban_sigma(x, stability_group, "y")
    sz = brigg_urban_sigma(x, stability_group, "z")
    if sy <= 0 or sz <= 0:
        return 0.0
    c_ggm3 = (
        Q_g_s
        / (math.pi * u * sy * sz)
        * math.exp(-(y * y) / (2 * sy * sy))
        * math.exp(-(H * H) / (2 * sz * sz))
    )
    return c_ggm3 * 1e6  # g/m^3 -> ug/m^3


def line_source_conc(
    q_l_gms: float,
    u: float,
    x: float,
    H: float = 0.0,
    stability_group: str = "D",
) -> float:
    """Infinite line source perpendicular to wind (spec 10.3, T).

    C(x) = sqrt(2/pi) * q_l / (u * sz(x)) * exp(-H^2 / 2 sz^2)
    q_l in g/(m s); returns ug/m^3.
    Golden: q_l=1e-3 g/(m s), u=3, class D: x=100/200/500 -> 19.28/9.78/4.07.
    """
    if u < 1.0:
        raise ValueError("wind speed < 1 m/s not supported.")
    if x <= 0:
        return 0.0
    sz = brigg_urban_sigma(x, stability_group, "z")
    c_ggm3 = math.sqrt(2.0 / math.pi) * q_l_gms / (u * sz) * math.exp(
        -(H * H) / (2 * sz * sz)
    )
    return c_ggm3 * 1e6


def leighton_no_no2_o3(
    nox_ppb: float,
    ox_ppb: float,
    temp_k: float = 298.15,
    j_no2: float = 8e-3,
) -> dict[str, Any]:
    """Leighton photostationary NO-NO2-O3 equilibrium (spec 10.5, T).

    K = j_NO2 / k_NO+O3(T) in molecules/cm^3, converted to ppb.
    Solves y^2 - (N+X+K)y + NX = 0 for y = [NO2].
    Daytime only (j > 0). Golden: T=298.15 -> K=16.59 ppb;
    N=40, X=60 -> NO2=26.70, NO=13.30, O3=33.30 ppb.
    """
    k_no_o3 = 3.0e-12 * math.exp(-1500.0 / temp_k)  # cm^3/(molecule s)
    k_molec_cm3 = j_no2 / k_no_o3
    # molecules/cm^3 -> ppb at ~1 atm, 298K: 1 ppb ~ 2.46e10 molec/cm^3 (U)
    K_ppb = k_molec_cm3 / 2.46e10
    N, X = nox_ppb, ox_ppb
    disc = (N + X + K_ppb) ** 2 - 4 * N * X
    no2 = 0.5 * ((N + X + K_ppb) - math.sqrt(max(0.0, disc)))
    no = N - no2
    o3 = X - no2
    return {
        "K_ppb": K_ppb,
        "no2_ppb": no2,
        "no_ppb": no,
        "o3_ppb": o3,
        "temp_k": temp_k,
        "j_no2": j_no2,
        "note": "Daytime only; constants unverified in project (U).",
    }


# AQI Vietnam breakpoints (EV-026, secondary source — verify at P10-AIR-01).
_AQI_VN = {
    "PM2.5": [
        (0.0, 25.0, 0, 50), (25.0, 50.0, 50, 100), (50.0, 80.0, 100, 150),
        (80.0, 150.0, 150, 200), (150.0, 250.0, 200, 300),
        (250.0, 350.0, 300, 400), (350.0, 500.0, 400, 500),
    ],
    "NO2": [
        (0.0, 100.0, 0, 50), (100.0, 200.0, 50, 100), (200.0, 700.0, 100, 150),
        (700.0, 1200.0, 150, 200), (1200.0, 2350.0, 200, 300),
        (2350.0, 3100.0, 300, 400), (3100.0, 3850.0, 400, 500),
    ],
}

_AQI_VN_LABELS = [
    (50, "Tốt"), (100, "Trung bình"), (150, "Kém"),
    (200, "Xấu"), (300, "Rất xấu"), (500, "Nguy hại"),
]


def aqi_vn(sub_index: str, concentration: float) -> dict[str, Any]:
    """Vietnam AQI sub-index interpolation (EV-026, secondary source, U).

    I = (I_hi - I_lo)/(BP_hi - BP_lo) * (C - BP_lo) + I_lo, rounded.
    Golden: PM2.5 12->24, 25->50, 40->80, 60->117, 100->164, 200->250.
    """
    if sub_index not in _AQI_VN:
        raise ValueError(f"unknown sub-index {sub_index!r}")
    c = max(0.0, concentration)
    bp = _AQI_VN[sub_index]
    if c <= bp[0][0]:
        idx = 0.0
    elif c > bp[-1][1]:
        idx = 500.0
    else:
        idx = 500.0
        for clo, chi, ilo, ihi in bp:
            if clo <= c <= chi:
                idx = (ihi - ilo) / (chi - clo) * (c - clo) + ilo
                break
    aqi = int(round(idx))
    label = next(l for lim, l in _AQI_VN_LABELS if aqi <= lim)
    return {"sub_index": sub_index, "concentration": c, "aqi": aqi, "label_vi": label}


def nowcast_pm25(hourly_ugm3: list[float], hours: int = 12) -> dict[str, Any]:
    """US EPA NowCast for PM2.5 (spec 10.6, T).

    w* = c_min/c_max over the window, w = max(w*, 0.5);
    NowCast = sum(w^i c_i) / sum(w^i), c_0 most recent.
    Golden: [48,52,60,75,90,85,70,66,60,58,55,50] -> 55.234;
    rising series -> 94.17 vs flat mean 39.83.
    """
    series = list(hourly_ugm3[:hours])
    if len(series) < 2:
        raise ValueError("need at least 2 hourly concentrations")
    cmax = max(series)
    cmin = min(series)
    w_star = cmin / cmax if cmax > 0 else 0.0
    w = max(w_star, 0.5)
    num = sum((w**i) * c for i, c in enumerate(series))
    den = sum(w**i for i in range(len(series)))
    nc = num / den
    return {
        "nowcast_ugm3": nc,
        "flat_mean_ugm3": sum(series) / len(series),
        "weight_w": w,
        "n_hours": len(series),
        "note": "Requires >=2 of last 3 hours with data (caller checks).",
    }
