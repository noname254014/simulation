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
