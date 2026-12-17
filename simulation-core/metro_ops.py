"""DOC-02 §6.4 (disruption, platform overload, KPI-14) and §6.6 (train-frequency MILP) -- additive to ``metro.py``.

§6.4  ``line_status_effect``   normal / degraded (h <- eta h, eta >= 1) / suspended ([k1, k2] blocked) / closed
      ``suspended_accumulation``  ``dQ_k/dt = lambda_k`` while a station cannot board
      ``platform_overload``      ``Q_k / A_k > rho_pl_max`` (= 3 pax/m2, U) -- an *indicator* only (no crowd crush modelling)
      ``kpi14_cohorts``          delayed passengers = waited more than ``W_thr = 2 h`` (U) **or** denied at least one train
      ``kpi14_batch``            the same count from the fluid FIFO batch queue (``metro.batch_queue`` dynamics)

§6.6  ``frequency_milp``         ``min sum_l d_l sum_k T_l/(2k) y_{l,k}`` with ``sum_k y = 1``, ``f_l = sum k y``,
                                 ``kappa f_l 3600 / T_l >= d_l``, ``sum f_l <= F_tot`` -- solved twice: by exhaustive
                                 enumeration (the document's own check, <= 3 lines MVP) and by ``scipy.optimize.milp`` on the
                                 binary linearisation; the result reports whether the two agree.

Fail-closed: NaN/inf/negative inputs and invalid parameters raise ``ValueError``; an infeasible instance is *returned* as
``feasible=False`` (a result, not an input error), never "repaired".  Labels: formulas C/T; ``eta, W_thr, rho_pl_max, kappa,
phi`` are U.
"""

from __future__ import annotations

import itertools
import math
from typing import Any, Mapping, Sequence

import numpy as np
from scipy.optimize import Bounds, LinearConstraint, milp

__all__ = [
    "RHO_PL_MAX",
    "W_THR_FACTOR",
    "degraded_headway",
    "line_status_effect",
    "suspended_accumulation",
    "platform_overload",
    "kpi14_cohorts",
    "kpi14_batch",
    "frequency_milp",
]

RHO_PL_MAX = 3.0  # pax / m2 (U)
W_THR_FACTOR = 2.0  # W_thr = 2 h (U)
_ENUM_LIMIT = 200_000


def _f(x: Any, name: str, *, positive: bool = False) -> float:
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        raise ValueError(f"{name} must be a real number")
    v = float(x)
    if not math.isfinite(v) or v < 0.0 or (positive and v == 0.0):
        raise ValueError(f"{name} must be finite and {'> 0' if positive else '>= 0'}")
    return v


# ------------------------------------------------------------------------------------------------------ §6.4
def degraded_headway(h_s: float, eta: float) -> float:
    """``h <- eta h`` with ``eta >= 1`` (a degraded line never runs *more* often)."""
    h, e = _f(h_s, "h", positive=True), _f(eta, "eta", positive=True)
    if e < 1.0:
        raise ValueError("eta must be >= 1 for a degraded line")
    return h * e


def line_status_effect(
    status: str,
    headway_s: float,
    n_stations: int,
    *,
    eta: float = 1.0,
    k1: int | None = None,
    k2: int | None = None,
) -> dict[str, Any]:
    """Effect of ``line.status`` (DAT-MTR-06): the headway in force and the (0-based) stations whose passengers cannot board.

    ``suspended`` blocks the inclusive station range ``[k1, k2]``; ``closed`` blocks every station and no train runs.
    """
    if not isinstance(n_stations, int) or isinstance(n_stations, bool) or n_stations < 1:
        raise ValueError("n_stations must be a positive integer")
    h = _f(headway_s, "headway", positive=True)
    if status == "normal":
        return {"headway_s": h, "blocked": [], "service": True}
    if status == "degraded":
        return {"headway_s": degraded_headway(h, eta), "blocked": [], "service": True}
    if status == "suspended":
        if k1 is None or k2 is None or not (0 <= k1 <= k2 < n_stations):
            raise ValueError("suspended needs 0 <= k1 <= k2 < n_stations")
        return {"headway_s": h, "blocked": list(range(k1, k2 + 1)), "service": True}
    if status == "closed":
        return {"headway_s": math.inf, "blocked": list(range(n_stations)), "service": False}
    raise ValueError(f"unknown line.status {status!r}")


