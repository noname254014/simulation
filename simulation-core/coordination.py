"""Multi-sector coordination and game theory (DOC-02 section 14.11; links to section 4 and doc [20]).

Hierarchical coordination (default (c), U): sector controllers act locally, the coordinator only sets common parameters
(prices, priorities, budgets).  This module holds the mathematics of those common parameters:

* price decomposition of a shared resource (dual ascent, ``dual_decomposition``) and its exact waterfilling solution
  (``solve_resource_qp``) - worked example (C): a = (6, 4), B = 8, eta = 0.5 -> lambda* = 2, x* = (5, 3), cost 2;
* fairness: Jain index and min-share, always reported together (ADR-049), and three shortage-sharing rules
  (``allocate_shortage``; the rules themselves live in doc [20 s.8], which is not in this repository -> label U);
* the stylised redundancy-investment game with positive externality (beta = 10, c = 5, eps = 0.5 -> b_N = 2, b_S = 3,
  welfare 40 vs 45, loss 11.11 %, Pigou subsidy s = beta*eps = 5), generalised to n symmetric operators (label U).

Conventions: no silent repairs (invalid input raises ValueError); every value is a real number; pure functions.
"""

from __future__ import annotations

import math
from typing import Any, Sequence


# =============================================================================================================
# shared-resource allocation: x_i(lambda) = max(0, a_i - lambda / (2 c_i)),  min sum c_i (x_i - a_i)^2  s.t. sum x <= B
# =============================================================================================================
def _check_problem(a: Sequence[float], B: float, weights: Sequence[float] | None) -> tuple[list[float], list[float]]:
    av = [float(v) for v in a]
    if not av:
        raise ValueError("need at least one sector")
    if any(not math.isfinite(v) or v < 0 for v in av):
        raise ValueError("demands must be finite and >= 0")
    if not math.isfinite(B) or B < 0:
        raise ValueError("budget must be finite and >= 0")
    wv = [1.0] * len(av) if weights is None else [float(v) for v in weights]
    if len(wv) != len(av) or any(not math.isfinite(v) or v <= 0 for v in wv):
        raise ValueError("weights must be positive and match the demands")
    return av, wv


def sector_response(price: float, a: Sequence[float], weights: Sequence[float] | None = None) -> list[float]:
    """Each sector's best response to the price lambda: x_i(lambda) = max(0, a_i - lambda / (2 c_i)) (a_i = its need)."""
    av, wv = _check_problem(a, 0.0, weights)
    if not math.isfinite(price) or price < 0:
        raise ValueError("price must be finite and >= 0")
    return [max(0.0, ai - price / (2.0 * ci)) for ai, ci in zip(av, wv)]


def resource_cost(x: Sequence[float], a: Sequence[float], weights: Sequence[float] | None = None) -> float:
    """sum_i c_i (x_i - a_i)^2."""
    av, wv = _check_problem(a, 0.0, weights)
    if len(x) != len(av):
        raise ValueError("x and a must have the same length")
    return math.fsum(c * (xi - ai) ** 2 for xi, ai, c in zip(x, av, wv))


def solve_resource_qp(a: Sequence[float], B: float, weights: Sequence[float] | None = None) -> dict[str, Any]:
    """Exact solution of min sum c_i (x_i - a_i)^2, sum x <= B, x >= 0 by waterfilling on the break points 2 c_i a_i.

    ``lam`` is the shadow price = the marginal value of one more unit of the resource (-d cost*/dB).  If sum a <= B the
    constraint is slack (lam = 0, x = a).  For B = 0 the price is not unique (any lam >= max_i 2 c_i a_i); the smallest is returned."""
    av, wv = _check_problem(a, B, weights)
    n = len(av)
    if math.fsum(av) <= B:
        x = list(av)
        return {"lam": 0.0, "x": x, "cost": 0.0, "active": [True] * n, "binding": False}
    order = sorted(range(n), key=lambda i: (-2.0 * wv[i] * av[i], i))  # largest break point first
    for m in range(n, 0, -1):
        s = order[:m]
        denom = math.fsum(1.0 / (2.0 * wv[i]) for i in s)
        lam = (math.fsum(av[i] for i in s) - B) / denom
        lo = 2.0 * wv[order[m]] * av[order[m]] if m < n else 0.0  # break point of the largest excluded sector
        hi = min(2.0 * wv[i] * av[i] for i in s)
        tol = 1e-12 * max(1.0, abs(lam), hi)
        if lam >= max(lo, 0.0) - tol and lam <= hi + tol:
            lam = max(lam, 0.0)
            x = sector_response(lam, av, wv)
            return {"lam": lam, "x": x, "cost": resource_cost(x, av, wv), "active": [xi > 0 for xi in x], "binding": True}
    raise RuntimeError("waterfilling failed to find a consistent active set")  # unreachable for valid input


