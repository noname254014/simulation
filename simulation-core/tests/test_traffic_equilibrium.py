"""DOC-02 §4.3-§4.4 static equilibrium: UE/SO, Frank-Wolfe/MSA, relative gap, PoA, Pigou tolls, Braess."""

from __future__ import annotations

import math

import pytest

import assignment
import games
import traffic_equilibrium as te


# --------------------------------------------------------------------------- latency functions
def test_bpr_matches_assignment_module():
    link = {"from": "a", "to": "b", "free_flow_s": 12.0, "capacity_vph": 1800.0, "alpha": 0.15, "beta": 4.0}
    for x in (0.0, 300.0, 1800.0, 2500.0):
        assert te.link_time(link, x) == pytest.approx(assignment.bpr_time(12.0, 1800.0, x), rel=1e-12)


def test_marginal_bpr_closed_form():
    # t0 [1 + alpha (beta + 1) (x/c)^beta]  (§4.4)
    link = {"from": "a", "to": "b", "free_flow_s": 10.0, "capacity_vph": 2000.0, "alpha": 0.15, "beta": 4.0}
    x = 1700.0
    assert te.link_marginal_time(link, x) == pytest.approx(10.0 * (1.0 + 0.15 * 5.0 * (x / 2000.0) ** 4), rel=1e-12)


@pytest.mark.parametrize("beta", [1.0, 2.0, 4.0])
def test_derivative_and_integral_are_consistent(beta):
    link = {"from": "a", "to": "b", "free_flow_s": 8.0, "capacity_vph": 900.0, "alpha": 0.5, "beta": beta}
    x, h = 640.0, 1e-4
    fd = (te.link_time(link, x + h) - te.link_time(link, x - h)) / (2 * h)
    assert te.link_time_derivative(link, x) == pytest.approx(fd, rel=1e-6)
    # Beckmann integral derivative = t(x)
    d_int = (te.link_beckmann_integral(link, x + h) - te.link_beckmann_integral(link, x - h)) / (2 * h)
    assert d_int == pytest.approx(te.link_time(link, x), rel=1e-6)
    assert te.link_beckmann_integral(link, 0.0) == 0.0


def test_beta_one_derivative_is_not_dropped():
    # the older assignment helper returns d t/dx = 0 for beta == 1; the equilibrium module must not
    link = {"from": "a", "to": "b", "free_flow_s": 10.0, "capacity_vph": 1000.0, "alpha": 0.2, "beta": 1.0}
    assert te.link_time_derivative(link, 500.0) == pytest.approx(10.0 * 0.2 / 1000.0, rel=1e-12)


def test_polynomial_latency_and_validation():
    link = {"from": "a", "to": "b", "coeffs": [1.0, 2.0, 3.0]}
    assert te.link_time(link, 2.0) == pytest.approx(1 + 4 + 12)
    assert te.link_time_derivative(link, 2.0) == pytest.approx(2 + 12)
    assert te.link_beckmann_integral(link, 2.0) == pytest.approx(2 + 4 + 8)
    with pytest.raises(ValueError):
        te.validate_link({"from": "a", "to": "b", "coeffs": [1.0, -0.1]})
    with pytest.raises(ValueError):
        te.validate_link({"from": "a", "to": "b", "free_flow_s": 0.0, "capacity_vph": 10.0})
    with pytest.raises(ValueError):
        te.validate_link({"from": "a", "to": "b", "free_flow_s": 1.0, "capacity_vph": 10.0, "beta": 0.5})
    with pytest.raises(ValueError):
        te.link_time(link, -1.0)
    with pytest.raises(ValueError):
        te.validate_link({"from": "a", "to": "b"})


# --------------------------------------------------------------------------- paths
def test_enumerate_paths_braess_and_determinism():
    links, _ = te.braess_network()
    paths = te.enumerate_simple_paths(links, "s", "t")
    assert sorted(map(tuple, paths)) == sorted([("sA", "At"), ("sB", "Bt"), ("sA", "AB", "Bt")])
    assert paths == te.enumerate_simple_paths(links, "s", "t")  # deterministic order
    assert len(te.enumerate_simple_paths(links, "s", "t", max_paths=2)) == 2
    assert te.enumerate_simple_paths(links, "t", "s") == []  # one-way graph
    with pytest.raises(ValueError):
        te.enumerate_simple_paths(links, "s", "s")


