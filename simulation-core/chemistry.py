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
    primary_no2_fraction: float = 1.0 / 3.0,
) -> dict[str, Any]:
    """Integrate the reduced NO/NO2/O3 system with RK4.

    Reactions (ppb/min):
        r1 = k1 * NO * O3            (NO + O3 -> NO2)
        r2 = k2 * NO2                (NO2 photolysis -> NO + O, O + O2 -> O3, so Ox = O3 + NO2 is conserved)
        source S adds NOx, split (1 - f) to NO and f to NO2 (f = ``primary_no2_fraction``) so that
        d(NO + NO2)/dt = S exactly (NOx is conserved apart from the source); deposition removes O3.
    """
    if dt_min <= 0 or t_end_min < 0:
        raise ValueError("dt>0, t_end>=0 required.")
    if not 0.0 <= primary_no2_fraction <= 1.0:
        raise ValueError("primary_no2_fraction must be in [0, 1].")

    def rhs(y: list[float]) -> list[float]:
        no, no2, o3 = y
        r1 = k1 * max(no, 0.0) * max(o3, 0.0)
        r2 = k2 * max(no2, 0.0)
        d_no = -r1 + r2 + nox_source_ppb_per_min * (1.0 - primary_no2_fraction)
        d_no2 = r1 - r2 + nox_source_ppb_per_min * primary_no2_fraction
        d_o3 = -r1 + r2 - o3_deposition_per_min * max(o3, 0.0)  # photolysis O + O2 -> O3 returns the Ox
        return [d_no, d_no2, d_o3]

    y = [no0, no20, o30]
    clipped_ppb = 0.0  # total negative round-off removed by the clip below (reported, not silent)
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
        # clip tiny negatives from stiff transients, and account for them
        clipped_ppb += -sum(min(v, 0.0) for v in y)
        y = [max(v, 0.0) for v in y]
    final = series[-1]
    return {
        "params": {
            "k1": k1, "k2": k2,
            "nox_source_ppb_per_min": nox_source_ppb_per_min,
            "o3_deposition_per_min": o3_deposition_per_min,
            "primary_no2_fraction": primary_no2_fraction,
        },
        "negative_clipped_ppb": clipped_ppb,
        "final_ppb": {"NO": final["NO"], "NO2": final["NO2"], "O3": final["O3"]},
        "min_values": {
            "NO": min(s["NO"] for s in series),
            "NO2": min(s["NO2"] for s in series),
            "O3": min(s["O3"] for s in series),
        },
        "series": series,
        "note": "Reduced PSS mechanism; NOT full chemistry. U synthetic.",
    }
