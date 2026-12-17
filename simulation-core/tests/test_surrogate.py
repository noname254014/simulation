"""DOC-02 section 14.10: surrogate admission, the four protection layers, POD / DMD / EDMD."""

from __future__ import annotations

import math

import numpy as np
import pytest

import surrogate as su


# --------------------------------------------------------------------------- metrics, held-out scenarios, speed-up
def test_relative_l2_and_validation():
    assert su.relative_l2([1.0, 2.0, 2.0], [1.0, 2.0, 2.0]) == 0.0
    assert su.relative_l2([3.0, 0.0], [0.0, 4.0]) == pytest.approx(5.0 / 4.0)
    for bad in (([1.0], [0.0]), ([1.0, 2.0], [1.0]), ([math.nan], [1.0]), ([], [])):
        with pytest.raises(ValueError):
            su.relative_l2(*bad)


def test_scenario_errors_pooled_vs_worst():
    truth = {"a": [10.0, 0.0], "b": [1.0, 0.0], "c": [10.0, 0.0]}
    pred = {"a": [10.0, 0.0], "b": [1.2, 0.0], "c": [10.0, 0.0]}  # only the small scenario is off by 20 %
    res = su.scenario_errors(pred, truth)
    assert res["per_scenario"] == pytest.approx({"a": 0.0, "b": 0.2, "c": 0.0}) and res["worst"] == "b" and res["max"] == pytest.approx(0.2)
    assert res["pooled"] == pytest.approx(0.2 / math.sqrt(201.0)) and res["pooled"] < 0.05 < res["max"]  # pooled hides the weak scenario
    with pytest.raises(ValueError):
        su.scenario_errors({"a": [1.0]}, {"b": [1.0]})


def test_heldout_split_is_by_scenario_deterministic_and_disjoint():
    ids = [f"S{i:02d}" for i in range(20)]
    s1, s2 = su.heldout_scenario_split(ids, 0.2, seed=7), su.heldout_scenario_split(ids, 0.2, seed=7)
    assert s1 == s2 and len(s1["test"]) == 4 and len(s1["train"]) == 16
    assert not set(s1["test"]) & set(s1["train"]) and sorted(s1["test"] + s1["train"]) == ids
    assert su.heldout_scenario_split(ids, 0.2, seed=8)["test"] != s1["test"]
    assert len(su.heldout_scenario_split(["a", "b"], 0.01)["test"]) == 1 and len(su.heldout_scenario_split(["a", "b"], 0.99)["train"]) == 1
    assert su.heldout_scenario_split(ids + ids[:3], 0.2, seed=7) == s1  # duplicates are ignored
    with pytest.raises(ValueError):
        su.heldout_scenario_split(["only"], 0.2)
    with pytest.raises(ValueError):
        su.heldout_scenario_split(ids, 1.0)


def test_measured_speedup_and_break_even():
    r = su.measured_speedup(120.0, 4.0, t_train_s=3600.0)
    assert r["speedup"] == 30.0 and r["break_even_calls"] == pytest.approx(3600.0 / 116.0)
    assert su.measured_speedup(1.0, 1.0)["break_even_calls"] == math.inf
    with pytest.raises(ValueError):
        su.measured_speedup(0.0, 1.0)


# --------------------------------------------------------------------------- admission (14.10 table)
GOOD = dict(family="mesh_graph_net", l2_errors={"s1": 0.03, "s2": 0.045}, coverage={"c_hat": 0.9, "n": 200, "m": 1000, "alpha": 0.1},
            conservation_r=[0.2, 0.7], field_r=[0.0], t_sim_s=120.0, t_surrogate_s=4.0)


def test_admission_all_checks_pass():
    res = su.admit_surrogate(**GOOD)
    assert res["admitted"] and not res["failed"] and res["program_status"] == "Watch" and res["label"] == "U"
    assert res["replaces_simulator_at_acceptance"] is False
    assert res["checks"]["speedup"]["value"] == 30.0 and res["checks"]["l2"]["value"] == 0.045


@pytest.mark.parametrize("override, failed", [
    ({"l2_errors": {"s1": 0.03, "s2": 0.051}}, ["l2"]),  # one held-out scenario above eps_s = 5 %
    ({"coverage": {"c_hat": 0.8, "n": 200, "m": 1000, "alpha": 0.1}}, ["coverage"]),  # under-coverage beyond the Beta band
    ({"coverage": {"c_hat": 0.9, "n": 5, "m": 1000, "alpha": 0.1}}, ["coverage"]),  # too few calibration points
    ({"conservation_r": [0.2, 1.5]}, ["conservation"]),
    ({"conservation_r": [math.inf]}, ["conservation"]),
    ({"field_r": [3.0]}, ["fields"]),
    ({"t_surrogate_s": 20.0}, ["speedup"]),  # 6x < 10x
])
def test_each_admission_check_blocks_on_its_own(override, failed):
    res = su.admit_surrogate(**{**GOOD, **override})
    assert not res["admitted"] and res["failed"] == failed