def test_enumerate_paths_never_revisits_nodes():
    links = {
        "ab": {"from": "a", "to": "b", "coeffs": [1.0]},
        "ba": {"from": "b", "to": "a", "coeffs": [1.0]},
        "bc": {"from": "b", "to": "c", "coeffs": [1.0]},
    }
    assert te.enumerate_simple_paths(links, "a", "c") == [["ab", "bc"]]


# --------------------------------------------------------------------------- §4.3 two-route BPR example
def test_two_route_ue_frank_wolfe_matches_spec():
    links, demands = te.two_route_bpr_network()
    r = te.solve_equilibrium(links, demands, objective="ue", algorithm="frank_wolfe", rg_tol=1e-10)
    assert r["converged"]
    assert r["link_flows"]["r1"] == pytest.approx(2712.651, abs=5e-4)
    assert r["link_flows"]["r2"] == pytest.approx(1287.349, abs=5e-4)
    # "Frank-Wolfe with exact line search reaches the solution in round 1" (degenerate, two paths)
    assert r["iterations"] <= 2
    times = [row["travel_time"] for row in r["path_flows"]["w"]]
    assert times[0] == pytest.approx(times[1], rel=1e-9)
    assert times[0] == pytest.approx(15.076, abs=5e-4)
    assert r["total_cost"] == pytest.approx(60305.2, abs=0.05)
    assert r["link_flows"]["r1"] + r["link_flows"]["r2"] == pytest.approx(4000.0, rel=1e-12)


def test_two_route_msa_2000_rounds_matches_spec():
    links, demands = te.two_route_bpr_network()
    r = te.solve_equilibrium(links, demands, objective="ue", algorithm="msa", rg_tol=0.0, max_iterations=2000)
    assert r["link_flows"]["r1"] == pytest.approx(2712.000, abs=1e-6)
    assert r["relative_gap"] == pytest.approx(1.07e-4, rel=0.01)
    assert not r["converged"] and r["status"].startswith("E-SIM-005")


def test_two_route_system_optimum_and_poa():
    links, demands = te.two_route_bpr_network()
    both = te.price_of_anarchy(links, demands)
    assert both["ue"]["converged"] and both["so"]["converged"]
    assert both["so"]["link_flows"]["r1"] == pytest.approx(1985.631, abs=5e-4)
    assert both["ue"]["total_cost"] == pytest.approx(60305.2, abs=0.05)
    assert both["so"]["total_cost"] == pytest.approx(53886.9, abs=0.05)
    assert both["poa"] == pytest.approx(1.1191, abs=5e-5)
    assert both["so"]["total_cost"] <= both["ue"]["total_cost"]
    # SO equalises *marginal* costs on used paths
    x = both["so"]["link_flows"]
    m = [te.link_marginal_time(links[a], x[a]) for a in ("r1", "r2")]
    assert m[0] == pytest.approx(m[1], rel=1e-8)


@pytest.mark.parametrize("algorithm", ["frank_wolfe", "msa", "path_equilibration"])
def test_algorithms_agree_and_gap_is_nonnegative(algorithm):
    links, demands = te.two_route_bpr_network()
    # MSA (lambda_k = 1/k) is slow and oscillates: spec goal RG <= 1e-4 (calibration); the others reach 1e-6
    tol = 1e-4 if algorithm == "msa" else 1e-6
    r = te.solve_equilibrium(links, demands, objective="ue", algorithm=algorithm, rg_tol=tol, max_iterations=3000)
    assert r["converged"]
    assert 0.0 <= r["relative_gap"] <= tol
    assert r["link_flows"]["r1"] == pytest.approx(2712.651, abs=3.0 if algorithm == "msa" else 0.1)


def test_beckmann_is_minimal_at_ue():
    links, demands = te.two_route_bpr_network()
    r = te.solve_equilibrium(links, demands, rg_tol=1e-12)
    z0 = r["beckmann"]
    for dx in (-50.0, -1.0, 1.0, 50.0):
        pert = {"r1": r["link_flows"]["r1"] + dx, "r2": r["link_flows"]["r2"] - dx}
        assert te.beckmann_objective(links, pert) >= z0 - 1e-9


