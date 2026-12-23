"""MOD-CORTEX: constrained MDPs, Lagrangian duality and primal-dual learning (DOC-02 section 14.4).

For a finite CMDP the optimum is a STOCHASTIC policy found by a linear program over occupancy measures (Altman 1999):
    max  sum_{s,a} rho(s,a) r(s,a)
    s.t. sum_a rho(s',a) - gamma sum_{s,a} P(s'|s,a) rho(s,a) = mu0(s')     (flow conservation)
         sum_{s,a} rho(s,a) c(s,a) <= d ,   rho >= 0
and pi(a|s) = rho(s,a) / sum_a' rho(s,a').  Strong duality (Lagrangian L(pi, lam) = J_r - lam (J_c - d), lam >= 0) holds
under Slater's condition (a strictly feasible policy exists); ``cmdp_occupancy_lp`` reports it.

* ``constrained_bandit_lp``   one state, several actions (the section 14.4 example: p* = (7/15, 0, 8/15), lam* = 14/3).
* ``cmdp_occupancy_lp`` / ``evaluate_policy``   tabular discounted CMDP.
* ``primal_dual``   dual ascent  lam <- max(0, lam + eta (c(a_t) - d)); returns the AVERAGE policy.  The last iterate is a
                    deterministic policy that oscillates (a0 <-> a2 in the example) and is never to be deployed.
Status labels: T = theory (Altman 1999), C = reproduced by code.
"""

from __future__ import annotations

import math
from typing import Any, Hashable, Mapping, Sequence

import numpy as np

_TOL = 1e-9


def _finite(name: str, values: Sequence[float]) -> list[float]:
    out = [float(v) for v in values]
    if any(not math.isfinite(v) for v in out):
        raise ValueError(f"{name} must be finite")
    return out


# ------------------------------------------------------------------------------------------------ one-state CMDP


def lagrangian_values(rewards: Sequence[float], costs: Sequence[float], budget: float, lam: float) -> list[float]:
    """L(a; lam) = r_a - lam (c_a - d)."""
    return [r - lam * (c - budget) for r, c in zip(rewards, costs)]


def dual_function(rewards: Sequence[float], costs: Sequence[float], budget: float, lam: float) -> float:
    """g(lam) = lam d + max_a (r_a - lam c_a)  (upper bound on the constrained optimum for every lam >= 0)."""
    return max(lagrangian_values(rewards, costs, budget, lam))


def constrained_bandit_lp(rewards: Sequence[float], costs: Sequence[float], budget: float) -> dict[str, Any]:
    """max_p r'p  s.t. c'p <= d, sum p = 1, p >= 0.   lam* minimises the (piecewise-linear, convex) dual g(lam) over lam >= 0;
    strong duality (LP) gives g(lam*) = optimum.  The support has at most two actions (one binding constraint)."""
    from scipy.optimize import linprog

    r, c = _finite("rewards", rewards), _finite("costs", costs)
    d = float(budget)
    if len(r) != len(c) or not r or not math.isfinite(d):
        raise ValueError("rewards/costs must be non-empty, equal length, with a finite budget")
    n = len(r)
    res = linprog(-np.array(r), A_ub=[c], b_ub=[d], A_eq=[np.ones(n)], b_eq=[1.0], bounds=[(0.0, None)] * n, method="highs")
    if res.status != 0:
        return {"status": "infeasible", "message": "no action mixture satisfies the cost budget (min cost > d)"}
    p = [max(0.0, float(v)) for v in res.x]
    total = sum(p)
    p = [v / total for v in p]
    # dual optimum: the minimum of g over lam >= 0 is attained at 0 or at a breakpoint (r_i - r_j)/(c_i - c_j) > 0
    cand = {0.0}
    for i in range(n):
        for j in range(n):
            if c[i] != c[j]:
                lam = (r[i] - r[j]) / (c[i] - c[j])
                if lam > 0.0 and math.isfinite(lam):
                    cand.add(lam)
    lam_star = min(sorted(cand), key=lambda L: (dual_function(r, c, d, L), L))
    reward = sum(pi * ri for pi, ri in zip(p, r))
    cost = sum(pi * ci for pi, ci in zip(p, c))
    feasible_det = [i for i in range(n) if c[i] <= d + _TOL]
    best_det = max(feasible_det, key=lambda i: (r[i], -i)) if feasible_det else None
    return {
        "status": "ok",
        "p": p,
        "reward": reward,
        "cost": cost,
        "binding": abs(cost - d) <= 1e-7,
        "lambda_star": lam_star,
        "dual_value": dual_function(r, c, d, lam_star),
        "lagrangian": lagrangian_values(r, c, d, lam_star),
        "support": [i for i, pi in enumerate(p) if pi > 1e-9],
        "best_deterministic": best_det,
        "best_deterministic_reward": r[best_det] if best_det is not None else None,
        "randomisation_gain": reward - r[best_det] if best_det is not None else None,
    }