def test_missing_evidence_is_never_a_pass():
    for key in ("l2_errors", "coverage", "conservation_r", "field_r", "t_sim_s"):
        args = {k: v for k, v in GOOD.items() if k != key}
        res = su.admit_surrogate(**args)
        assert not res["admitted"] and any(c["status"] == "missing" for c in res["checks"].values())
    assert su.admit_surrogate(**{**GOOD, "conservation_r": []})["checks"]["conservation"]["status"] == "missing"


def test_statistic_and_parameter_validation():
    errs = {"s1": 0.01, "s2": 0.07}
    assert not su.admit_surrogate(**{**GOOD, "l2_errors": errs})["admitted"]  # default statistic = worst scenario
    assert su.admit_surrogate(**{**GOOD, "l2_errors": errs, "statistic": "mean"})["admitted"]  # mean 0.04
    assert su.admit_surrogate(**{**GOOD, "l2_errors": {"pooled": 0.02}})["admitted"]
    with pytest.raises(ValueError):
        su.admit_surrogate(**{**GOOD, "statistic": "median"})
    with pytest.raises(ValueError):
        su.admit_surrogate(**{**GOOD, "family": "oracle"})
    with pytest.raises(ValueError):
        su.admit_surrogate(**{**GOOD, "family": "world_model_jepa"})
    with pytest.raises(ValueError):
        su.admit_surrogate(**{**GOOD, "l2_errors": {"s": -0.1}})
    with pytest.raises(ValueError):
        su.admit_surrogate(**{**GOOD, "eps_s": 0.0})


def test_world_model_is_admitted_only_by_the_ablation_and_is_never_required():
    assert su.world_model_admission({"keep": "A5"}, "A5") == {
        "admitted": True, "variant": "A5", "kept": "A5", "required": False, "program_status": "Watch",
        "reason": "improves decision quality in the pre-registered ablation"}
    res = su.world_model_admission({"keep": "A0"}, "A5")
    assert not res["admitted"] and res["required"] is False and res["reason"] == "not kept by the ablation rule"
    with pytest.raises(ValueError):
        su.world_model_admission({}, "A5")


# --------------------------------------------------------------------------- protection layers
def test_layer1_conformal_bias_halfwidth_and_combination():
    res = su.surrogate_bias_halfwidth([0.1, -0.2, 0.3, -0.4, 0.5, -0.6, 0.7, -0.8, 0.9], alpha=0.1)  # n = 9: k = ceil(10 * 0.9) = 9
    assert res["q_psi"] == pytest.approx(0.9) and not res["infinite"] and res["n"] == 9
    thin = su.surrogate_bias_halfwidth([0.1] * 8, alpha=0.1)
    assert thin["infinite"] and thin["q_psi"] == math.inf  # too few points: the whole line, never a clipped number
    assert su.combine_halfwidths(3.0, 4.0) == 5.0 and su.combine_halfwidths(3.0, 4.0, "sum") == 7.0
    assert su.combine_halfwidths(1.0, thin["q_psi"]) == math.inf
    with pytest.raises(ValueError):
        su.combine_halfwidths(-1.0, 1.0)
    with pytest.raises(ValueError):
        su.combine_halfwidths(1.0, 1.0, "max")


def test_layer2_router_falls_back_to_the_simulator():
    router = su.SurrogateRouter([0.0, 0.0], [[1.0, 0.0], [0.0, 1.0]], cv_max=0.2)
    assert router.threshold == pytest.approx(9.2103, abs=1e-3)  # chi-square(2) 99 % quantile
    inside = router.route([1.0, 1.0], ensemble=[10.0, 10.1, 9.9, 10.05, 9.95])
    assert inside["use"] == "surrogate" and inside["reason"] == "in_domain" and inside["d2"] == pytest.approx(2.0)
    assert router.route([4.0, 0.0])["reason"] == "ood" and router.route([4.0, 0.0])["use"] == "simulator"
    assert router.route([0.0, 0.0], ensemble=[1.0, 2.0, 3.0, 4.0, 5.0])["reason"] == "high_ensemble_cv"
    short = router.route([0.0, 0.0], ensemble=[1.0, 5.0, 9.0])  # < 5 members: the CV component is absent, not an error
    assert short["cv"] is None and short["reason"] == "in_domain"
    acc = router.route([0.0, 0.0], acceptance_step=True)  # the surrogate never replaces the simulator at acceptance
    assert acc["use"] == "simulator" and acc["reason"] == "acceptance_step"
    assert su.SurrogateRouter([0.0], [[1.0]], admitted=False).route([0.0])["reason"] == "not_admitted"
    with pytest.raises(ValueError):
        router.route([1.0, 2.0, 3.0])


