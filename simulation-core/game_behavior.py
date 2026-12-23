"""DOC-02 section 4.5.1-4.5.3, 4.5.6: route-swapping dynamics, Stackelberg screening, information diffusion with
a two-class (informed / habitual) equilibrium, and the micro chicken game with its logit QRE.

All behavioural parameters (beta, s_hab, payoffs) are label U: illustrative numbers from the document, not
statements about Hanoi drivers.  Closed forms (label C) are reproduced in ``tests/test_game_behavior.py``.

  4.5.1  ``replicator_dynamics``       f_p' = kappa f_p (Cbar - C_p), fixed point = UE, conserves sum f = d
  4.5.2  ``stackelberg_screen``        STACKELBERG_SCREEN with INT_LIMITS/SHIELD filter, top-k, CRN confirmation
  4.5.3  ``si_fraction`` ...           logistic information spread, t50/t90, alert jump
         ``two_class_equilibrium``     s_p = I s_inf + (1-I) s_hab on parallel BPR routes (water filling)
  4.5.6  ``chicken_mixed_ne``          symmetric mixed NE, collision probability, expected value
         ``chicken_qre``               logit QRE by bisection (unique root; lambda -> inf recovers the NE)
"""

from __future__ import annotations

import math
from typing import Any, Callable, Mapping, Sequence

import traffic_equilibrium as te
import uq


def _finite(name: str, value: float) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number.")
    return float(value)


# ---------------------------------------------------------------------------------------------- 4.5.1
def replicator_dynamics(
    route_costs: Callable[[Sequence[float]], Sequence[float]],
    f0: Sequence[float],
    kappa: float,
    dt: float,
    t_end: float,
) -> dict[str, Any]:
    """Integrate f_p' = kappa f_p (Cbar - C_p), Cbar = sum f_p C_p / d, with classical RK4.

    The demand d = sum f_p is conserved (the derivative sums to zero) and a path with f_p = 0 stays at zero.
    A step that would make a flow negative raises ``RuntimeError`` (reduce ``dt``) - nothing is clipped.
    Stationary points are Wardrop equilibria on the used paths.  Returns the final flows, the relative gap
    RG = (sum f C - d min C) / (d min C) over the used-or-not paths and the conservation error.
    """
    f = [_finite("f0", x) for x in f0]
    if not f or any(x < 0 for x in f) or sum(f) <= 0:
        raise ValueError("f0 must be a non-empty vector of non-negative flows with positive total.")
    kappa, dt, t_end = _finite("kappa", kappa), _finite("dt", dt), _finite("t_end", t_end)
    if kappa <= 0 or dt <= 0 or t_end <= 0:
        raise ValueError("kappa, dt and t_end must be positive.")
    demand = sum(f)

    def rhs(state: list[float]) -> list[float]:
        if any(x < 0 for x in state):
            raise RuntimeError("replicator stage produced a negative flow; reduce dt.")
        costs = [float(c) for c in route_costs(state)]
        if len(costs) != len(state) or any(not math.isfinite(c) for c in costs):
            raise ValueError("route_costs must return one finite cost per path.")
        # Cbar uses the CURRENT total, so sum(rhs) = 0 identically: with the fixed demand in the denominator the
        # sum direction has growth rate kappa*Cbar > 0 and round-off is amplified exponentially (observed: 1e-12 -> 7e-2).
        mean = math.fsum(x * c for x, c in zip(state, costs)) / math.fsum(state)
        return [kappa * x * (mean - c) for x, c in zip(state, costs)]

    steps = int(math.ceil(t_end / dt - 1e-12))
    h = t_end / steps
    for _ in range(steps):
        k1 = rhs(f)
        k2 = rhs([x + 0.5 * h * k for x, k in zip(f, k1)])
        k3 = rhs([x + 0.5 * h * k for x, k in zip(f, k2)])
        k4 = rhs([x + h * k for x, k in zip(f, k3)])
        f = [x + h * (a + 2 * b + 2 * c + e) / 6.0 for x, a, b, c, e in zip(f, k1, k2, k3, k4)]
        if any(x < 0 for x in f):
            raise RuntimeError("replicator step produced a negative flow; reduce dt.")
    costs = [float(c) for c in route_costs(f)]
    best = min(costs)
    excess = math.fsum(x * (c - best) for x, c in zip(f, costs))  # each term >= 0, so the gap is never negative
    return {
        "flows": f,
        "costs": costs,
        "steps": steps,
        "conservation_error": abs(math.fsum(f) - demand),
        "relative_gap": excess / (demand * best) if best > 0 else math.inf,
        "label": "T (route-swapping dynamics); parameters U",
    }


