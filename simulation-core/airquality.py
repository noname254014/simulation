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
    """US EPA AQI for PM2.5 (24h); concentration truncated to 0.1 ug/m^3 as in the EPA table."""
    # (C_low, C_high, I_low, I_high)
    breakpoints = [
        (0.0, 12.0, 0, 50),
        (12.1, 35.4, 51, 100),
        (35.5, 55.4, 101, 150),
        (55.5, 150.4, 151, 200),
        (150.5, 250.4, 201, 300),
        (250.5, 500.4, 301, 500),
    ]
    return _aqi_from_breakpoints(c_ugm3, breakpoints, "PM2.5", decimals=1)


def aqi_pm10(c_ugm3: float) -> dict[str, Any]:
    """US EPA AQI for PM10 (24h); concentration truncated to 1 ug/m^3."""
    breakpoints = [
        (0.0, 54.0, 0, 50),
        (55.0, 154.0, 51, 100),
        (155.0, 254.0, 101, 150),
        (255.0, 354.0, 151, 200),
        (355.0, 424.0, 201, 300),
        (425.0, 604.0, 301, 500),
    ]
    return _aqi_from_breakpoints(c_ugm3, breakpoints, "PM10", decimals=0)


def _aqi_from_breakpoints(c: float, bp: list, name: str, decimals: int = 1) -> dict[str, Any]:
    if not math.isfinite(c) or c < 0:
        raise ValueError("concentration must be finite and non-negative.")
    scale = 10 ** decimals
    c_tab = math.floor(c * scale + 1e-9) / scale  # EPA truncation: leaves no gap between bands
    aqi = 500.0  # above the top breakpoint the index is capped at 500
    for clo, chi, ilo, ihi in bp:
        if clo <= c_tab <= chi:
            aqi = (ihi - ilo) / (chi - clo) * (c_tab - clo) + ilo
            break
    category = (
        "Good" if aqi <= 50 else "Moderate" if aqi <= 100 else
        "Unhealthy for Sensitive Groups" if aqi <= 150 else
        "Unhealthy" if aqi <= 200 else "Very Unhealthy" if aqi <= 300 else "Hazardous"
    )
    return {"pollutant": name, "concentration_ugm3": c, "aqi": round(aqi, 1), "category": category,
            "capped": c_tab > bp[-1][1]}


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
    if not math.isfinite(temp_k) or temp_k <= 0 or j_no2 < 0 or nox_ppb < 0 or ox_ppb < 0:
        raise ValueError("Require temp_k > 0, j_no2 >= 0, NOx >= 0, Ox >= 0.")
    k_no_o3 = 3.0e-12 * math.exp(-1500.0 / temp_k)  # cm^3/(molecule s)
    k_molec_cm3 = j_no2 / k_no_o3
    # molecules/cm^3 -> ppb: 1 ppb = 2.46e10 molecules/cm^3 at 298.15 K, 1 atm, scaling as 1/T
    # (ideal gas).  Doc values: K = 16.59 / 19.09 / 14.56 ppb at 298.15 / 288.15 / 308.15 K.
    K_ppb = k_molec_cm3 / (2.46e10 * 298.15 / temp_k)
    N, X = nox_ppb, ox_ppb
    # (N+X+K)^2 - 4NX = (N-X)^2 + K^2 + 2K(N+X) >= 0 for K >= 0: no clipping needed
    disc = (N + X + K_ppb) ** 2 - 4 * N * X
    no2 = 0.5 * ((N + X + K_ppb) - math.sqrt(disc))
    no = N - no2
    o3 = X - no2
    return {
        "K_ppb": K_ppb,
        "no2_ppb": no2,
        "no_ppb": no,
        "o3_ppb": o3,
        "temp_k": temp_k,
        "j_no2": j_no2,
        "night_upper_bound": j_no2 == 0.0,  # j = 0: model invalid, NO2 = min(NOx, Ox) is only an upper bound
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


def nowcast_pm25(hourly_ugm3: list[float | None], hours: int = 12) -> dict[str, Any]:
    """US EPA NowCast for PM2.5 (spec 10.6, T).

    w* = c_min/c_max over the window, w = max(w*, 0.5);
    NowCast = sum(w^i c_i) / sum(w^i), c_0 most recent; ``None`` marks a missing hour (it is skipped,
    but keeps its position i so the age weights stay correct).
    Requires >= 2 of the 3 most recent hours to have data, otherwise ValueError (no guessing).
    Golden: [48,52,60,75,90,85,70,66,60,58,55,50] -> 55.234;
    rising series -> 94.17 vs flat mean 39.83.
    """
    window = list(hourly_ugm3[:hours])
    present = [(i, float(c)) for i, c in enumerate(window) if c is not None]
    if any(not math.isfinite(c) or c < 0 for _, c in present):
        raise ValueError("hourly concentrations must be finite and non-negative.")
    if sum(1 for i, _ in present if i < 3) < 2:
        raise ValueError("NowCast needs at least 2 of the 3 most recent hours with data.")
    vals = [c for _, c in present]
    cmax, cmin = max(vals), min(vals)
    w_star = cmin / cmax if cmax > 0 else 0.0
    w = max(w_star, 0.5)
    num = sum((w**i) * c for i, c in present)
    den = sum(w**i for i, _ in present)
    nc = num / den
    return {
        "nowcast_ugm3": nc,
        "flat_mean_ugm3": sum(vals) / len(vals),
        "weight_w": w,
        "n_hours": len(present),
        "n_missing": len(window) - len(present),
    }


# ---------------------------------------------------------------------------
# DOC-02 §10.2, §10.4 completion: Pasquill class, stability policy (E-F -> D + flag), wind profile,
# road emission bridge, plume validity flags, overall AQI = max of sub-indices.
# ---------------------------------------------------------------------------
# Rows: wind speed bands; columns: day strong / moderate / slight, night (thin cloud or >= 4/8) / (<= 3/8).
_PASQUILL = [
    (2.0, ("A", "A-B", "B", None, None)),
    (3.0, ("A-B", "B", "C", "E", "F")),
    (5.0, ("B", "B-C", "C", "D", "E")),
    (6.0, ("C", "C-D", "D", "D", "D")),
    (math.inf, ("C", "D", "D", "D", "D")),
]
_DAY_COL = {"strong": 0, "moderate": 1, "slight": 2}
_NIGHT_COL = {"cloudy": 3, "clear": 4}
_WIND_EXPONENT = {"AB": 0.15, "C": 0.20, "D": 0.25}  # EPA ISC urban, U for Hanoi


def pasquill_class(wind_ms: float, *, daytime: bool, insolation: str | None = None, night_cloud: str | None = None) -> str | None:
    """Pasquill stability class from surface wind and insolation / cloud (§10.4, T).

    ``insolation`` in {"strong","moderate","slight"} (day); ``night_cloud`` in {"cloudy","clear"}
    ("cloudy" = thin overcast or >= 4/8 low cloud, "clear" = <= 3/8).  Returns None where the table has
    no entry (night, wind < 2 m/s): AIR must not run then, it never guesses.
    """
    if not math.isfinite(wind_ms) or wind_ms < 0:
        raise ValueError("wind speed must be finite and non-negative.")
    if daytime:
        if insolation not in _DAY_COL:
            raise ValueError("daytime requires insolation 'strong', 'moderate' or 'slight'.")
        col = _DAY_COL[insolation]
    else:
        if night_cloud not in _NIGHT_COL:
            raise ValueError("night requires night_cloud 'cloudy' or 'clear'.")
        col = _NIGHT_COL[night_cloud]
    for upper, row in _PASQUILL:
        if wind_ms < upper or (wind_ms == upper and upper == math.inf):
            return row[col]
    return None  # pragma: no cover


def resolve_stability_group(pasquill: str) -> dict[str, Any]:
    """Map a Pasquill class to a verified Briggs group (§10.3 policy).

    A, A-B, B -> "AB";  B-C -> "C";  C -> "C";  C-D -> "D";  D -> "D" (intermediate classes take the more
    stable neighbour: higher concentration, conservative; U).  E and F are not closed (conflicting
    coefficients): the D group is used and ``stability_unverified`` is set (night values tend to be
    under-estimated).
    """
    table = {"A": "AB", "A-B": "AB", "B": "AB", "B-C": "C", "C": "C", "C-D": "D", "D": "D"}
    if pasquill in table:
        return {"group": table[pasquill], "stability_unverified": False}
    if pasquill in ("E", "F", "E-F"):
        return {"group": "D", "stability_unverified": True}
    raise ValueError(f"unknown Pasquill class {pasquill!r}")


def wind_at_height(u_ref: float, z_m: float, z_ref_m: float, group: str) -> float:
    """Power-law wind profile u(z) = u_ref (z / z_ref)^p, p = 0.15 / 0.20 / 0.25 for AB / C / D (§10.4)."""
    if group not in _WIND_EXPONENT:
        raise ValueError("group must be 'AB', 'C' or 'D'.")
    if u_ref < 0 or z_m <= 0 or z_ref_m <= 0:
        raise ValueError("Require u_ref >= 0 and z, z_ref > 0.")
    return u_ref * (z_m / z_ref_m) ** _WIND_EXPONENT[group]


def road_emission_g_per_m_s(
    pcu_per_s: float,
    shares: dict[str, float],
    ef_g_per_veh_km: dict[str, float],
    pce_mean: float,
) -> float:
    """Line-source strength q_l = (1/1000) sum_k EF_k n_k, n_k = s_k y / PCE_mean [veh/s]  (§10.2).

    EF in g/(veh km) at the link's mean speed (placeholder table, U); result in g/(m s).
    """
    if pcu_per_s < 0 or pce_mean <= 0:
        raise ValueError("Require pcu_per_s >= 0 and pce_mean > 0.")
    if abs(sum(shares.values()) - 1.0) > 1e-6 or any(v < 0 for v in shares.values()):
        raise ValueError("vehicle shares must be non-negative and sum to 1.")
    if set(ef_g_per_veh_km) < set(shares) or any(v < 0 for v in ef_g_per_veh_km.values()):
        raise ValueError("emission factors must be given, non-negative, for every vehicle class.")
    return sum(ef_g_per_veh_km[k] * shares[k] * pcu_per_s / pce_mean for k in shares) / 1000.0


def plume_domain_flags(x_m: float, u_ms: float) -> list[str]:
    """Validity flags of the Gauss plume (§10.3): x in [100 m, ~10 km], u >= 1 m/s."""
    flags = []
    if x_m < 100.0:
        flags.append("x_below_100m")
    if x_m > 10_000.0:
        flags.append("x_above_10km")
    if u_ms < 1.0:
        flags.append("calm_wind")
    return flags


def aqi_overall(pm25_ugm3: float | None = None, no2_ugm3: float | None = None) -> dict[str, Any]:
    """AQI = max of the available sub-indices (§10.6, EV-026)."""
    subs: dict[str, dict[str, Any]] = {}
    if pm25_ugm3 is not None:
        subs["PM2.5"] = aqi_vn("PM2.5", pm25_ugm3)
    if no2_ugm3 is not None:
        subs["NO2"] = aqi_vn("NO2", no2_ugm3)
    if not subs:
        raise ValueError("at least one pollutant concentration is required.")
    dominant = max(subs, key=lambda k: (subs[k]["aqi"], k == "PM2.5"))
    return {"aqi": subs[dominant]["aqi"], "label_vi": subs[dominant]["label_vi"],
            "dominant": dominant, "sub_indices": subs}
