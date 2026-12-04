"""TEL sector pack lite — telecom coverage & backup power (doc 20 §5, reduced).

- ``coverage_service``: served-request ratio = coverage x (1 - blocking
  probability); blocking from Erlang-B style offered-load/capacity (doc
  20 §1.2: TEL phi = coverage * (1 - P_block))
- ``battery_backup``: backup autonomy curve — battery energy depletes at
  load until cutoff; matches doc example (3h battery -> phi=0 after cutoff)
- ``site_service_level``: combine coverage, battery state, and site damage
  flag (from VUL) into a per-site phi

All parameters synthetic U.
"""

from __future__ import annotations

from typing import Any


def erlang_b(offered_erlangs: float, channels: int) -> float:
    """Erlang-B blocking probability, recursive computation (U)."""
    if channels <= 0:
        return 1.0
    b = 1.0
    for n in range(1, channels + 1):
        b = (offered_erlangs * b) / (n + offered_erlangs * b)
    return b


def coverage_service(
    coverage_fraction: float,
    offered_erlangs: float,
    channels: int,
) -> dict[str, Any]:
    """phi_TEL component: fraction of requests served = coverage*(1-B)."""
    if not 0.0 <= coverage_fraction <= 1.0:
        raise ValueError("coverage_fraction must be in [0,1].")
    b = erlang_b(offered_erlangs, channels)
    phi = coverage_fraction * (1.0 - b)
    return {"coverage_fraction": coverage_fraction,
            "blocking_probability": b,
            "service_level": phi,
            "offered_erlangs": offered_erlangs,
            "channels": channels,
            "note": "Erlang-B assumes Poisson arrivals; U."}


def battery_backup(
    capacity_wh: float,
    load_w: float,
    elapsed_min: float,
    damage_flag: float = 1.0,
) -> dict[str, Any]:
    """Battery autonomy: phi = damage_flag * remaining_energy_fraction
    while above cutoff (20% reserve assumed U); 0 once depleted.

    Doc 20 example: 3h battery at constant load -> phi hits 0 at t=180min.
    """
    if capacity_wh <= 0 or load_w <= 0 or elapsed_min < 0:
        raise ValueError("bad battery parameters.")
    usable_wh = capacity_wh * 0.8  # 20% reserve (U)
    consumed_wh = load_w * (elapsed_min / 60.0)
    remaining = max(0.0, usable_wh - consumed_wh)
    frac = remaining / usable_wh
    autonomy_min = usable_wh / load_w * 60.0
    alive = remaining > 1e-12
    phi = damage_flag * frac if alive else 0.0
    return {"phi": phi, "energy_remaining_wh": remaining,
            "energy_fraction": frac, "autonomy_min": autonomy_min,
            "depleted": not alive,
            "note": "Linear discharge model; battery chemistry U."}


def site_service_level(
    coverage_fraction: float,
    offered_erlangs: float,
    channels: int,
    battery: dict[str, Any] | None = None,
    damage_flag: float = 1.0,
) -> dict[str, Any]:
    """Combine coverage, blocking, battery, and VUL damage flag.

    battery: optional output of battery_backup(); absent -> grid powered.
    """
    cov = coverage_service(coverage_fraction, offered_erlangs, channels)
    if battery is not None:
        power_phi = float(battery.get("phi", 1.0))  # includes damage flag
    else:
        power_phi = damage_flag
    phi = cov["service_level"] * power_phi
    return {"site_service_level": phi,
            "coverage_component": cov,
            "battery_component": power_phi,
            "damage_flag": damage_flag,
            "note": "Multiplicative combination (U); full SPF edge rules in doc 20 §1.3."}
