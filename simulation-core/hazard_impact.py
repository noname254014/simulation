"""DOC-02 §8.6 -- hazard source -> impact factor / field written (one writer per field, INV-14).

=====================================  =====  ====================================================  =======================
source                                 tier   mechanism                                             writes
=====================================  =====  ====================================================  =======================
flood depth ``h_a``                    T1     §8.2-§8.3 curves + hysteresis                         phi_q, phi_v, passable
area power loss -> lights off          T2     signalised node becomes an all-way stop               phi_q <- kappa_stop
traction power loss (metro)            T2     line disrupted after the UPS time ``T_ups`` (U)       EVT-MTR-01
drainage-pump power loss               T2     ``q^p <- 0`` at the *next* step (one-step lag)        DAT-HYD-07
scenario road closure (SCN)            T1     discrete event, does not pass through IMP             ``status``
=====================================  =====  ====================================================  =======================

NET merges ``closed = scn_closed OR NOT passable`` so that two modules never write the same field (:func:`net_closed`).
The numeric curves themselves live in :mod:`impact` (§8.2-§8.3); this module only encodes the *mapping* of §8.6 and its
timing rules.  ``kappa_stop`` (DAT-PRM-03, 0.5..0.6) and ``T_ups`` are U parameters.
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import coupling
import impact

__all__ = [
    "HAZARD_TABLE",
    "net_closed",
    "signal_outage_node_factors",
    "traction_outage_event",
    "pump_flow_series",
]

HAZARD_TABLE: tuple[dict[str, str], ...] = (
    {"source": "flood_depth", "tier": "T1", "mechanism": "SS8.2-8.3", "writes": "phi_q,phi_v,passable", "final_writer": "IMP->NET(closed)"},
    {"source": "power_loss_area", "tier": "T2", "mechanism": "signal->all-way stop", "writes": "phi_q<-kappa_stop; phi_v by SS8.2", "final_writer": "IMP"},
    {"source": "power_loss_traction", "tier": "T2", "mechanism": "line disruption after T_ups", "writes": "EVT-MTR-01", "final_writer": "MTR"},
    {"source": "power_loss_pump", "tier": "T2", "mechanism": "q_pump<-0 next step", "writes": "DAT-HYD-07", "final_writer": "HYD"},
    {"source": "scn_road_closure", "tier": "T1", "mechanism": "discrete event, not via IMP", "writes": "status", "final_writer": "NET"},
)


def _flag(x: Any, name: str) -> bool:
    if not isinstance(x, bool):
        raise ValueError(f"{name} must be a bool")
    return x


def net_closed(scn_closed: bool, passable: bool) -> bool:
    """``closed = scn_closed OR NOT passable`` (the single NET writer of the closure field, INV-14)."""
    return _flag(scn_closed, "scn_closed") or not _flag(passable, "passable")


def signal_outage_node_factors(depth_m: float, outage: bool, *, kappa_stop: float = 0.55) -> dict[str, Any]:
    """Node factors under a power outage: a signalised node falls back to an all-way stop (``phi_q <- kappa_stop``) while
    ``phi_v`` still follows the depth curve of §8.2.  Without an outage the control is untouched (``phi_q_node = None``)."""
    if isinstance(kappa_stop, bool) or not isinstance(kappa_stop, (int, float)) or not 0.0 <= float(kappa_stop) <= 1.0:
        raise ValueError("kappa_stop must lie in [0, 1]")
    _, phi_v = impact.raw_depth_impact_factors(depth_m)
    if _flag(outage, "outage"):
        return {"control": "stop", "phi_q_node": float(kappa_stop), "phi_v": phi_v}
    return {"control": "signal", "phi_q_node": None, "phi_v": phi_v}


def traction_outage_event(t_outage_s: float, t_ups_s: float, t0_s: float, dtau_s: float = 60.0) -> dict[str, Any]:
    """EVT-MTR-01 for a traction-power loss: the line is disrupted at ``t_e = t_outage + T_ups`` and the event is applied at
    the first synchronous boundary ``>= t_e`` (§2.3, :func:`coupling.quantize_event`)."""
    for name, v in (("t_outage_s", t_outage_s), ("t_ups_s", t_ups_s)):
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(float(v)) or float(v) < 0.0:
            raise ValueError(f"{name} must be finite and >= 0")
    t_e = float(t_outage_s) + float(t_ups_s)
    q = coupling.quantize_event(t_e, float(t0_s), float(dtau_s))
    return {"id": "EVT-MTR-01", "t_e": t_e, **q}


def pump_flow_series(q_nominal: Sequence[float], outage_flags: Sequence[bool]) -> list[float]:
    """Pump discharge with the one-step lag of §8.6: an outage seen at step ``k`` zeroes ``q^p`` at step ``k+1``; the first
    step always runs at the nominal rate (no outage can have been seen before it)."""
    if len(q_nominal) != len(outage_flags):
        raise ValueError("q_nominal and outage_flags must have the same length")
    out: list[float] = []
    for k, q in enumerate(q_nominal):
        if isinstance(q, bool) or not isinstance(q, (int, float)) or not math.isfinite(float(q)) or float(q) < 0.0:
            raise ValueError("pump rates must be finite and >= 0")
        out.append(0.0 if k > 0 and _flag(outage_flags[k - 1], "outage flag") else float(q))
    return out