def primal_dual(
    rewards: Sequence[float],
    costs: Sequence[float],
    budget: float,
    eta: float = 0.5,
    T: int = 5000,
    checkpoints: Sequence[int] = (100, 1000, 5000),
) -> dict[str, Any]:
    """PRIMAL_DUAL(r, c, d, eta): a_t = argmax_a [r(a) - lam c(a)] (ties -> smallest index); lam <- max(0, lam + eta (c(a_t) - d)).
    Returns the AVERAGE policy p_bar = count / T (deployable) and, for contrast, the last iterate (deterministic: do NOT deploy).
    eta = 0.5 reproduces the section 14.4 table exactly."""
    r, c = _finite("rewards", rewards), _finite("costs", costs)
    d = float(budget)
    if len(r) != len(c) or not r or not (math.isfinite(d) and math.isfinite(eta) and eta > 0.0) or int(T) != T or T < 1:
        raise ValueError("bad arguments")
    n = len(r)
    lam = 0.0
    counts = [0] * n
    snaps: dict[int, dict[str, Any]] = {}
    marks = set(int(k) for k in checkpoints)
    last = 0
    for t in range(1, int(T) + 1):
        last = max(range(n), key=lambda i: (r[i] - lam * c[i], -i))
        lam = max(0.0, lam + eta * (c[last] - d))
        counts[last] += 1
        if t in marks or t == T:
            p = [k / t for k in counts]
            snaps[t] = {"p": p, "reward": sum(a * b for a, b in zip(p, r)), "cost": sum(a * b for a, b in zip(p, c)), "lambda": lam}
    p_bar = [k / T for k in counts]
    cost_bar = sum(a * b for a, b in zip(p_bar, c))
    return {
        "p_bar": p_bar,
        "reward_bar": sum(a * b for a, b in zip(p_bar, r)),
        "cost_bar": cost_bar,
        "constraint_violation": max(0.0, cost_bar - d),
        "lambda": lam,
        "last_action": last,
        "last_iterate_policy": [1.0 if i == last else 0.0 for i in range(n)],
        "last_iterate_deployable": False,
        "checkpoints": snaps,
    }


# ------------------------------------------------------------------------------------------------ tabular discounted CMDP


def expected_sa(transitions: Mapping[tuple[Hashable, Hashable], Sequence[tuple[Hashable, float]]], values: Mapping[tuple, float]) -> dict[tuple, float]:
    """Convert (s, a, s')-keyed rewards/costs (the layout of ``shield.cmdp_value_iteration``) to expected (s, a) values."""
    return {(s, a): sum(p * values.get((s, a, s2), 0.0) for s2, p in nxt) for (s, a), nxt in transitions.items()}


def _index(states: Sequence[Hashable], actions: Sequence[Hashable], transitions: Mapping, mu0: Mapping[Hashable, float] | Hashable):
    sidx = {s: i for i, s in enumerate(states)}
    if len(sidx) != len(states):
        raise ValueError("duplicate states")
    if isinstance(mu0, Mapping):
        mu = np.zeros(len(states))
        for s, pr in mu0.items():
            mu[sidx[s]] = float(pr)
    else:
        mu = np.zeros(len(states))
        mu[sidx[mu0]] = 1.0
    if abs(mu.sum() - 1.0) > 1e-9 or np.any(mu < 0.0):
        raise ValueError("mu0 must be a probability distribution")
    P = np.zeros((len(states), len(actions), len(states)))
    for si, s in enumerate(states):
        for ai, a in enumerate(actions):
            nxt = transitions.get((s, a), [])
            if not nxt:
                raise ValueError(f"missing transition for ({s!r}, {a!r})")
            tot = 0.0
            for s2, pr in nxt:
                if pr < 0.0:
                    raise ValueError("negative probability")
                P[si, ai, sidx[s2]] += pr
                tot += pr
            if abs(tot - 1.0) > 1e-9:
                raise ValueError(f"transition probabilities of ({s!r}, {a!r}) sum to {tot}")
    return sidx, mu, P


