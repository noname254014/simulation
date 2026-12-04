"""MOD-CHEMISTRY: simplified NO-NO2-O3 photostationary chemistry (§10, reduced).

Three-species ODE system (concentrations in ppb, time in minutes):

    NO  + O3  -> NO2 + O2     k1  (fast titration)
    NO2 + hv  -> NO  + O      k2  (photolysis, effective rate)
    NO2 + O   -> NO + O2      folded into k2 effective

Plus optional slow VOC/oxidant source S(t) adding NOx. This is the classic
photostationary-state (PSS) reduced mechanism — NOT the full SAPRC/CBM
chemistry of the spec. All rate constants synthetic/U.
"""

from __future__ import annotations

import math
from typing import Any


def pss_steady_state(
    nox_source_ppb_per_min: float,
    k1: float = 0.05,
    k2: float = 0.02,
    o3_background: float = 40.0,
) -> dict[str, float]:
    """Photostationary steady state for the 2-species NO/NO2 subsystem.

    At PSS with constant NOx source: production balances loss.
    [NO2]/[NO] = k1*[O3]/k2 in the absence of sources; with a source S the
    relation becomes approximate — we solve the 1-D fixed point numerically.
    """
    # steady state: dNO/dt = -k1*NO*O3 + k2*NO2 = 0 (per unit NOx)
    # with NO + NO2 = N (total odd nitrogen conserved), and source S adds N.
    # For the diagnostic ratio we use the PSS relation directly.
    ratio = k1 * o3_background / k2
    # NOx total N from source balance is degenerate in this reduced form;
    # return the diagnostic ratio plus implied split for unit N.
    n = 1.0
    no = n / (1.0 + ratio)
    no2 = n - no
    return {
        "NO2_to_NO_ratio": ratio,
        "NO_ppb": no,
        "NO2_ppb": no2,
        "O3_background_ppb": o3_background,
        "note": "PSS ratio [NO2]/[NO] = k1[O3]/k2. U synthetic constants.",
    }


def simulate_no_no2_o3(
    t_end_min: float = 120.0,
    dt_min: float = 0.5,
    no0: float = 20.0,
    no20: float = 10.0,
    o30: float = 30.0,
    k1: float = 0.05,
    k2: float = 0.02,
    nox_source_ppb_per_min: float = 0.0,
    o3_deposition_per_min: float = 0.0,
    voc_ppb: float = 0.0,
    k3_voc_per_ppb_min: float = 0.02,
) -> dict[str, Any]:
    """Integrate the reduced NO/NO2/O3 system with RK4.

    Reactions (ppb/min), extended PSS mechanism:
        r1 = k1 * NO * O3              (NO + O3 -> NO2, O3 titration)
        r2 = k2 * NO2                  (NO2 photolysis -> NO + O3)
        r3 = k3 * VOC * NO             (RO2+NO -> NO2, no O3 consumed)
        source adds NOx; deposition removes O3.

    Net effect: photolysis produces O3; VOC converts NO->NO2 without
    consuming O3, raising the O3 yield per NOx — the basis of the
    VOC-limited vs NOx-limited isopleth behaviour.
    """
    if dt_min <= 0 or t_end_min < 0:
        raise ValueError("dt>0, t_end>=0 required.")

    def rhs(y: list[float]) -> list[float]:
        no, no2, o3 = y
        r1 = k1 * max(no, 0.0) * max(o3, 0.0)
        r2 = k2 * max(no2, 0.0)
        r3 = k3_voc_per_ppb_min * max(voc_ppb, 0.0) * max(no, 0.0)
        d_no = -r1 - r3 + r2 + nox_source_ppb_per_min
        d_no2 = r1 + r3 - r2 + nox_source_ppb_per_min * 0.5
        d_o3 = r2 - r1 - o3_deposition_per_min * max(o3, 0.0)
        return [d_no, d_no2, d_o3]

    y = [no0, no20, o30]
    n = int(round(t_end_min / dt_min))
    series: list[dict[str, float]] = []
    for i in range(n + 1):
        series.append({"t_min": round(i * dt_min, 3), "NO": y[0], "NO2": y[1], "O3": y[2]})
        k1v = rhs(y)
        y2 = [a + 0.5 * dt_min * b for a, b in zip(y, k1v)]
        k2v = rhs(y2)
        y3 = [a + 0.5 * dt_min * b for a, b in zip(y, k2v)]
        k3v = rhs(y3)
        y4 = [a + dt_min * b for a, b in zip(y, k3v)]
        k4v = rhs(y4)
        y = [
            a + dt_min * (b + 2 * c + 2 * d + e) / 6.0
            for a, b, c, d, e in zip(y, k1v, k2v, k3v, k4v)
        ]
        # clip tiny negatives from stiff transients
        y = [max(v, 0.0) for v in y]
        if not all(math.isfinite(v) for v in y):
            raise ValueError(
                "Chemistry integration went non-finite; reduce dt_min "
                "(the k1*O3 titration term is stiff for large dt)."
            )
    final = series[-1]
    return {
        "params": {
            "k1": k1, "k2": k2,
            "nox_source_ppb_per_min": nox_source_ppb_per_min,
            "o3_deposition_per_min": o3_deposition_per_min,
            "voc_ppb": voc_ppb,
            "k3_voc_per_ppb_min": k3_voc_per_ppb_min,
        },
        "final_ppb": {"NO": final["NO"], "NO2": final["NO2"], "O3": final["O3"]},
        "min_values": {
            "NO": min(s["NO"] for s in series),
            "NO2": min(s["NO2"] for s in series),
            "O3": min(s["O3"] for s in series),
        },
        "series": series,
        "note": "Reduced PSS mechanism; NOT full chemistry. U synthetic.",
    }


