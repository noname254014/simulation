"""MOD-GAME extras: Price of Anarchy bounds, Pigou/Braess classics (§4.4).

PoA bound for static splittable games with nonnegative polynomial latency of
degree <= p (Roughgarden-Tardos):
    PoA <= [1 - p/(p+1)^((p+1)/p)]^-1

Includes classic Pigou and Braess examples from the spec for golden tests.
"""

from __future__ import annotations

from typing import Any


def poa_bound(p: int) -> float:
    """Theoretical PoA upper bound for latency polynomials of degree p."""
    if p < 1:
        raise ValueError("p must be >= 1")
    return 1.0 / (1.0 - p / (p + 1) ** ((p + 1) / p))


def price_of_anarchy(total_cost_ue: float, total_cost_so: float) -> float:
    """Empirical PoA = C(x^UE) / C(x^SO) >= 1."""
    if total_cost_so <= 0:
        raise ValueError("SO cost must be positive.")
    return total_cost_ue / total_cost_so


def pigou_example() -> dict[str, Any]:
    """Two parallel links: latency x and constant 1; total flow 1 (§4.4, computed, not hard-coded).

    UE: x = 1 on the variable link, C_UE = 1.  SO: x = 0.5, C_SO = 0.75.  PoA = 4/3 (the p = 1 bound).
    Solved in ``traffic_equilibrium`` (marginal costs for SO).
    """
    import traffic_equilibrium as te

    links, demands = te.pigou_network(1.0)
    both = te.price_of_anarchy(links, demands)
    ue, so = both["ue"], both["so"]
    return {
        "ue_flow_variable": ue["link_flows"]["var"],
        "so_flow_variable": so["link_flows"]["var"],
        "cost_ue": ue["total_cost"],
        "cost_so": so["total_cost"],
        "poa": both["poa"],
        "expected_poa": poa_bound(1),
    }


def braess_example(N: float = 4000.0) -> dict[str, Any]:
    """Braess network (§4.4): edges s->A and B->t cost x/100, A->t and s->B cost 45, shortcut A->B cost 0.

    Computed for any N (UE and SO by path equilibration): N = 4000 gives UE 65 min without the shortcut, 80 with it,
    and SO 64.6875 min/veh (f1 = f2 = 1750, f3 = 500, total 258 750).  The "paradox ratio" is UE(with)/UE(without);
    ``poa_after`` = UE(with shortcut) / SO(with shortcut).
    """
    import traffic_equilibrium as te

    if not N > 0:
        raise ValueError("N must be positive.")
    links0, demands = te.braess_network(N, with_shortcut=False)
    kw = {"algorithm": "path_equilibration", "rg_tol": 1e-10, "max_iterations": 2000}
    pre = te.solve_equilibrium(links0, demands, objective="ue", **kw)
    links1, _ = te.braess_network(N, with_shortcut=True)
    post = te.solve_equilibrium(links1, demands, objective="ue", **kw)
    so = te.solve_equilibrium(links1, demands, objective="so", **kw)
    return {
        "pre_shortcut_ue_minutes": pre["mean_travel_time"],
        "post_shortcut_ue_minutes": post["mean_travel_time"],
        "braess_ratio": post["mean_travel_time"] / pre["mean_travel_time"],
        "so_minutes_per_vehicle": so["mean_travel_time"],
        "poa_after": post["total_cost"] / so["total_cost"],
        "spec_total_cost_so": so["total_cost"],
        "converged": bool(pre["converged"] and post["converged"] and so["converged"]),
        "note": "Computed on the Braess graph (section 4.4); values for N = 4000 match the spec.",
    }


def stackelberg_price_of_anarchy_bound() -> float:
    """PoA bound differs for Stackelberg games; return documented value for
    the Pigou-like atomic case is out of scope — provide Roughgarden bound only."""
    return poa_bound(1)


def stackelberg_enumerate(
    leader_actions: list,
    follower_cost_fn,
    leader_objective_fn,
    follower_objective_fn=None,
) -> dict:
    """Bilevel Stackelberg by enumeration (§4.5.2 simplified).

    leader_actions: discrete strategy set for the leader.
    follower_cost_fn(action) -> follower's objective value at its best response
        (caller computes UE/ Wardrop response internally, e.g. via assignment).
    leader_objective_fn(action, follower_value) -> leader cost (minimize).
    Returns best leader action, follower response values, and all candidates.
    """
    if not leader_actions:
        raise ValueError("leader_actions must be non-empty")
    candidates = []
    for action in leader_actions:
        fv = follower_cost_fn(action)
        lc = leader_objective_fn(action, fv)
        candidates.append({"action": action, "follower_value": fv, "leader_cost": lc})
    best = min(candidates, key=lambda c: c["leader_cost"])
    return {
        "best_action": best["action"],
        "best_leader_cost": best["leader_cost"],
        "best_follower_value": best["follower_value"],
        "candidates": candidates,
        "note": "Enumerated bilevel; follower assumed to reach Wardrop UE exactly.",
    }
