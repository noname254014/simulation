"""DOC-02 §11.5: NSGA-II (Deb 2002) with a fixed 40 x 25 = 1000 evaluation budget; Schaffer N.1 front and hypervolume."""

from __future__ import annotations

import hashlib
import json
import math
import random

import pytest

import nsga2

SCHAFFER = lambda x: [x[0] ** 2, (x[0] - 2.0) ** 2]  # noqa: E731  Pareto set x in [0, 2]; HV(ref=(4,4)) = 40/3
HV_EXACT = 40.0 / 3.0
QUAD2 = lambda x: [x[0] ** 2 + x[1] ** 2, (x[0] - 1.0) ** 2 + (x[1] - 1.0) ** 2]  # noqa: E731  set: the diagonal segment
HV_QUAD2 = 9.0 - 2.0 / 3.0  # ref (3, 3): r^2 - 2/3


# --------------------------------------------------------------------------- fast non-dominated sort
def test_fast_sort_known_fronts():
    pts = [[1, 5], [2, 3], [3, 1], [2, 4], [3, 3], [4, 4], [5, 5]]
    fronts = nsga2.fast_non_dominated_sort(pts)
    assert fronts == [[0, 1, 2], [3, 4], [5], [6]]


def test_fast_sort_handles_duplicates_and_ties_like_the_legacy_sort():
    rng = random.Random(7)
    for trial in range(30):
        n = rng.randint(1, 40)
        pts = [[float(rng.randint(0, 6)) for _ in range(rng.choice((2, 3)))] for _ in range(n)]
        pts = [p[:2] if trial % 2 else p for p in pts]
        fast = nsga2.fast_non_dominated_sort(pts)
        assert fast == nsga2.non_dominated_sort(pts)
        assert sorted(i for f in fast for i in f) == list(range(n))  # a partition
        for r, front in enumerate(fast):
            for i in front:
                assert not any(nsga2._dominates(pts[j], pts[i]) for j in front)  # no member dominated inside its front
                if r > 0:
                    assert any(nsga2._dominates(pts[j], pts[i]) for j in fast[r - 1])  # each is dominated from the front above


def test_fast_sort_edge_cases():
    assert nsga2.fast_non_dominated_sort([]) == []
    assert nsga2.fast_non_dominated_sort([[1.0, 1.0]]) == [[0]]
    assert nsga2.fast_non_dominated_sort([[1.0, 1.0], [1.0, 1.0]]) == [[0, 1]]  # equal points do not dominate each other


def test_crowding_distance_boundary_infinite_and_interior_formula():
    objs = [[0.0, 4.0], [1.0, 2.0], [3.0, 1.0], [4.0, 0.0]]
    cd = nsga2.crowding_distance([0, 1, 2, 3], objs)
    assert cd[0] == cd[3] == math.inf
    assert cd[1] == pytest.approx((3.0 - 0.0) / 4.0 + (4.0 - 1.0) / 4.0)  # (f1 gap + f2 gap), each normalised by its span
    assert cd[2] == pytest.approx((4.0 - 1.0) / 4.0 + (2.0 - 0.0) / 4.0)


# --------------------------------------------------------------------------- operators
def test_sbx_matches_the_reference_formula():
    y1, y2, lo, hi, eta, u1, u2 = 0.4, 0.6, 0.0, 1.0, 15.0, 0.3, 0.8
    gap = y2 - y1
    beta1 = 1.0 + 2.0 * (y1 - lo) / gap
    alpha1 = 2.0 - beta1 ** -(eta + 1.0)
    bq1 = (u1 * alpha1) ** (1 / (eta + 1)) if u1 <= 1 / alpha1 else (1 / (2 - u1 * alpha1)) ** (1 / (eta + 1))
    beta2 = 1.0 + 2.0 * (hi - y2) / gap
    alpha2 = 2.0 - beta2 ** -(eta + 1.0)
    bq2 = (u2 * alpha2) ** (1 / (eta + 1)) if u2 <= 1 / alpha2 else (1 / (2 - u2 * alpha2)) ** (1 / (eta + 1))
    expected = (0.5 * ((y1 + y2) - bq1 * gap), 0.5 * ((y1 + y2) + bq2 * gap))
    assert nsga2.sbx_bounded(0.6, 0.4, lo, hi, eta, u1, u2) == pytest.approx(expected, rel=1e-13)  # parent order irrelevant


