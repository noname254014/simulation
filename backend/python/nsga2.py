"""MOD-OPT: NSGA-II multiobjective optimizer (§11, simplified).

Non-dominated sorting + crowding distance + tournament selection + SBX-ish
blend crossover / polynomial mutation on a real-valued decision vector.
 elitism via (mu+lambda). Deterministic given seed. Small-scale demonstrator;
 not a full jMetal/DEAP port.
"""

from __future__ import annotations

import math
import random
from typing import Any, Callable, Sequence


def _dominates(a: Sequence[float], b: Sequence[float]) -> bool:
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def non_dominated_sort(objectives: list[list[float]]) -> list[list[int]]:
    """Return fronts: front 0 = Pareto front."""
    n = len(objectives)
    fronts: list[list[int]] = []
    remaining = set(range(n))
    while remaining:
        front = []
        for i in list(remaining):
            dominated_by_other = any(
                _dominates(objectives[j], objectives[i])
                for j in remaining if j != i
            )
            if not dominated_by_other:
                front.append(i)
        if not front:
            break
        fronts.append(sorted(front))
        remaining -= set(front)
    return fronts


def crowding_distance(front: list[int], objectives: list[list[float]]) -> dict[int, float]:
    """Crowding distance per individual in a front (boundary = inf)."""
    if len(front) <= 2:
        return {i: float("inf") for i in front}
    m = len(objectives[0])
    dist = {i: 0.0 for i in front}
    for k in range(m):
        ordered = sorted(front, key=lambda i: objectives[i][k])
        dist[ordered[0]] = float("inf")
        dist[ordered[-1]] = float("inf")
        span = objectives[ordered[-1]][k] - objectives[ordered[0]][k]
        if span <= 0:
            continue
        for pos in range(1, len(ordered) - 1):
            dist[ordered[pos]] += (
                objectives[ordered[pos + 1]][k] - objectives[ordered[pos - 1]][k]
            ) / span
    return dist


def nsga2(
    evaluate: Callable[[list[float]], list[float]],
    bounds: list[tuple[float, float]],
    *,
    pop_size: int = 40,
    generations: int = 50,
    seed: int = 0,
    eta_c: float = 15.0,
    eta_m: float = 20.0,
    mutation_prob: float | None = None,
) -> dict[str, Any]:
    """Run NSGA-II; evaluate(x) returns list of objective values (minimize).

    bounds: [(lo, hi)] per decision variable.
    Returns final Pareto front (decision vectors + objectives).
    """
    rng = random.Random(seed)
    dim = len(bounds)
    if dim == 0 or pop_size < 4:
        raise ValueError("need bounds and pop_size >= 4")
    if mutation_prob is None:
        mutation_prob = 1.0 / dim

    def rand_individual() -> list[float]:
        return [rng.uniform(lo, hi) for lo, hi in bounds]

    def sbx(p1: list[float], p2: list[float]) -> list[float]:
        # Simulated binary crossover, one gene at a time.
        out = []
        for a, b, (lo, hi) in zip(p1, p2, bounds):
            if a == b or rng.random() < 0.5:
                out.append(a if rng.random() < 0.5 else b)
                continue
            if a < b:
                y1, y2 = a, b
            else:
                y1, y2 = b, a
            beta = 2.0 - rng.random() ** (1.0 / (eta_c + 1.0))
            alpha = 2.0 - beta ** (-(eta_c + 1.0))
            c1 = 0.5 * ((y1 + y2) - beta * (y2 - y1))
            c2 = 0.5 * ((y1 + y2) + beta * (y2 - y1))
            c = c1 if rng.random() < 0.5 else c2
            if c < lo:
                c = lo - 0.5 * (lo - c1) if abs(lo - c1) < abs(lo - c2) else lo - 0.5 * (lo - c2)
            elif c > hi:
                c = hi + 0.5 * (c1 - hi) if abs(hi - c1) < abs(hi - c2) else hi + 0.5 * (c2 - hi)
            out.append(min(hi, max(lo, c)))
        return out

    def mutate(x: list[float]) -> list[float]:
        out = list(x)
        for i, (lo, hi) in enumerate(bounds):
            if rng.random() < mutation_prob:
                u = rng.random()
                if u < 0.5:
                    delta = (2 * u) ** (1.0 / (eta_m + 1.0)) - 1.0
                else:
                    delta = 1.0 - (2 * (1 - u)) ** (1.0 / (eta_m + 1.0))
                out[i] = min(hi, max(lo, out[i] + delta * (hi - lo)))
        return out

    population = [rand_individual() for _ in range(pop_size)]
    evals = [evaluate(x) for x in population]

    for _gen in range(generations):
        # tournament selection
        def tournament(cands: list[int]) -> int:
            a, b = rng.sample(cands, 2)
            fa = fronts_rank[a]
            fb = fronts_rank[b]
            if fa != fb:
                return a if fa < fb else b
            return a if crowd[a] >= crowd[b] else b

        fronts = non_dominated_sort(evals)
        fronts_rank = {}
        crowd = {}
        for rank, front in enumerate(fronts):
            for i in front:
                fronts_rank[i] = rank
            crowd.update(crowding_distance(front, evals))
        children = []
        while len(children) < pop_size:
            p1 = population[tournament(list(range(pop_size)))]
            p2 = population[tournament(list(range(pop_size)))]
            c = sbx(p1, p2) if rng.random() < 0.9 else list(rng.choice([p1, p2]))
            children.append(mutate(c))
        child_evals = [evaluate(x) for x in children]
        combined_x = population + children
        combined_f = evals + child_evals
        fronts = non_dominated_sort(combined_f)
        # environmental selection: fill pop_size by fronts then crowding
        new_pop_idx = []
        for front in fronts:
            if len(new_pop_idx) + len(front) <= pop_size:
                new_pop_idx.extend(front)
            else:
                cd = crowding_distance(front, combined_f)
                ordered = sorted(front, key=lambda i: cd[i], reverse=True)
                new_pop_idx.extend(ordered[: pop_size - len(new_pop_idx)])
                break
        population = [combined_x[i] for i in new_pop_idx]
        evals = [combined_f[i] for i in new_pop_idx]

    fronts = non_dominated_sort(evals)
    pareto_idx = fronts[0] if fronts else []
    return {
        "pareto_front": [
            {"x": population[i], "f": evals[i]} for i in sorted(pareto_idx)
        ],
        "pareto_size": len(pareto_idx),
        "population_size": len(population),
        "generations": generations,
        "seed": seed,
        "note": "NSGA-II simplified (SBX/mutation simplified); deterministic per seed.",
    }