def suspended_accumulation(q0_pax: float, lam_pax_s: float, dt_s: float, n_steps: int) -> list[float]:
    """Passengers piling up at a blocked station: ``Q_{n+1} = Q_n + lambda dt`` (``dQ/dt = lambda``) until EVT-MTR-02.
    Returns ``[Q_1, ..., Q_n]`` (the starting value is not repeated)."""
    q, lam, dt = _f(q0_pax, "Q0"), _f(lam_pax_s, "lambda"), _f(dt_s, "dt", positive=True)
    if not isinstance(n_steps, int) or n_steps < 0:
        raise ValueError("n_steps must be a non-negative integer")
    out = []
    for _ in range(n_steps):
        q += lam * dt
        out.append(q)
    return out


def platform_overload(q_pax: float, area_m2: float, rho_max: float = RHO_PL_MAX) -> dict[str, Any]:
    """Indicator ``Q/A > rho_pl_max`` (strict).  The document forbids reading more into it (no crowd-crush, safety or
    evacuation model)."""
    ratio = _f(q_pax, "Q") / _f(area_m2, "A", positive=True)
    return {"density_pax_m2": ratio, "overloaded": ratio > _f(rho_max, "rho_max", positive=True), "label": "indicator"}


def kpi14_cohorts(cohorts: Sequence[Mapping[str, float]], headway_s: float, *, w_thr_factor: float = W_THR_FACTOR) -> dict[str, float]:
    """KPI-14 on passenger cohorts ``{"pax": n, "wait_s": w, "denied": m}``: delayed iff ``w > W_thr`` (``= factor * h``)
    or ``m >= 1``.  Returns the delayed passengers, the total and the fraction."""
    h = _f(headway_s, "headway", positive=True)
    w_thr = _f(w_thr_factor, "w_thr_factor", positive=True) * h
    total = delayed = 0.0
    for c in cohorts:
        n = _f(c["pax"], "pax")
        w = _f(c["wait_s"], "wait_s")
        m = c["denied"]
        if isinstance(m, bool) or not isinstance(m, (int, float)) or m < 0 or int(m) != m:
            raise ValueError("denied must be a non-negative integer")
        total += n
        if w > w_thr or m >= 1:
            delayed += n
    return {"delayed_pax": delayed, "total_pax": total, "fraction": delayed / total if total > 0.0 else 0.0, "w_thr_s": w_thr}


def kpi14_batch(arrival_rate_pax_s: float, headway_s: float, residual_capacity: float, n_trains: int, *, q0: float = 0.0) -> dict[str, Any]:
    """KPI-14 from the fluid FIFO queue of :func:`metro.batch_queue`::

        queue_n = max(0, queue_{n-1} + lambda h - kappa_res)          (remaining after train n)
        newly denied at n = min(queue_n, lambda h)                    (the leftovers are the youngest arrivals)
        delayed  = sum_n newly denied       (a passenger who waited > 2h was necessarily denied at least once)

    Returns per-train arrays and the cumulative delayed count / fraction of all arrivals.
    """
    lam_h = _f(arrival_rate_pax_s, "lambda") * _f(headway_s, "headway", positive=True)
    cap = _f(residual_capacity, "kappa_res")
    q = _f(q0, "q0")
    if not isinstance(n_trains, int) or isinstance(n_trains, bool) or n_trains < 1:
        raise ValueError("n_trains must be a positive integer")
    queues, new_denied = [], []
    for _ in range(n_trains):
        q = max(0.0, q + lam_h - cap)
        queues.append(q)
        new_denied.append(min(q, lam_h))
    delayed = math.fsum(new_denied)
    arrivals = lam_h * n_trains
    return {
        "queues": queues,
        "new_denied": new_denied,
        "delayed_pax": delayed,
        "arrivals": arrivals,
        "fraction": delayed / arrivals if arrivals > 0.0 else 0.0,
        "stable": lam_h < cap,
    }


# ------------------------------------------------------------------------------------------------------ §6.6
def _objective(f: Sequence[int], T: Sequence[float], d: Sequence[float]) -> float:
    return math.fsum(di * Ti / (2.0 * fi) for di, Ti, fi in zip(d, T, f))