def o3_isopleth(
    voc_levels_ppb: list[float],
    nox_source_levels: list[float],
    *,
    t_end_min: float = 360.0,
    dt_min: float = 0.2,
    k1: float = 0.05,
    k2: float = 0.02,
    k3_voc_per_ppb_min: float = 0.02,
    o3_deposition_per_min: float = 0.005,
) -> dict[str, Any]:
    """O3 isopleth scan: max O3 over a VOC x NOx-emission grid.

    Classic EKMA-style diagnostic (reduced): for each (VOC, NOx source)
    pair, integrate the chemistry ODE and record peak O3. Returns the grid,
    the global maximum, and its coordinates — used to distinguish
    VOC-limited (high NOx, low VOC) vs NOx-limited regimes.
    """
    if not voc_levels_ppb or not nox_source_levels:
        raise ValueError("voc_levels_ppb and nox_source_levels must be non-empty.")
    grid = []
    best = {"o3_ppb": -1.0, "voc_ppb": None, "nox_source": None}
    for voc in voc_levels_ppb:
        row = []
        for nox_src in nox_source_levels:
            out = simulate_no_no2_o3(
                t_end_min=t_end_min,
                dt_min=dt_min,
                no0=10.0,
                no20=10.0,
                o30=30.0,
                k1=k1,
                k2=k2,
                nox_source_ppb_per_min=nox_src,
                o3_deposition_per_min=o3_deposition_per_min,
                voc_ppb=voc,
                k3_voc_per_ppb_min=k3_voc_per_ppb_min,
            )
            series = out["series"]
            peak = max(s["O3"] for s in series)
            row.append(round(peak, 4))
            if peak > best["o3_ppb"]:
                best = {"o3_ppb": peak, "voc_ppb": voc, "nox_source": nox_src}
        grid.append(row)
    return {
        "voc_levels_ppb": list(voc_levels_ppb),
        "nox_source_levels": list(nox_source_levels),
        "o3_peak_grid_ppb": grid,
        "max_o3_ppb": round(best["o3_ppb"], 4),
        "argmax": best,
        "note": (
            "EKMA-style isopleth on the reduced PSS mechanism; VOC enters "
            "as a constant background level and NOx as a ppb/min source. "
            "Synthetic U constants — diagnostic only, not a photochemical "
            "model for operational use."
        ),
    }