def test_total_cost_is_minimal_at_so():
    links, demands = te.two_route_bpr_network()
    r = te.solve_equilibrium(links, demands, objective="so", rg_tol=1e-12)
    c0 = r["total_cost"]
    for dx in (-50.0, -1.0, 1.0, 50.0):
        pert = {"r1": r["link_flows"]["r1"] + dx, "r2": r["link_flows"]["r2"] - dx}
        assert te.total_system_cost(links, pert) >= c0 - 1e-6


def test_assignment_module_still_agrees_with_exact_solver():
    # the legacy MSA module feeding analysis.py is untouched; its answer must be close to the exact UE
    links, demands = te.two_route_bpr_network()
    old = assignment.assign_static(
        [{"id": "w", "demand_vph": 4000.0}],
        [{"od": "w", "path_index": 0, "links": ["r1"]}, {"od": "w", "path_index": 1, "links": ["r2"]}],
        {k: {kk: vv for kk, vv in v.items() if kk not in ("from", "to")} for k, v in links.items()},
        method="ue", iterations=2000, tolerance=1e-9,
    )
    assert old["link_flows_vph"]["r1"] == pytest.approx(2712.651, abs=2.0)


# --------------------------------------------------------------------------- §4.4 classic cases
def test_pigou_ue_so_poa_and_toll():
    links, demands = te.pigou_network()
    both = te.price_of_anarchy(links, demands)
    assert both["ue"]["link_flows"]["var"] == pytest.approx(1.0, rel=1e-9)
    assert both["ue"]["total_cost"] == pytest.approx(1.0, rel=1e-9)
    assert both["so"]["link_flows"]["var"] == pytest.approx(0.5, rel=1e-6)
    assert both["so"]["total_cost"] == pytest.approx(0.75, rel=1e-9)
    assert both["poa"] == pytest.approx(4.0 / 3.0, rel=1e-8)
    assert both["poa"] <= te.poa_upper_bound(1) + 1e-12  # reaches the p = 1 bound
    tolls = te.pigou_tolls(links, both["so"]["link_flows"])
    assert tolls["var"] == pytest.approx(0.5, rel=1e-6)
    assert tolls["const"] == 0.0
    tolled = te.solve_equilibrium(links, demands, objective="ue", tolls=tolls, rg_tol=1e-10, max_iterations=2000,
                                  algorithm="path_equilibration")
    assert tolled["converged"]
    assert tolled["link_flows"]["var"] == pytest.approx(0.5, rel=1e-5)
    assert tolled["total_cost"] == pytest.approx(0.75, rel=1e-8)  # system cost excludes the toll: UE = SO


def test_braess_without_and_with_shortcut():
    links0, demands = te.braess_network(4000.0, with_shortcut=False)
    pre = te.solve_equilibrium(links0, demands, rg_tol=1e-12, max_iterations=500)
    assert pre["mean_travel_time"] == pytest.approx(65.0, rel=1e-9)
    assert pre["link_flows"]["sA"] == pytest.approx(2000.0, rel=1e-9)
    links1, _ = te.braess_network(4000.0)
    post = te.solve_equilibrium(links1, demands, rg_tol=1e-12, max_iterations=500)
    assert post["mean_travel_time"] == pytest.approx(80.0, rel=1e-9)
    shortcut_path = [p for p in post["path_flows"]["w"] if p["links"] == ["sA", "AB", "Bt"]][0]
    assert shortcut_path["flow"] == pytest.approx(4000.0, rel=1e-9)
    assert post["mean_travel_time"] > pre["mean_travel_time"]  # the paradox: more road, worse equilibrium
    so = te.solve_equilibrium(links1, demands, objective="so", algorithm="path_equilibration", rg_tol=1e-12,
                              max_iterations=500)
    assert so["converged"]
    assert so["mean_travel_time"] == pytest.approx(64.6875, rel=1e-9)
    assert so["total_cost"] == pytest.approx(258750.0, rel=1e-9)
    flows = {tuple(p["links"]): p["flow"] for p in so["path_flows"]["w"]}
    assert flows[("sA", "At")] == pytest.approx(1750.0, rel=1e-8)
    assert flows[("sB", "Bt")] == pytest.approx(1750.0, rel=1e-8)
    assert flows[("sA", "AB", "Bt")] == pytest.approx(500.0, rel=1e-7)
    assert post["total_cost"] / so["total_cost"] == pytest.approx(1.2367, abs=5e-5)  # PoA after
    assert 80.0 / 65.0 == pytest.approx(1.2308, abs=5e-5)  # "paradox ratio" of the spec table