def frequency_milp(
    T_s: Sequence[float],
    d_pax_h: Sequence[float],
    kappa: float,
    f_total: int,
    *,
    f_min: int = 1,
    f_max: int | None = None,
    top: int = 5,
) -> dict[str, Any]:
    """Train-frequency allocation (§6.6).  ``T_s`` cycle times, ``d_pax_h`` demand, ``kappa`` train capacity (pax), ``f_total``
    fleet bound on the frequencies.  Integer frequencies ``f_min..f_max`` (default ``f_max = f_total``).

    Returns ``feasible``, the optimum ``f`` (lexicographically smallest on ties), ``objective`` [pax s/h], the ``top`` best
    candidates ``neighbours`` (exhaustive ranking), the independent ``milp`` solution and ``agree`` (objectives equal to
    1e-9 relative).  ``enumerated`` is False when the search space exceeds 2e5 points (then only the solver answer is used
    and ``agree`` is None).
    """
    L = len(T_s)
    if L == 0 or len(d_pax_h) != L:
        raise ValueError("T_s and d_pax_h must be non-empty and aligned")
    T = [_f(t, "T", positive=True) for t in T_s]
    d = [_f(x, "d", positive=True) for x in d_pax_h]
    kap = _f(kappa, "kappa", positive=True)
    for name, v in (("f_total", f_total), ("f_min", f_min)):
        if isinstance(v, bool) or not isinstance(v, int) or v < 1:
            raise ValueError(f"{name} must be a positive integer")
    fmax = f_total if f_max is None else f_max
    if isinstance(fmax, bool) or not isinstance(fmax, int) or fmax < f_min:
        raise ValueError("f_max must be an integer >= f_min")
    if not isinstance(top, int) or top < 1:
        raise ValueError("top must be a positive integer")

    ks = list(range(f_min, fmax + 1))
    # per-line admissible frequencies: kappa f 3600 / T >= d (exact comparison on exact integers/floats)
    adm = [[k for k in ks if kap * k * 3600.0 >= d[i] * T[i]] for i in range(L)]
    result: dict[str, Any] = {"label": "C", "lines": L, "feasible": False, "f": None, "objective": None, "neighbours": [], "milp": None, "agree": None, "enumerated": False}

    size = 1
    for a in adm:
        size *= len(a)  # 0 when a line has no admissible frequency: the instance is then provably infeasible
    if size <= _ENUM_LIMIT:
        scored = []
        for f in itertools.product(*adm):
            if sum(f) <= f_total:
                scored.append((_objective(f, T, d), f))
        scored.sort(key=lambda t: (t[0], t[1]))
        result["enumerated"] = True
        if scored:
            result.update(feasible=True, f=tuple(scored[0][1]), objective=scored[0][0], neighbours=[(tuple(f), o) for o, f in scored[:top]])

    # independent solve on the binary linearisation
    nvar = L * len(ks)
    c = np.zeros(nvar)
    A_rows, lb, ub = [], [], []
    for i in range(L):
        for j, k in enumerate(ks):
            c[i * len(ks) + j] = d[i] * T[i] / (2.0 * k)
        row = np.zeros(nvar)
        row[i * len(ks) : (i + 1) * len(ks)] = 1.0
        A_rows.append(row)  # sum_k y = 1
        lb.append(1.0)
        ub.append(1.0)
        row = np.zeros(nvar)
        row[i * len(ks) : (i + 1) * len(ks)] = ks
        A_rows.append(row)  # sum_k k y >= d T / (3600 kappa)
        lb.append(d[i] * T[i] / (3600.0 * kap))
        ub.append(np.inf)
    row = np.zeros(nvar)
    for i in range(L):
        row[i * len(ks) : (i + 1) * len(ks)] = ks
    A_rows.append(row)  # sum_l f_l <= F_tot
    lb.append(-np.inf)
    ub.append(float(f_total))
    res = milp(c, constraints=LinearConstraint(np.array(A_rows), lb, ub), integrality=np.ones(nvar), bounds=Bounds(0.0, 1.0))
    if res.success:
        y = np.round(res.x).reshape(L, len(ks))
        f_sol = tuple(int(round(float(np.dot(y[i], ks)))) for i in range(L))
        result["milp"] = {"f": f_sol, "objective": _objective(f_sol, T, d)}
        if not result["enumerated"]:
            result.update(feasible=True, f=f_sol, objective=result["milp"]["objective"])
    else:
        result["milp"] = {"f": None, "objective": None}
    if result["enumerated"]:
        e_ok, s_ok = result["feasible"], res.success
        result["agree"] = (e_ok == s_ok) and (not e_ok or math.isclose(result["objective"], result["milp"]["objective"], rel_tol=1e-9))
    result["wait_s"] = [T[i] / (2.0 * result["f"][i]) for i in range(L)] if result["feasible"] else None
    return result