def test_sbx_children_can_fall_between_the_parents_and_stay_in_bounds():
    rng = random.Random(3)
    inside = outside = 0
    for _ in range(4000):
        a, b = rng.uniform(0.2, 0.8), rng.uniform(0.2, 0.8)
        if abs(a - b) < 1e-6:
            continue
        c1, c2 = nsga2.sbx_bounded(a, b, 0.0, 1.0, 15.0, rng.random(), rng.random())
        assert 0.0 <= c1 <= 1.0 and 0.0 <= c2 <= 1.0
        lo_p, hi_p = min(a, b), max(a, b)
        inside += lo_p <= c1 <= hi_p
        outside += c1 < lo_p
    assert 0.35 < inside / (inside + outside) < 0.65  # the spread factor is below 1 about half the time (the legacy operator: never)
    assert nsga2.sbx_bounded(0.5, 0.5, 0.0, 1.0, 15.0, 0.3, 0.7) == (0.5, 0.5)  # identical parents are copied
    c1, c2 = nsga2.sbx_bounded(0.01, 0.99, 0.0, 1.0, 2.0, 0.05, 0.99)  # parents at the walls: clipped, never outside
    assert 0.0 <= c1 <= 1.0 and 0.0 <= c2 <= 1.0
    with pytest.raises(ValueError):
        nsga2.sbx_bounded(0.1, 0.2, 1.0, 1.0, 15.0, 0.5, 0.5)


def test_polynomial_mutation_bounds_and_distribution_index():
    for y in (0.0, 0.3, 1.0):
        for u in (0.0, 0.1, 0.5, 0.9, 1.0):
            assert 0.0 <= nsga2.polynomial_mutation(y, 0.0, 1.0, 20.0, u) <= 1.0
    assert nsga2.polynomial_mutation(0.0, 0.0, 1.0, 20.0, 0.1) == 0.0  # cannot step below a wall
    assert nsga2.polynomial_mutation(1.0, 0.0, 1.0, 20.0, 0.9) == 1.0
    grid = [(k + 0.5) / 200 for k in range(200)]
    spread = lambda eta: sum(abs(nsga2.polynomial_mutation(0.5, 0.0, 1.0, eta, u) - 0.5) for u in grid) / 200  # noqa: E731
    assert spread(5.0) > spread(20.0) > spread(100.0)  # larger eta = smaller perturbations
    mean = sum(nsga2.polynomial_mutation(0.5, 0.0, 1.0, 20.0, u) for u in grid) / 200
    assert mean == pytest.approx(0.5, abs=5e-3)  # symmetric about the parent in the interior
    with pytest.raises(ValueError):
        nsga2.polynomial_mutation(0.5, 1.0, 1.0, 20.0, 0.5)


# --------------------------------------------------------------------------- RNG streams
def test_stream_seed_is_a_named_stable_hash():
    assert nsga2.stream_seed(0, "init") == int.from_bytes(hashlib.sha256(b"nsga2|0|init").digest()[:8], "big")
    assert nsga2.stream_seed(0, "init") != nsga2.stream_seed(0, "select") != nsga2.stream_seed(1, "select")
    assert nsga2.stream_seed(1, "init") != nsga2.stream_seed(2, "init")
    assert len({nsga2.stream_seed(m, "init") for m in range(1, 200)}) == 199  # consecutive masters: unrelated streams


# --------------------------------------------------------------------------- the algorithm: budget, determinism, convergence
def test_budget_is_exactly_pop_times_generations_and_counts_every_call():
    calls = []

    def counted(x):
        calls.append(tuple(x))
        return SCHAFFER(x)

    r = nsga2.nsga2_spec(counted, [(-5.0, 5.0)], seed=1)  # defaults: 40 x 25
    assert len(calls) == r["n_evaluations"] == 1000 == 40 * 25
    assert [h["n_evaluations"] for h in r["history"]] == [40 * g for g in range(1, 26)]
    with pytest.raises(ValueError, match="exceeds max_evaluations"):
        nsga2.nsga2_spec(SCHAFFER, [(-5.0, 5.0)], pop_size=40, generations=26, max_evaluations=1000)
    assert nsga2.nsga2_spec(SCHAFFER, [(-5.0, 5.0)], max_evaluations=1000)["n_evaluations"] == 1000