def test_65_is_not_the_so_of_the_network_with_shortcut():
    # marginal cost of s-A-B-t at the 2000/2000 split is 80 < 85 => SO shifts flow onto the shortcut (§4.4 note)
    links, _ = te.braess_network(4000.0)
    x = {"sA": 2000.0, "At": 2000.0, "sB": 2000.0, "Bt": 2000.0, "AB": 0.0}
    m = {a: te.link_marginal_time(links[a], x[a]) for a in links}
    assert m["sA"] + m["AB"] + m["Bt"] == pytest.approx(80.0)
    assert m["sA"] + m["At"] == pytest.approx(85.0)


@pytest.mark.parametrize("n", [2250.0, 2600.0, 3000.0, 3500.0, 4000.0, 4400.0])
def test_braess_so_matches_closed_form_for_general_n(n):
    # SO: f3 = 4500 - N for 2250 <= N <= 4500 ; total cost T = N^2/200 + 45 N - 45 b + b N/100 + b^2/200
    b = 4500.0 - n
    t_exact = n * n / 200 + 45 * n - 45 * b + b * n / 100 + b * b / 200
    links, demands = te.braess_network(n)
    so = te.solve_equilibrium(links, demands, objective="so", algorithm="path_equilibration", rg_tol=1e-12,
                              max_iterations=2000)
    assert so["converged"]
    assert so["total_cost"] == pytest.approx(t_exact, rel=1e-8)
    f3 = [p["flow"] for p in so["path_flows"]["w"] if p["links"] == ["sA", "AB", "Bt"]][0]
    assert f3 == pytest.approx(b, rel=1e-6)


def test_games_wrappers_are_computed_and_consistent():
    pig = games.pigou_example()
    assert pig["cost_ue"] == pytest.approx(1.0, rel=1e-9)
    assert pig["cost_so"] == pytest.approx(0.75, rel=1e-9)
    assert pig["poa"] == pytest.approx(pig["expected_poa"], rel=1e-8)
    br = games.braess_example(4000.0)
    assert br["pre_shortcut_ue_minutes"] == pytest.approx(65.0, rel=1e-9)
    assert br["post_shortcut_ue_minutes"] == pytest.approx(80.0, rel=1e-9)
    assert br["so_minutes_per_vehicle"] == pytest.approx(64.6875, rel=1e-9)
    assert br["spec_total_cost_so"] == pytest.approx(258750.0, rel=1e-9)
    assert br["poa_after"] == pytest.approx(80.0 / 64.6875, rel=1e-9)
    assert br["braess_ratio"] == pytest.approx(80.0 / 65.0, rel=1e-9)
    assert br["converged"]
    # general N is now computed too (it used to return None / approximations)
    br3 = games.braess_example(3000.0)
    assert br3["so_minutes_per_vehicle"] == pytest.approx(56.25, rel=1e-8)
    assert br3["post_shortcut_ue_minutes"] == pytest.approx(60.0, rel=1e-8)
    with pytest.raises(ValueError):
        games.braess_example(0.0)


# --------------------------------------------------------------------------- PoA bound
@pytest.mark.parametrize("p, expected", [(1, 1.3333), (2, 1.6258), (3, 1.8956), (4, 2.1505)])
def test_poa_bound_table(p, expected):
    assert te.poa_upper_bound(p) == pytest.approx(expected, abs=5e-5)
    assert games.poa_bound(p) == pytest.approx(te.poa_upper_bound(p), rel=1e-12)


@pytest.mark.parametrize("p", [1, 2, 3, 4])
def test_pigou_family_attains_the_bound(p):
    # latency x^p vs constant 1: PoA -> bound as the SO share is tuned; the exact value is 1/(1 - p/(p+1)^((p+1)/p))
    links = {"var": {"from": "s", "to": "t", "coeffs": [0.0] * p + [1.0]},
             "const": {"from": "s", "to": "t", "coeffs": [1.0]}}
    demands = [{"id": "w", "origin": "s", "destination": "t", "demand": 1.0}]
    both = te.price_of_anarchy(links, demands)
    assert both["ue"]["converged"] and both["so"]["converged"]
    assert both["poa"] == pytest.approx(te.poa_upper_bound(p), rel=1e-6)