def cmdp_occupancy_lp(
    states: Sequence[Hashable],
    actions: Sequence[Hashable],
    transitions: Mapping[tuple[Hashable, Hashable], Sequence[tuple[Hashable, float]]],
    reward_sa: Mapping[tuple[Hashable, Hashable], float],
    cost_sa: Mapping[tuple[Hashable, Hashable], float],
    mu0: Mapping[Hashable, float] | Hashable,
    gamma: float,
    budget: float,
) -> dict[str, Any]:
    """Optimal stochastic policy of  max J_r  s.t.  J_c <= d  (discounted, single constraint) by the occupancy-measure LP."""
    from scipy.optimize import linprog

    if not (math.isfinite(gamma) and 0.0 <= gamma < 1.0) or not math.isfinite(budget):
        raise ValueError("need 0 <= gamma < 1 and a finite budget")
    sidx, mu, P = _index(states, actions, transitions, mu0)
    nS, nA = len(states), len(actions)
    r = np.array([[float(reward_sa.get((s, a), 0.0)) for a in actions] for s in states])
    c = np.array([[float(cost_sa.get((s, a), 0.0)) for a in actions] for s in states])
    # flow: sum_a rho(s',a) - gamma sum_{s,a} P(s'|s,a) rho(s,a) = mu0(s')
    A_eq = np.zeros((nS, nS * nA))
    for s2 in range(nS):
        for s in range(nS):
            for a in range(nA):
                A_eq[s2, s * nA + a] = (1.0 if s == s2 else 0.0) - gamma * P[s, a, s2]
    kwargs = dict(A_eq=A_eq, b_eq=mu, bounds=[(0.0, None)] * (nS * nA), method="highs")
    res = linprog(-r.ravel(), A_ub=[c.ravel()], b_ub=[float(budget)], **kwargs)
    min_cost = linprog(c.ravel(), **kwargs)
    min_c = float(min_cost.fun) if min_cost.status == 0 else None
    if res.status != 0:
        return {"status": "infeasible", "min_expected_cost": min_c, "message": "no policy meets the cost budget"}
    rho = np.maximum(res.x.reshape(nS, nA), 0.0)
    policy: dict[Hashable, dict[Hashable, float]] = {}
    unvisited: list[Hashable] = []
    for si, s in enumerate(states):
        tot = rho[si].sum()
        if tot > 1e-12:
            policy[s] = {a: float(rho[si, ai] / tot) for ai, a in enumerate(actions)}
        else:  # zero occupancy: the policy is irrelevant; fix the smallest index so that it stays deterministic
            policy[s] = {a: (1.0 if ai == 0 else 0.0) for ai, a in enumerate(actions)}
            unvisited.append(s)
    marg = getattr(getattr(res, "ineqlin", None), "marginals", None)
    jr, jc = float((rho * r).sum()), float((rho * c).sum())
    return {
        "status": "ok",
        "policy": policy,
        "occupancy": {(s, a): float(rho[si, ai]) for si, s in enumerate(states) for ai, a in enumerate(actions)},
        "J_reward": jr,
        "J_cost": jc,
        "binding": abs(jc - budget) <= 1e-7,
        "lambda_star": float(-marg[0]) if marg is not None else None,
        "min_expected_cost": min_c,
        "slater": min_c is not None and min_c < budget - 1e-9,
        "unvisited_states": unvisited,
        "n_randomised_states": sum(1 for s, pol in policy.items() if s not in unvisited and max(pol.values()) < 1.0 - 1e-9),
    }


def evaluate_policy(
    states: Sequence[Hashable],
    actions: Sequence[Hashable],
    transitions: Mapping,
    reward_sa: Mapping,
    cost_sa: Mapping,
    mu0: Mapping[Hashable, float] | Hashable,
    gamma: float,
    policy: Mapping[Hashable, Mapping[Hashable, float]],
) -> dict[str, float]:
    """Discounted J_r, J_c of a (stochastic) stationary policy: v = (I - gamma P_pi)^-1 r_pi, J = mu0' v."""
    if not (math.isfinite(gamma) and 0.0 <= gamma < 1.0):
        raise ValueError("need 0 <= gamma < 1")
    _, mu, P = _index(states, actions, transitions, mu0)
    nS = len(states)
    pi = np.array([[float(policy[s].get(a, 0.0)) for a in actions] for s in states])
    if np.any(pi < -1e-12) or np.any(np.abs(pi.sum(axis=1) - 1.0) > 1e-9):
        raise ValueError("policy rows must be probability distributions")
    P_pi = np.einsum("sa,sat->st", pi, P)
    r_pi = np.array([sum(pi[si, ai] * float(reward_sa.get((s, a), 0.0)) for ai, a in enumerate(actions)) for si, s in enumerate(states)])
    c_pi = np.array([sum(pi[si, ai] * float(cost_sa.get((s, a), 0.0)) for ai, a in enumerate(actions)) for si, s in enumerate(states)])
    M = np.eye(nS) - gamma * P_pi
    return {"J_reward": float(mu @ np.linalg.solve(M, r_pi)), "J_cost": float(mu @ np.linalg.solve(M, c_pi))}