def dual_contraction_factor(eta: float, weights: Sequence[float] | None = None, n: int | None = None) -> float:
    """rho = 1 - eta * sum_i 1/(2 c_i): the contraction of lambda_{k+1} = (1-...) while every sector stays strictly positive.
    n = 2 unit weights gives 1 - eta (doc).  The iteration converges iff |rho| < 1, i.e. 0 < eta < 4 / sum_i (1/c_i)."""
    if eta <= 0 or not math.isfinite(eta):
        raise ValueError("eta must be positive and finite")
    if weights is None:
        if n is None or n < 1:
            raise ValueError("give weights or n")
        weights = [1.0] * n
    return 1.0 - eta * math.fsum(1.0 / (2.0 * w) for w in weights)


def dual_decomposition(a: Sequence[float], B: float, *, eta: float = 0.5, lam0: float = 0.0, iters: int = 100,
                       tol: float = 1e-12, weights: Sequence[float] | None = None) -> dict[str, Any]:
    """Dual ascent of 14.11:  x_i(lambda) = max(0, a_i - lambda/(2c_i));  lambda <- [lambda + eta (sum x - B)]_+.

    ``history`` rows (1-based k) are (k, lambda_k, x, sum x, lambda_{k+1}) - exactly the table of the document.  Stops when
    |lambda_{k+1} - lambda_k| <= tol (then ``converged``); otherwise runs ``iters`` rounds and reports converged = False.
    The multiplier is projected on [0, inf) by definition of the dual variable of an inequality constraint (not a repair)."""
    av, wv = _check_problem(a, B, weights)
    if eta <= 0 or not math.isfinite(eta) or lam0 < 0 or iters < 1:
        raise ValueError("need eta > 0, lam0 >= 0 and iters >= 1")
    lam = float(lam0)
    history: list[tuple[int, float, tuple[float, ...], float, float]] = []
    converged = False
    x = sector_response(lam, av, wv)
    for k in range(1, iters + 1):
        x = sector_response(lam, av, wv)
        total = math.fsum(x)
        nxt = max(0.0, lam + eta * (total - B))
        history.append((k, lam, tuple(x), total, nxt))
        if abs(nxt - lam) <= tol:
            converged = True
            lam = nxt
            break
        lam = nxt
    return {"lam": lam, "x": sector_response(lam, av, wv), "converged": converged, "iterations": len(history),
            "history": history, "cost": resource_cost(sector_response(lam, av, wv), av, wv),
            "rho": dual_contraction_factor(eta, wv)}


def lambda_closed_form(k: int, a: Sequence[float], B: float, eta: float, weights: Sequence[float] | None = None,
                       lam1: float = 0.0) -> float:
    """lambda_k for k = 1, 2, ... while no sector is clipped to zero:  lambda_k = lam* + rho^(k-1) (lam1 - lam*),
    lam* = (sum a - B) / sum_i 1/(2c_i), rho = 1 - eta sum_i 1/(2c_i).  For the document example (lam1 = 0, k 1-based)
    this is 2 (1 - 2^-(k-1)); the document writes 2 (1 - 2^-k) with k counted from 0."""
    av, wv = _check_problem(a, B, weights)
    if k < 1:
        raise ValueError("k is 1-based")
    s = math.fsum(1.0 / (2.0 * w) for w in wv)
    lam_star = (math.fsum(av) - B) / s
    rho = 1.0 - eta * s
    return lam_star + rho ** (k - 1) * (lam1 - lam_star)


def marginal_value(a: Sequence[float], B: float, weights: Sequence[float] | None = None, h: float = 1e-4) -> float:
    """-d cost*/dB by a central difference of the exact optimal cost (check of lam* = marginal value of one more unit)."""
    if h <= 0 or B - h < 0:
        raise ValueError("need 0 < h <= B")
    return -(solve_resource_qp(a, B + h, weights)["cost"] - solve_resource_qp(a, B - h, weights)["cost"]) / (2.0 * h)


# =============================================================================================================
# fairness (ADR-049: report both numbers)
# =============================================================================================================
def _check_shares(x: Sequence[float]) -> list[float]:
    xv = [float(v) for v in x]
    if not xv or any(not math.isfinite(v) or v < 0 for v in xv):
        raise ValueError("shares must be a non-empty finite non-negative vector")
    return xv


def jain_index(x: Sequence[float]) -> float:
    """J(x) = (sum x)^2 / (n sum x^2)  (Jain-Chiu-Hawe 1984), in [1/n, 1]; undefined for the all-zero vector (ValueError)."""
    xv = _check_shares(x)
    sq = math.fsum(v * v for v in xv)
    if sq == 0.0:
        raise ValueError("Jain index is undefined for the zero vector")
    return math.fsum(xv) ** 2 / (len(xv) * sq)


def min_share(x: Sequence[float]) -> float:
    return min(_check_shares(x))


