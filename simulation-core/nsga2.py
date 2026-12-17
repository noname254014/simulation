"""MOD-OPT: NSGA-II multiobjective optimizer (section 11.5).

Two entry points live here:

* ``nsga2`` -- the *legacy* demonstrator called by ``analysis.py``: non-dominated sorting + crowding + tournament with an
  "SBX-ish" crossover whose spread factor is always > 1 (offspring never fall between the parents) and a budget of
  ``pop_size * (generations + 1)`` evaluations.  Kept byte-for-byte so the stored ``analysis`` results do not move; it is
  **not** the algorithm of DOC-02 section 11.5.
* ``nsga2_spec`` -- Deb et al. (2002) as the document specifies it: fast non-dominated sort O(m N^2), crowding distance,
  binary tournament on the crowded-comparison operator, **bounded SBX** crossover, **polynomial mutation**, (mu + lambda)
  elitism, a **fixed simulation budget** N_pop x G (default 40 x 25 = 1000 evaluations, label U; the initial population
  is generation 1), results deterministic in the seed through named RNG streams (DAT-PRM-15), and the hypervolume of the
  first front recorded per generation as the convergence indicator (two objectives; the reference point is the user's).
"""

from __future__ import annotations

import hashlib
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


# =============================================================================================================
# DOC-02 section 11.5: NSGA-II (Deb 2002), fixed budget, named RNG streams
# =============================================================================================================
def stream_seed(master: int, *key: Any) -> int:
    """64-bit seed of the RNG stream named by ``key`` under the master seed (DAT-PRM-15: one stream per component).

    SHA-256 of ``master|key`` -- platform independent, and adding or removing one component never shifts the numbers of
    another (the property CRN needs).  Consecutive integer seeds for unsplit generators are not used.
    """
    text = "|".join(["nsga2", str(int(master)), *(str(k) for k in key)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def fast_non_dominated_sort(objectives: Sequence[Sequence[float]]) -> list[list[int]]:
    """Deb's fast non-dominated sort, O(m N^2): front 0 = non-dominated set; indices ascending inside a front."""
    n = len(objectives)
    dominated_by: list[list[int]] = [[] for _ in range(n)]
    count = [0] * n
    fronts: list[list[int]] = [[]]
    for p in range(n):
        for q in range(n):
            if p == q:
                continue
            if _dominates(objectives[p], objectives[q]):
                dominated_by[p].append(q)
            elif _dominates(objectives[q], objectives[p]):
                count[p] += 1
        if count[p] == 0:
            fronts[0].append(p)
    i = 0
    while fronts[i]:
        nxt: list[int] = []
        for p in fronts[i]:
            for q in dominated_by[p]:
                count[q] -= 1
                if count[q] == 0:
                    nxt.append(q)
        i += 1
        fronts.append(sorted(nxt))
    return [sorted(f) for f in fronts[:-1]]


def sbx_bounded(y_a: float, y_b: float, lo: float, hi: float, eta: float, u1: float, u2: float) -> tuple[float, float]:
    """Bounded simulated binary crossover of one gene (the NSGA-II reference implementation), two children in [lo, hi].

    ``u1`` drives the child toward the lower parent, ``u2`` toward the upper one; for u uniform in (0, 1) the spread factor
    can be below 1 (children between the parents) as well as above 1, with the distribution index ``eta``.
    """
    if hi <= lo:
        raise ValueError("need lo < hi.")
    if abs(y_a - y_b) < 1e-14:
        return y_a, y_b
    y1, y2 = (y_a, y_b) if y_a < y_b else (y_b, y_a)
    gap = y2 - y1

    def spread(beta: float, u: float) -> float:
        alpha = 2.0 - beta ** (-(eta + 1.0))
        if u <= 1.0 / alpha:
            return (u * alpha) ** (1.0 / (eta + 1.0))
        return (1.0 / (2.0 - u * alpha)) ** (1.0 / (eta + 1.0))

    c1 = 0.5 * ((y1 + y2) - spread(1.0 + 2.0 * (y1 - lo) / gap, u1) * gap)
    c2 = 0.5 * ((y1 + y2) + spread(1.0 + 2.0 * (hi - y2) / gap, u2) * gap)
    return min(hi, max(lo, c1)), min(hi, max(lo, c2))


def polynomial_mutation(y: float, lo: float, hi: float, eta: float, u: float) -> float:
    """Bounded polynomial mutation of one gene (Deb): the step is scaled by the distance to the nearer bound."""
    if hi <= lo:
        raise ValueError("need lo < hi.")
    d1, d2 = (y - lo) / (hi - lo), (hi - y) / (hi - lo)
    power = 1.0 / (eta + 1.0)
    if u <= 0.5:
        val = 2.0 * u + (1.0 - 2.0 * u) * (1.0 - d1) ** (eta + 1.0)
        dq = val**power - 1.0
    else:
        val = 2.0 * (1.0 - u) + 2.0 * (u - 0.5) * (1.0 - d2) ** (eta + 1.0)
        dq = 1.0 - val**power
    return min(hi, max(lo, y + dq * (hi - lo)))


def _rank_and_crowd(objs: Sequence[Sequence[float]]) -> tuple[dict[int, int], dict[int, float], list[list[int]]]:
    fronts = fast_non_dominated_sort(objs)
    rank: dict[int, int] = {}
    crowd: dict[int, float] = {}
    for r, front in enumerate(fronts):
        for i in front:
            rank[i] = r
        crowd.update(crowding_distance(front, [list(o) for o in objs]))
    return rank, crowd, fronts


def nsga2_spec(
    evaluate: Callable[[list[float]], Sequence[float]],
    bounds: Sequence[tuple[float, float]],
    *,
    pop_size: int = 40,
    generations: int = 25,
    seed: int = 0,
    eta_c: float = 15.0,
    eta_m: float = 20.0,
    crossover_prob: float = 0.9,
    mutation_prob: float | None = None,
    hv_ref: Sequence[float] | None = None,
    max_evaluations: int | None = None,
) -> dict[str, Any]:
    """NSGA-II with a fixed budget of ``pop_size * generations`` evaluations (the initial population is generation 1).

    ``evaluate(x)`` returns the minimised objectives (finite, same length every call; anything else raises: a failed
    evaluation is never replaced by a default).  Streams: init / selection / crossover / mutation are separate and named,
    so the initial population is the same for every ``generations``.  ``hv_ref`` (two objectives) records the hypervolume of
    the first front after every generation.  The result lists the final first front sorted by (f1, x); the number of
    ``evaluate`` calls is returned and equals the budget.
    """
    dim = len(bounds)
    if dim == 0 or any(hi <= lo for lo, hi in bounds):
        raise ValueError("need bounds with lo < hi.")
    if pop_size < 4 or pop_size % 2 or generations < 1:
        raise ValueError("pop_size must be an even number >= 4 and generations >= 1.")
    if not (0.0 <= crossover_prob <= 1.0) or eta_c < 0 or eta_m < 0:
        raise ValueError("invalid operator parameters.")
    budget = pop_size * generations
    if max_evaluations is not None and budget > max_evaluations:
        raise ValueError(f"budget {budget} = pop_size x generations exceeds max_evaluations={max_evaluations}.")
    p_mut = 1.0 / dim if mutation_prob is None else mutation_prob
    r_init, r_sel, r_cx, r_mut = (random.Random(stream_seed(seed, name)) for name in ("init", "select", "crossover", "mutate"))
    n_obj: list[int] = []
    calls = {"n": 0}

    def run(x: list[float]) -> list[float]:
        calls["n"] += 1
        f = [float(v) for v in evaluate(list(x))]
        if not f or any(not math.isfinite(v) for v in f):
            raise ValueError(f"evaluate returned a non-finite or empty objective vector for x={x}.")
        if not n_obj:
            n_obj.append(len(f))
        elif len(f) != n_obj[0]:
            raise ValueError("evaluate must return the same number of objectives every time.")
        return f

    if hv_ref is not None and len(hv_ref) != 2:
        raise ValueError("hv_ref must have two coordinates.")

    pop = [[r_init.uniform(lo, hi) for lo, hi in bounds] for _ in range(pop_size)]
    objs = [run(x) for x in pop]
    history: list[dict[str, Any]] = []

    def log(gen: int) -> None:
        fronts = fast_non_dominated_sort(objs)
        entry: dict[str, Any] = {"generation": gen, "n_evaluations": calls["n"], "front_size": len(fronts[0])}
        if hv_ref is not None and n_obj[0] == 2:
            from optimize import hypervolume_2d

            entry["hypervolume"] = hypervolume_2d([objs[i] for i in fronts[0]], hv_ref)
        history.append(entry)

    log(1)
    for gen in range(2, generations + 1):
        rank, crowd, _ = _rank_and_crowd(objs)

        def tournament() -> int:
            a, b = r_sel.sample(range(pop_size), 2)
            if rank[a] != rank[b]:
                return a if rank[a] < rank[b] else b
            if crowd[a] != crowd[b]:
                return a if crowd[a] > crowd[b] else b
            return a if r_sel.random() < 0.5 else b

        children: list[list[float]] = []
        while len(children) < pop_size:
            pa, pb = pop[tournament()], pop[tournament()]
            ca, cb = list(pa), list(pb)
            if r_cx.random() < crossover_prob:
                for j, (lo, hi) in enumerate(bounds):
                    if r_cx.random() <= 0.5:
                        x1, x2 = sbx_bounded(pa[j], pb[j], lo, hi, eta_c, r_cx.random(), r_cx.random())
                        if r_cx.random() <= 0.5:
                            x1, x2 = x2, x1
                        ca[j], cb[j] = x1, x2
            for child in (ca, cb):
                for j, (lo, hi) in enumerate(bounds):
                    if r_mut.random() < p_mut:
                        child[j] = polynomial_mutation(child[j], lo, hi, eta_m, r_mut.random())
                children.append(child)
        child_objs = [run(x) for x in children[:pop_size]]
        all_x, all_f = pop + children[:pop_size], objs + child_objs
        keep: list[int] = []
        for front in fast_non_dominated_sort(all_f):
            if len(keep) + len(front) <= pop_size:
                keep.extend(front)
            else:
                cd = crowding_distance(front, [list(o) for o in all_f])
                keep.extend(sorted(front, key=lambda i: (-cd[i], i))[: pop_size - len(keep)])
                break
        pop, objs = [all_x[i] for i in keep], [all_f[i] for i in keep]
        log(gen)
    assert calls["n"] == budget
    first = fast_non_dominated_sort(objs)[0]
    front = sorted(({"x": pop[i], "f": objs[i]} for i in first), key=lambda e: (e["f"], e["x"]))
    return {
        "pareto_front": front,
        "pareto_size": len(front),
        "population": [{"x": x, "f": f} for x, f in zip(pop, objs)],
        "n_evaluations": calls["n"],
        "pop_size": pop_size,
        "generations": generations,
        "seed": seed,
        "history": history,
        "hypervolume": history[-1].get("hypervolume"),
        "note": "NSGA-II (Deb 2002): fast non-dominated sort, crowding, binary tournament, bounded SBX, polynomial mutation, "
        "fixed budget N_pop x G; deterministic per seed via named streams. T (algorithm) / U (N_pop, G).",
    }