def test_schaffer_front_and_hypervolume_against_the_document():
    r = nsga2.nsga2_spec(SCHAFFER, [(-5.0, 5.0)], hv_ref=(4.0, 4.0), seed=1)
    xs = [e["x"][0] for e in r["pareto_front"]]
    assert min(xs) > -0.02 and max(xs) < 2.02  # the whole front lies on the known Pareto set x in [0, 2]
    assert r["hypervolume"] <= HV_EXACT + 1e-9  # a finite set can never exceed the HV of the true front
    assert r["hypervolume"] > 0.98 * HV_EXACT  # 13.159 / 13.333 with 1000 evaluations
    assert r["history"][-1]["hypervolume"] > r["history"][0]["hypervolume"] + 0.5  # the search improved on the random start
    f1 = [e["f"][0] for e in r["pareto_front"]]
    assert f1 == sorted(f1) and r["pareto_size"] == 40
    f2 = [e["f"][1] for e in r["pareto_front"]]
    assert all(b < a for a, b in zip(f2, f2[1:]))  # trade-off: f1 up <=> f2 down


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_two_variable_problem_reaches_99_percent_of_the_analytic_hypervolume(seed):
    r = nsga2.nsga2_spec(QUAD2, [(-2.0, 3.0)] * 2, hv_ref=(3.0, 3.0), seed=seed)
    assert 0.985 * HV_QUAD2 < r["hypervolume"] <= HV_QUAD2 + 1e-9  # HV = r^2 - 2/3 for ref (r, r)
    # objective-space distance to the analytic front f2 = (sqrt 2 - sqrt f1)^2 (f1 <= 2; f2 = 0 beyond the endpoint (2, 0))
    gaps = sorted(e["f"][1] - ((math.sqrt(2.0) - math.sqrt(e["f"][0])) ** 2 if e["f"][0] <= 2.0 else 0.0)
                  for e in r["pareto_front"])
    assert gaps[0] > -1e-9  # nothing is ever better than the true front
    assert gaps[len(gaps) // 2] < 0.02 and gaps[-1] < 0.15  # median gap 2 %, worst 0.1 (0.05-0.1 measured)


def test_three_objectives_run_and_have_no_hypervolume_in_this_module():
    f3 = lambda x: [x[0] ** 2, (x[0] - 2.0) ** 2, (x[0] - 1.0) ** 2]  # noqa: E731
    r = nsga2.nsga2_spec(f3, [(-5.0, 5.0)], hv_ref=(4.0, 4.0), seed=2)
    xs = [e["x"][0] for e in r["pareto_front"]]
    assert min(xs) > -0.05 and max(xs) < 2.05 and r["hypervolume"] is None
    assert len(r["pareto_front"][0]["f"]) == 3


def test_same_seed_is_bitwise_identical_and_other_seeds_differ():
    a = nsga2.nsga2_spec(QUAD2, [(-2.0, 3.0)] * 2, seed=11)
    b = nsga2.nsga2_spec(QUAD2, [(-2.0, 3.0)] * 2, seed=11)
    c = nsga2.nsga2_spec(QUAD2, [(-2.0, 3.0)] * 2, seed=12)
    assert a == b and json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    assert a["pareto_front"] != c["pareto_front"]


def test_initial_population_does_not_depend_on_the_number_of_generations():
    first = {}
    for gens in (1, 3, 9):
        seen = []

        def spy(x, seen=seen):
            seen.append(tuple(x))
            return QUAD2(x)

        nsga2.nsga2_spec(spy, [(-2.0, 3.0)] * 2, pop_size=10, generations=gens, seed=4)
        first[gens] = seen[:10]
    assert first[1] == first[3] == first[9]  # named streams: the budget never shifts the init numbers


def test_all_decision_vectors_respect_the_bounds_and_the_front_is_mutually_non_dominated():
    bounds = [(0.0, 1.0), (-3.0, -1.0), (10.0, 20.0)]
    f = lambda x: [x[0] + x[1] ** 2, (x[0] - 1) ** 2 + x[2]]  # noqa: E731
    r = nsga2.nsga2_spec(f, bounds, pop_size=20, generations=10, seed=0)
    for e in r["population"]:
        assert all(lo <= v <= hi for v, (lo, hi) in zip(e["x"], bounds))
    pts = [e["f"] for e in r["pareto_front"]]
    assert not any(nsga2._dominates(p, q) for p in pts for q in pts if p is not q)


def test_failed_or_inconsistent_evaluations_are_errors_not_defaults():
    with pytest.raises(ValueError, match="non-finite"):
        nsga2.nsga2_spec(lambda x: [float("nan"), 0.0], [(0.0, 1.0)], pop_size=4, generations=2)
    with pytest.raises(ValueError, match="non-finite"):
        nsga2.nsga2_spec(lambda x: [], [(0.0, 1.0)], pop_size=4, generations=2)
    state = {"n": 0}

    def drifting(x):
        state["n"] += 1
        return [x[0], 1.0 - x[0]] if state["n"] < 6 else [x[0]]

    with pytest.raises(ValueError, match="same number of objectives"):
        nsga2.nsga2_spec(drifting, [(0.0, 1.0)], pop_size=4, generations=3)


@pytest.mark.parametrize(
    "kwargs",
    [
        dict(bounds=[]),
        dict(bounds=[(1.0, 1.0)]),
        dict(bounds=[(0.0, 1.0)], pop_size=3),
        dict(bounds=[(0.0, 1.0)], pop_size=5),  # odd: offspring are produced in pairs
        dict(bounds=[(0.0, 1.0)], generations=0),
        dict(bounds=[(0.0, 1.0)], crossover_prob=1.5),
        dict(bounds=[(0.0, 1.0)], hv_ref=(1.0,)),
    ],
)
def test_parameter_validation(kwargs):
    with pytest.raises(ValueError):
        nsga2.nsga2_spec(SCHAFFER, **kwargs)


# --------------------------------------------------------------------------- the legacy optimiser is untouched
def test_legacy_nsga2_output_is_pinned():
    r = nsga2.nsga2(QUAD2, [(0, 3), (0, 3)], pop_size=8, generations=3, seed=3)
    assert hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()[:16] == "23ecc542f0d896a1"
    assert r["pareto_size"] == 8 and "n_evaluations" not in r  # legacy: no budget bookkeeping (8 x (3 + 1) calls)