def fairness_report(x: Sequence[float], labels: Sequence[str] | None = None) -> dict[str, Any]:
    """Both numbers together: a high J can hide the worst-off zone (0.9, 0.8, 0.4): J = 0.9130 but min-share = 0.40."""
    xv = _check_shares(x)
    names = list(labels) if labels is not None else [str(i) for i in range(len(xv))]
    if len(names) != len(xv):
        raise ValueError("labels must match x")
    worst = min(range(len(xv)), key=lambda i: (xv[i], i))
    return {"jain": jain_index(xv), "min_share": xv[worst], "worst": names[worst], "n": len(xv),
            "sum": math.fsum(xv), "sum_sq": math.fsum(v * v for v in xv)}


def allocate_shortage(demands: Sequence[float], supply: float, rule: str = "proportional") -> list[float]:
    """Share a scarce supply S among demands d (label U: the rules of doc [20 s.8] are not in this repository).

    proportional        x_i = d_i min(1, S / sum d)
    equal_share_capped  x_i = min(d_i, theta)               (max-min fair; theta solves sum x = S)
    equal_loss_capped   x_i = max(0, d_i - mu)              (everyone loses the same amount, capped by the demand;
                                                             equals the optimum of the unit-weight resource QP)
    Always sum x = min(S, sum d) and 0 <= x_i <= d_i."""
    dv = [float(v) for v in demands]
    if not dv or any(not math.isfinite(v) or v < 0 for v in dv) or not math.isfinite(supply) or supply < 0:
        raise ValueError("demands and supply must be finite and >= 0")
    if rule not in ("proportional", "equal_share_capped", "equal_loss_capped"):
        raise ValueError(f"unknown rule {rule!r}")
    total = math.fsum(dv)
    if supply >= total:
        return list(dv)
    if rule == "proportional":
        return [d * supply / total for d in dv]
    if rule == "equal_loss_capped":
        return solve_resource_qp(dv, supply)["x"]
    if rule == "equal_share_capped":
        order = sorted(range(len(dv)), key=lambda i: (dv[i], i))
        x = [0.0] * len(dv)
        left, remaining = supply, len(dv)
        for i in order:  # smallest demand first: it is satisfied in full if it is below the equal share of what is left
            share = left / remaining
            x[i] = min(dv[i], share)
            left -= x[i]
            remaining -= 1
        return x
    raise AssertionError("unreachable")  # pragma: no cover


# =============================================================================================================
# redundancy-investment game with positive externality (stylised, U; the n = 2 numbers are (C))
# =============================================================================================================
def _check_game(beta: float, c: float, eps: float, n: int) -> None:
    if beta <= 0 or c <= 0 or not (0.0 <= eps <= 1.0) or n < 2 or int(n) != n:
        raise ValueError("need beta > 0, c > 0, eps in [0, 1], integer n >= 2")


def operator_benefit(i: int, b: Sequence[float], beta: float, c: float, eps: float, subsidy: float = 0.0) -> float:
    """B_i = beta (b_i + eps sum_{j != i} b_j) - (c/2) b_i^2 (+ subsidy * b_i, a Pigou payment per unit of own investment)."""
    _check_game(beta, c, eps, max(2, len(b)))
    others = math.fsum(b) - b[i]
    return beta * (b[i] + eps * others) - 0.5 * c * b[i] ** 2 + subsidy * b[i]


def welfare(b: Sequence[float], beta: float, c: float, eps: float) -> float:
    """W(b) = sum_i B_i(b) (subsidies are transfers and cancel in W)."""
    return math.fsum(operator_benefit(i, b, beta, c, eps) for i in range(len(b)))


def best_response(others_sum: float, beta: float, c: float, eps: float, subsidy: float = 0.0) -> float:
    """argmax_b beta (b + eps S) - (c/2) b^2 + s b = (beta + s)/c - independent of the others: a dominant strategy."""
    _check_game(beta, c, eps, 2)
    return (beta + subsidy) / c


def pigou_subsidy(beta: float, eps: float, n: int = 2) -> float:
    """s = beta eps (n - 1): internalises the externality (n = 2: s = beta eps = 5 for beta = 10, eps = 0.5)."""
    _check_game(beta, 1.0, eps, n)
    return beta * eps * (n - 1)


def investment_game(beta: float, c: float, eps: float, n: int = 2) -> dict[str, Any]:
    """Nash b_N = beta/c, social optimum b_S = beta (1 + (n-1) eps)/c, ratio b_N/b_S = 1/(1 + (n-1) eps); welfare W_N, W_S and
    the welfare lost to under-investment (W_S - W_N)/W_S; the subsidy s makes the Nash equilibrium of the subsidised game equal b_S."""
    _check_game(beta, c, eps, n)
    b_n = beta / c
    b_s = beta * (1.0 + (n - 1) * eps) / c
    w_n = welfare([b_n] * n, beta, c, eps)
    w_s = welfare([b_s] * n, beta, c, eps)
    s = pigou_subsidy(beta, eps, n)
    return {"b_nash": b_n, "b_social": b_s, "ratio": b_n / b_s, "welfare_nash": w_n, "welfare_social": w_s,
            "loss_pct": 100.0 * (w_s - w_n) / w_s, "subsidy": s, "b_with_subsidy": best_response(0.0, beta, c, eps, s),
            "under_investment": b_n < b_s}