def test_layer3_flux_form_conserves_exactly_whatever_the_surrogate_predicts():
    rng = np.random.default_rng(3)
    u = rng.uniform(0.0, 2.0, 50)
    flux = rng.normal(size=51)  # arbitrary (wrong) interior fluxes
    res = su.conservative_flux_update(u, flux, dt=0.1, dx=0.5)
    assert abs(res["conservation_residual"]) <= 1e-13 * u.sum() * 0.5
    assert (res["u"].sum() - u.sum()) * 0.5 == pytest.approx(res["boundary_exchange"], abs=1e-12)
    closed = flux.copy()
    closed[0] = closed[-1] = 0.0  # closed domain: total mass is constant to round-off
    assert su.conservative_flux_update(u, closed, 0.1, 0.5)["u"].sum() == pytest.approx(u.sum(), rel=1e-13)
    leak = (u + 0.05 * rng.normal(size=50)).sum() - u.sum()  # a surrogate predicting increments directly leaks mass
    assert abs(leak) > 1e-3
    with pytest.raises(ValueError):
        su.conservative_flux_update(u, flux[:-1], 0.1, 0.5)


def test_layer3_projection_restores_the_constraint_and_reports_instead_of_clipping():
    x = np.array([3.0, 2.0, 4.0])
    res = su.project_onto_constraints(x, [[1.0, 1.0, 1.0]], [6.0])  # volume budget: sum x = 6
    assert res["residual_before"] == pytest.approx(3.0) and res["residual_after"] <= 1e-14
    assert res["x"] == pytest.approx([2.0, 1.0, 3.0])  # least-norm correction: subtract the mean excess
    w = su.project_onto_constraints(x, [[1.0, 1.0, 1.0]], [6.0], weights=[1.0, 1.0, 100.0])  # stiff third component barely moves
    assert abs(w["x"][2] - 4.0) < 0.05 and w["residual_after"] <= 1e-13
    neg = su.project_onto_constraints([0.1, 5.0], [[1.0, 1.0]], [2.0], bounds=(0.0, np.inf))
    assert neg["x"][0] < 0.0 and neg["out_of_bounds"] == [0]  # reported, never clipped
    two = su.project_onto_constraints([1.0, 1.0, 1.0], [[1.0, 1.0, 0.0], [0.0, 1.0, 1.0]], [3.0, 5.0])
    assert two["residual_after"] <= 1e-13
    with pytest.raises(ValueError):
        su.project_onto_constraints([1.0, 2.0], [[1.0, 1.0, 1.0]], [1.0])
    with pytest.raises(ValueError):
        su.project_onto_constraints([1.0, 2.0], [[1.0, 1.0]], [1.0], weights=[1.0, 0.0])


def test_dry_run_verification_makes_the_simulator_authoritative():
    assert su.verify_with_dry_run([1.0, 2.0], None) == {"verdict": "unverified", "authoritative": None, "surrogate": [1.0, 2.0]}
    ok = su.verify_with_dry_run([1.0, 2.0], lambda: [1.01, 2.02])
    assert ok["verdict"] == "confirmed" and ok["authoritative"] == [1.01, 2.02] and ok["rel_l2"] < 0.05
    bad = su.verify_with_dry_run([1.0, 2.0], lambda: [2.0, 2.0])
    assert bad["verdict"] == "surrogate_disagrees" and bad["authoritative"] == [2.0, 2.0]


# --------------------------------------------------------------------------- POD
def _low_rank(n=40, m=25, r=3, seed=0, noise=0.0):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, r)) @ np.diag([10.0, 4.0, 1.0][:r]) @ rng.normal(size=(r, m))
    return x + noise * rng.normal(size=(n, m))


def test_pod_detects_the_exact_rank_and_reconstructs():
    x = _low_rank()
    pod = su.PODModel(x, energy=0.999999999)
    assert pod.rank == 3 and pod.snapshot_error() < 1e-9
    a = pod.project(x[:, 4])
    assert pod.reconstruct(a) == pytest.approx(x[:, 4], abs=1e-9)
    assert pod.basis.T @ pod.basis == pytest.approx(np.eye(3), abs=1e-12)  # orthonormal modes


def test_pod_eckart_young_identity_and_energy_rule():
    x = _low_rank(noise=0.2, seed=2)
    for r in (1, 2, 3, 5):
        pod = su.PODModel(x, rank=r)
        xc = x - pod.mean[:, None]
        err = np.linalg.norm(xc - pod.basis @ (pod.basis.T @ xc))
        assert err == pytest.approx(pod.snapshot_error(), rel=1e-10)  # = sqrt(sum_{i>r} sigma_i^2)
    p90, p99 = su.PODModel(x, energy=0.9), su.PODModel(x, energy=0.99)
    assert p90.rank <= p99.rank and p90.energy_curve[p90.rank - 1] >= 0.9 - 1e-12
    assert su.PODModel(x, center=False, rank=2).mean.tolist() == [0.0] * 40
    for bad in (dict(rank=0), dict(rank=99), dict(energy=0.0)):
        with pytest.raises(ValueError):
            su.PODModel(x, **bad)
    with pytest.raises(ValueError):
        su.PODModel([1.0, 2.0])