def test_bpr_poa_below_bound():
    links, demands = te.two_route_bpr_network()
    assert te.price_of_anarchy(links, demands)["poa"] < te.poa_upper_bound(4)


def test_poa_bound_rejects_bad_degree():
    with pytest.raises(ValueError):
        te.poa_upper_bound(0)


# --------------------------------------------------------------------------- general behaviour
def test_two_origin_destination_pairs_conserve_demand_and_share_a_link():
    links = {
        "a": {"from": "o1", "to": "m", "coeffs": [1.0, 0.002]},
        "b": {"from": "o2", "to": "m", "coeffs": [2.0, 0.001]},
        "c": {"from": "m", "to": "d", "coeffs": [0.0, 0.004]},
        "d": {"from": "o1", "to": "d", "coeffs": [30.0]},
        "e": {"from": "o2", "to": "d", "coeffs": [25.0]},
    }
    demands = [{"id": "w1", "origin": "o1", "destination": "d", "demand": 1500.0},
               {"id": "w2", "origin": "o2", "destination": "d", "demand": 900.0}]
    r = te.solve_equilibrium(links, demands, rg_tol=1e-9, max_iterations=2000, algorithm="path_equilibration")
    assert r["converged"]
    for od in demands:
        assert math.fsum(p["flow"] for p in r["path_flows"][od["id"]]) == pytest.approx(od["demand"], rel=1e-10)
        used = [p["user_cost"] for p in r["path_flows"][od["id"]] if p["flow"] > 1e-6]
        unused = [p["user_cost"] for p in r["path_flows"][od["id"]] if p["flow"] <= 1e-6]
        assert max(used) - min(used) < 1e-5 * max(used)  # Wardrop: used paths have equal cost
        assert all(u >= min(used) - 1e-6 for u in unused)  # unused paths are no cheaper


def test_beckmann_minimum_agrees_with_scipy():
    from scipy.optimize import minimize

    links, demands = te.braess_network(3000.0)
    ue = te.solve_equilibrium(links, demands, rg_tol=1e-12, algorithm="path_equilibration", max_iterations=2000)
    paths = te.enumerate_simple_paths(links, "s", "t")

    def z(f):
        flows = {a: 0.0 for a in links}
        for fp, p in zip(f, paths):
            for a in p:
                flows[a] += fp
        return te.beckmann_objective(links, flows)

    res = minimize(z, [1000.0, 1000.0, 1000.0], method="SLSQP", bounds=[(0, 3000)] * 3,
                   constraints=[{"type": "eq", "fun": lambda f: sum(f) - 3000.0}], options={"ftol": 1e-14, "maxiter": 500})
    assert ue["beckmann"] == pytest.approx(res.fun, rel=1e-8)


def test_determinism_and_iteration_limit_is_reported_not_hidden():
    links, demands = te.two_route_bpr_network()
    a = te.solve_equilibrium(links, demands, algorithm="msa", max_iterations=7, rg_tol=1e-12)
    b = te.solve_equilibrium(links, demands, algorithm="msa", max_iterations=7, rg_tol=1e-12)
    assert a == b
    assert a["converged"] is False and "E-SIM-005" in a["status"]
    assert a["iterations"] == 7


def test_zero_demand_is_a_valid_empty_assignment():
    links, _ = te.two_route_bpr_network()
    r = te.solve_equilibrium(links, [{"id": "w", "origin": "s", "destination": "t", "demand": 0.0}])
    assert r["converged"] and r["total_cost"] == 0.0 and all(v == 0.0 for v in r["link_flows"].values())


def test_input_validation():
    links, demands = te.two_route_bpr_network()
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, demands, objective="x")
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, demands, algorithm="newton")
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, demands, max_iterations=0)
    with pytest.raises(ValueError):
        te.solve_equilibrium({}, demands)
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, [])
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, [{"id": "w", "origin": "s", "destination": "t", "demand": -1.0}])
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, [{"id": "w", "origin": "t", "destination": "s", "demand": 5.0}])  # no path
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, demands, tolls={"nope": 1.0})
    with pytest.raises(ValueError):
        te.solve_equilibrium(links, [demands[0], demands[0]])