# ---------------------------------------------------------------------------------------------- 4.5.2
def stackelberg_screen(
    candidates: Sequence[Any],
    valid: Callable[[Any], bool],
    ue_objective: Callable[[Any], float],
    simulate: Callable[[Any, int], float],
    seeds: Sequence[int],
    *,
    baseline: Any = None,
    k_top: int = 5,
    max_candidates: int = 32,
    conf: float = 0.95,
) -> dict[str, Any]:
    """STACKELBERG_SCREEN of section 4.5.2.

    1. keep candidates for which ``valid`` (INT_LIMITS and SHIELD) holds, at most ``max_candidates`` (U);
    2. rank them by the cheap static-UE objective ``ue_objective`` (lower is better);
    3. re-run the best ``k_top`` (and the baseline) with the SAME ``seeds`` (common random numbers) through
       ``simulate(candidate, seed) -> J`` and form paired differences J_baseline - J_candidate;
    4. return the candidate with the smallest mean simulated J only if the paired Student-t interval of the
       improvement is strictly above zero, otherwise ``no meaningful improvement`` (never a silent winner).
    ``baseline = None`` is passed to ``simulate`` as the do-nothing control.
    """
    if len(seeds) < 2 or len(set(seeds)) != len(seeds):
        raise ValueError("need at least two distinct seeds (common random numbers).")
    if isinstance(k_top, bool) or not isinstance(k_top, int) or k_top < 1:
        raise ValueError("k_top must be an integer >= 1.")
    admissible = [u for u in candidates if valid(u)]
    if len(admissible) > max_candidates:
        raise ValueError(f"{len(admissible)} admissible candidates exceed the screening limit {max_candidates}.")
    if not admissible:
        return {"status": "no_admissible_candidate", "winner": None, "screened": [], "confirmed": []}
    screened = sorted(({"candidate": u, "static_objective": _finite("ue_objective", ue_objective(u))} for u in admissible),
                      key=lambda row: row["static_objective"])
    top = screened[:k_top]
    base_runs = [_finite("simulate(baseline)", simulate(baseline, int(s))) for s in seeds]
    confirmed = []
    for row in top:
        runs = [_finite("simulate", simulate(row["candidate"], int(s))) for s in seeds]
        diffs = [b - r for b, r in zip(base_runs, runs)]
        ci = uq.mean_ci(diffs, conf) if len(set(diffs)) > 1 else {"mean": diffs[0], "ci_low": diffs[0], "ci_high": diffs[0], "half_width": 0.0}
        confirmed.append({**row, "mean_j": math.fsum(runs) / len(runs), "mean_improvement": ci["mean"],
                          "ci_low": ci["ci_low"], "ci_high": ci["ci_high"], "significant": ci["ci_low"] > 0.0})
    best = min(confirmed, key=lambda row: row["mean_j"])
    mean_base = math.fsum(base_runs) / len(base_runs)
    significant = best["significant"]
    return {
        "status": "improvement" if significant else "no meaningful improvement",
        "winner": best["candidate"] if significant else None,
        "baseline_mean_j": mean_base,
        "relative_improvement": best["mean_improvement"] / mean_base if mean_base != 0 else math.nan,
        "screened": screened,
        "confirmed": confirmed,
        "label": "T (bilevel is NP-hard in general); candidate set U",
    }