# --------------------------------------------------------------------------- DMD / EDMD
def test_dmd_recovers_the_spectrum_and_predicts_a_linear_system():
    p = np.array([[1.0, 1.0], [0.0, 1.0]])
    a = p @ np.diag([0.9, 0.5]) @ np.linalg.inv(p)  # non-normal, eigenvalues 0.9 and 0.5
    traj = [np.array([1.0, 0.3])]
    for _ in range(25):
        traj.append(a @ traj[-1])
    x = np.array(traj).T
    model = su.dmd(x)
    assert model["rank"] == 2 and sorted(model["eigenvalues"].real) == pytest.approx([0.5, 0.9], abs=1e-10)
    assert su.dmd_predict(model, x[:, 0], 25) == pytest.approx(x, abs=1e-9)
    assert su.dmd_predict(model, x[:, 0], 40)[:, -1] == pytest.approx(np.linalg.matrix_power(a, 40) @ x[:, 0], abs=1e-9)
    degenerate = su.dmd(np.array([np.linalg.matrix_power(a, k) @ [1.0, 1.0] for k in range(10)]).T)  # starts on one eigenvector
    assert degenerate["rank"] == 1 and degenerate["eigenvalues"][0].real == pytest.approx(0.5)


def test_dmd_oscillation_stability_and_hidden_low_rank_dynamics():
    th, rho, dt = 0.3, 0.95, 0.1
    rot = rho * np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    z = [np.array([1.0, 0.0])]
    for _ in range(40):
        z.append(rot @ z[-1])
    q, _ = np.linalg.qr(np.random.default_rng(1).normal(size=(12, 2)))
    x = q @ np.array(z).T  # 12-D snapshots of 2-D dynamics
    model = su.dmd(x, dt=dt)
    assert model["rank"] == 2 and model["spectral_radius"] == pytest.approx(rho, abs=1e-9)
    assert sorted(abs(np.angle(model["eigenvalues"]))) == pytest.approx([th, th], abs=1e-9)
    assert model["continuous_eigenvalues"].real == pytest.approx([math.log(rho) / dt] * 2, abs=1e-9)
    assert su.dmd_predict(model, x[:, 0], 40) == pytest.approx(x, abs=1e-8)
    with pytest.raises(ValueError):
        su.dmd(x[:, :1])
    with pytest.raises(ValueError):
        su.dmd(x, dt=0.0)
    with pytest.raises(ValueError):
        su.dmd(x, rank=99)


def _nonlinear_trajectory(a=0.9, b=0.7, c=0.5, n=30):
    s = np.array([1.0, 0.8])
    out = [s.copy()]
    for _ in range(n - 1):
        s = np.array([a * s[0], b * s[1] + c * s[0] ** 2])
        out.append(s.copy())
    return np.array(out).T


def test_edmd_finds_koopman_eigenvalues_when_the_dictionary_is_invariant():
    x = _nonlinear_trajectory()
    model = su.edmd(x, lambda s: np.vstack([s, s[0] ** 2]))  # (x, y, x^2) closes the dynamics
    assert model["fit_residual"] < 1e-12
    assert sorted(model["eigenvalues"].real) == pytest.approx([0.7, 0.81, 0.9], abs=1e-9)  # b, a^2, a
    assert su.edmd_predict(model, x[:, 0], 29) == pytest.approx(x, abs=1e-10)
    # a polynomial dictionary that is NOT invariant is flagged by the fit residual
    bad = su.edmd(x, su.poly_dictionary(2))
    assert bad["fit_residual"] > 1e-4


def test_edmd_scalar_linear_map_and_dictionary_shape():
    x = np.array([[1.0 * 0.8**k for k in range(12)]])
    model = su.edmd(x, su.poly_dictionary(2))
    assert sorted(model["eigenvalues"].real) == pytest.approx([0.64, 0.8], abs=1e-9)
    psi = su.poly_dictionary(2)(np.array([[1.0, 2.0], [3.0, 4.0]]))  # d = 2: 2 linear + 3 quadratic features
    assert psi.shape == (5, 2) and psi[:2].tolist() == [[1.0, 2.0], [3.0, 4.0]]
    with pytest.raises(ValueError):
        su.poly_dictionary(0)
    with pytest.raises(ValueError):
        su.edmd(x[:, :1], su.poly_dictionary(2))