# ---------------------------------------------------------------------------------------------- 4.5.3
def si_fraction(t: float, beta: float, i0: float) -> float:
    """I(t) = I0 e^{beta t} / (1 - I0 + I0 e^{beta t}) written as a logistic (no overflow for large beta t)."""
    t, beta, i0 = _finite("t", t), _finite("beta", beta), _finite("i0", i0)
    if t < 0 or beta <= 0 or not 0.0 < i0 < 1.0:
        raise ValueError("need t >= 0, beta > 0 and 0 < I0 < 1.")
    return 1.0 / (1.0 + (1.0 - i0) / i0 * math.exp(-beta * t))


def si_time_to_fraction(fraction: float, beta: float, i0: float) -> float:
    """t_q = (1/beta) ln( q (1 - I0) / ((1 - q) I0) ); q = 1/2 gives t50, q = 9/10 gives 9(1-I0)/I0 inside the log."""
    fraction, beta, i0 = _finite("fraction", fraction), _finite("beta", beta), _finite("i0", i0)
    if beta <= 0 or not 0.0 < i0 < 1.0 or not 0.0 < fraction < 1.0:
        raise ValueError("need beta > 0 and 0 < I0, q < 1.")
    if fraction <= i0:
        raise ValueError("q must exceed I0 (the fraction is already reached at t = 0).")
    return math.log(fraction * (1.0 - i0) / ((1.0 - fraction) * i0)) / beta


def alert_jump(i_current: float, i_alert: float) -> float:
    """Broadcast event: I <- max(I, I_alert) (the jump g of section 2.1)."""
    i_current, i_alert = _finite("i_current", i_current), _finite("i_alert", i_alert)
    if not (0.0 <= i_current <= 1.0 and 0.0 <= i_alert <= 1.0):
        raise ValueError("fractions must lie in [0, 1].")
    return max(i_current, i_alert)


def _route_flow_at_time(link: Mapping[str, Any], tau: float) -> float:
    """Smallest-flow inverse of the non-decreasing latency: x with t(x) = tau (0 if tau <= t(0))."""
    if tau <= te.link_time(link, 0.0):
        return 0.0
    hi = 1.0
    while te.link_time(link, hi) < tau:
        hi *= 2.0
        if hi > 1e15:
            raise ValueError("latency does not reach the requested time (non-increasing or bounded latency).")
    lo = 0.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if te.link_time(link, mid) < tau:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def two_class_equilibrium(
    links: Mapping[str, Mapping[str, Any]],
    demand: float,
    informed_share: float,
    habit_share: Mapping[str, float],
) -> dict[str, Any]:
    """Section 4.5.3 two-class assignment on parallel routes.

    (1) habitual users (fraction 1 - I) split by the fixed shares ``habit_share``; (2) informed users (fraction I)
    solve a UE on top of that background load: a common time tau with y_p = max(0, x_p(tau) - xU_p),
    sum y_p = I d (water filling, bisection on tau).  The effective share is s_p = x_p / d.
    """
    demand, informed_share = _finite("demand", demand), _finite("informed_share", informed_share)
    if demand <= 0 or not 0.0 <= informed_share <= 1.0 or not links:
        raise ValueError("need demand > 0, 0 <= I <= 1 and at least one link.")
    ids = sorted(links)
    if set(habit_share) != set(ids) or any(_finite("habit_share", s) < 0 for s in habit_share.values()) or abs(math.fsum(habit_share.values()) - 1.0) > 1e-9:
        raise ValueError("habit_share must give a non-negative share to every link and sum to 1.")
    for k in ids:
        te.validate_link(dict(links[k]))
    background = {k: (1.0 - informed_share) * demand * habit_share[k] for k in ids}
    informed_demand = informed_share * demand
    y = {k: 0.0 for k in ids}
    tau = min(te.link_time(dict(links[k]), background[k]) for k in ids)
    if informed_demand > 0.0:
        def placed(level: float) -> dict[str, float]:
            return {k: max(0.0, _route_flow_at_time(links[k], level) - background[k]) for k in ids}

        lo = tau
        hi = max(te.link_time(dict(links[k]), background[k] + informed_demand) for k in ids)
        for _ in range(200):
            mid = 0.5 * (lo + hi)
            if math.fsum(placed(mid).values()) < informed_demand:
                lo = mid
            else:
                hi = mid
        tau = 0.5 * (lo + hi)
        y = placed(tau)
        scale = informed_demand / math.fsum(y.values())
        y = {k: v * scale for k, v in y.items()}  # removes the bisection residual so sum y = I d exactly
    x = {k: background[k] + y[k] for k in ids}
    t = {k: te.link_time(dict(links[k]), x[k]) for k in ids}
    return {
        "flows": x,
        "times_s": t,
        "tstt": math.fsum(x[k] * t[k] for k in ids),
        "informed_flows": y,
        "background_flows": background,
        "effective_share": {k: x[k] / demand for k in ids},
        "label": "U (behavioural parameters); static two-class model, not calibrated",
    }


# ---------------------------------------------------------------------------------------------- 4.5.6
def _chicken_params(u_gg: float, u_gy: float, u_yg: float, u_yy: float) -> tuple[float, float, float, float]:
    vals = tuple(_finite(n, v) for n, v in (("u_gg", u_gg), ("u_gy", u_gy), ("u_yg", u_yg), ("u_yy", u_yy)))
    if not (vals[1] > vals[3] and vals[2] > vals[0] and vals[1] > vals[2]):
        raise ValueError("payoffs must define a chicken game: u_GY > u_YY, u_YG > u_GG and u_GY > u_YG.")
    return vals  # type: ignore[return-value]


def _chicken_delta(q: float, p: tuple[float, float, float, float]) -> float:
    """U(Yield) - U(Go) when the opponent yields with probability q (u_xy: own action x, opponent y)."""
    u_gg, u_gy, u_yg, u_yy = p
    return (q * u_yy + (1 - q) * u_yg) - (q * u_gy + (1 - q) * u_gg)


def chicken_mixed_ne(u_gg: float = -10.0, u_gy: float = 1.0, u_yg: float = 0.0, u_yy: float = -0.2) -> dict[str, float]:
    """Symmetric mixed NE: q* = (u_YG - u_GG) / ((u_GY - u_GG) - (u_YY - u_YG)); (1-q*)^2 is the collision risk."""
    p = _chicken_params(u_gg, u_gy, u_yg, u_yy)
    q = (u_yg - u_gg) / ((u_gy - u_gg) - (u_yy - u_yg))
    value = q * u_yy + (1 - q) * u_yg
    return {"q_yield": q, "p_collision": (1.0 - q) ** 2, "expected_value": value,
            "indifference_residual": _chicken_delta(q, p), "label": "C (illustrative payoffs, U)"}


def chicken_qre(lam: float, u_gg: float = -10.0, u_gy: float = 1.0, u_yg: float = 0.0, u_yy: float = -0.2,
                tol: float = 1e-13) -> dict[str, float]:
    """Symmetric logit QRE: q = 1 / (1 + exp(-lambda dU(q))).  dU is decreasing in q, so the root is unique."""
    lam = _finite("lam", lam)
    if lam < 0:
        raise ValueError("lambda must be >= 0.")
    p = _chicken_params(u_gg, u_gy, u_yg, u_yy)

    def residual(q: float) -> float:
        z = lam * _chicken_delta(q, p)
        sigma = 1.0 / (1.0 + math.exp(-z)) if z >= 0 else math.exp(z) / (1.0 + math.exp(z))
        return sigma - q

    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if residual(mid) > 0:
            lo = mid
        else:
            hi = mid
        if hi - lo < tol:
            break
    q = 0.5 * (lo + hi)
    return {"lambda": lam, "q_yield": q, "p_collision": (1.0 - q) ** 2, "residual": residual(q)}
