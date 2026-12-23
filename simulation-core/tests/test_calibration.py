"""DOC-02 12.6: CALIBRATE with a protected hold-out, profile identifiability, posterior-predictive check."""

from __future__ import annotations


import numpy as np
import pytest

import calibration as cal


# --------------------------------------------------------------------------- toy model: 2 informative parameters and 1 inert one
def _loss(theta, ss):
    noise = 0.01 * np.random.default_rng(ss).normal()
    return float((theta[0] - 2.0) ** 2 + 0.5 * (theta[1] - 1.0) ** 2 + 0.0 * theta[2] + noise)


def _hold(th):
    return {"passed": bool(abs(th[0] - 2.0) < 0.1 and abs(th[1] - 1.0) < 0.1), "err": [float(th[0] - 2.0), float(th[1] - 1.0)]}


KW = dict(names=["a", "b", "c"], bounds=[(0.0, 4.0), (0.0, 2.0), (0.0, 1.0)], theta0=[0.5, 0.2, 0.5])


def _run(**over):
    args = dict(KW, holdout_criteria=_hold, ledger=cal.HoldoutLedger(), lineage="L1", holdout_id="H1", calibration_id="A1", verification_passed=True, master_seed=3)
    args.update(over)
    th0, bounds, names = args.pop("theta0"), args.pop("bounds"), args.pop("names")
    return cal.calibrate(_loss, th0, bounds, names, **args)


# --------------------------------------------------------------------------- hold-out ledger
def test_holdout_is_burned_by_the_second_use():
    led = cal.HoldoutLedger()
    assert led.uses("L1", "H1") == 0
    assert led.consume("L1", "H1") == 1 and led.uses("L1", "H1") == 1
    with pytest.raises(cal.HoldoutBurnedError):
        led.consume("L1", "H1")
    assert led.is_burned("L1", "H1")
    with pytest.raises(cal.HoldoutBurnedError):
        led.consume("L1", "H1")  # once burned, always burned
    assert led.consume("L1", "H2") == 1  # a new hold-out is fine
    assert led.consume("L2", "H1") == 1 and not led.is_burned("L2", "H1")  # the budget is per parameter lineage


def test_splits_are_disjoint_deterministic_and_large_enough():
    ids = [f"link{i}" for i in range(100)]
    s = cal.spatial_holdout_split(ids, 0.20, seed=3)
    assert len(s["holdout"]) == 20 and len(s["calibration"]) == 80 and not set(s["holdout"]) & set(s["calibration"])
    assert sorted(s["holdout"] + s["calibration"]) == sorted(ids) and s == cal.spatial_holdout_split(ids, 0.20, seed=3)
    assert s["holdout"] != cal.spatial_holdout_split(ids, 0.20, seed=4)["holdout"]
    assert len(cal.spatial_holdout_split(ids[:7], 0.20, seed=0)["holdout"]) == 2  # ceil(0.2 * 7)
    for bad in (lambda: cal.spatial_holdout_split(ids, 0.10), lambda: cal.spatial_holdout_split(ids, 1.0), lambda: cal.spatial_holdout_split(["a", "a", "b"], 0.2), lambda: cal.spatial_holdout_split(["a"], 0.2)):
        with pytest.raises(ValueError):
            bad()
    t = cal.temporal_holdout_split(list(range(10)), [8, 9])
    assert t == {"calibration": list(range(8)), "holdout": [8, 9]}
    for bad in (lambda: cal.temporal_holdout_split([1, 2], [3]), lambda: cal.temporal_holdout_split([1, 2], []), lambda: cal.temporal_holdout_split([1, 2], [1, 2])):
        with pytest.raises(ValueError):
            bad()


# --------------------------------------------------------------------------- identifiability
def test_profile_identifiability_compares_the_change_of_the_loss_with_two_standard_errors():
    f = lambda th: (float(10.0 * th[0] ** 2 + 0.01 * th[1]), 0.5)  # noqa: E731  strong in theta0, almost flat in theta1
    strong = cal.profile_identifiability(f, [1.0, 1.0], 0, 0.5)
    assert strong["identifiable"] and strong["change"] == pytest.approx(max(abs(10 * 2.25 - 10), abs(10 * 0.25 - 10)))
    flat = cal.profile_identifiability(f, [1.0, 1.0], 1, 0.5)
    assert not flat["identifiable"] and flat["change"] == pytest.approx(0.005) and flat["se"] == 0.5
    edge = cal.profile_identifiability(lambda th: (float(th[0]), 1.0), [0.0], 0, 2.0)  # change = 2 = 2 SE: identifiable (>=)
    assert edge["identifiable"] and not cal.profile_identifiability(lambda th: (float(th[0]), 1.0), [0.0], 0, 1.99)["identifiable"]
    assert not cal.profile_identifiability(lambda th: (1.0, 0.0), [0.0], 0, 1.0)["identifiable"]  # no change at all is never "identifiable"
    for bad in ((5, 1.0), (0, 0.0), (0, float("inf"))):
        with pytest.raises(ValueError):
            cal.profile_identifiability(f, [1.0, 1.0], *bad)


# --------------------------------------------------------------------------- CALIBRATE
def test_calibrate_screens_identifies_fits_and_validates_once():
    ledger = cal.HoldoutLedger()
    r = _run(ledger=ledger)
    assert r["status"] == "frozen" and r["passed"] and r["retune_allowed"] is False
    assert r["theta"] == pytest.approx([2.0, 1.0, 0.5], abs=1e-3)  # inert parameter c stays at theta0
    assert r["free"] == ["a", "b"] and r["frozen"] == {"c": 0.5}
    assert r["screen"]["mu_star"][2] == pytest.approx(0.0, abs=1e-9) and r["screen"]["kept_after_screen"] == ["a", "b"] and r["screen"]["runs"] == 20 * 4
    assert all(p["identifiable"] for p in r["profiles"]) and ledger.uses("L1", "H1") == 1  # the hold-out was consumed exactly once
    assert r["evaluations"] > 100 and r["loss"] < 0.05


def test_manifest_hash_is_deterministic_and_content_addressed():
    a, b = _run(), _run()
    assert a["manifest"] == b["manifest"] and len(a["manifest"]["hash"]) == 64
    assert {"theta", "frozen", "A", "A_holdout", "lineage", "master_seed", "hash"} <= set(a["manifest"])
    assert a["manifest"]["A"] == "A1" and a["manifest"]["A_holdout"] == "H1"
    other = _run(master_seed=4)
    assert other["manifest"]["hash"] != a["manifest"]["hash"]  # seeds are part of the manifest
    assert _run(calibration_id="A2")["manifest"]["hash"] != a["manifest"]["hash"]


def test_failed_validation_means_diagnose_not_retune():
    r = _run(holdout_criteria=lambda th: {"passed": False, "worst_link": "L17"})
    assert r["status"] == "needs_diagnosis" and not r["passed"] and r["retune_allowed"] is False and "manifest" not in r
    assert "residual map" in r["next_step"] and r["holdout"]["worst_link"] == "L17"


def test_second_calibration_against_the_same_holdout_is_refused_before_any_leak():
    ledger = cal.HoldoutLedger()
    _run(ledger=ledger)
    calls = {"n": 0}

    def crit(th):
        calls["n"] += 1
        return {"passed": True}

    with pytest.raises(cal.HoldoutBurnedError):
        _run(ledger=ledger, holdout_criteria=crit)
    assert calls["n"] == 0  # the criteria never saw the burned hold-out
    assert _run(ledger=ledger, holdout_id="H2")["status"] == "frozen"  # a fresh hold-out works


def test_verification_gate_blocks_tuning_to_hide_code_defects():
    calls = {"n": 0}

    def counting(theta, ss):
        calls["n"] += 1
        return 0.0

    with pytest.raises(RuntimeError, match="V1 and V2"):
        cal.calibrate(counting, KW["theta0"], KW["bounds"], KW["names"], holdout_criteria=_hold, ledger=cal.HoldoutLedger(), lineage="L", holdout_id="H", calibration_id="A", verification_passed=False)
    assert calls["n"] == 0


def test_weakly_identified_parameter_is_frozen_by_the_profile_step():
    def noisy(theta, ss):  # strong a, weak b, large seed noise: the 2 SE criterion freezes b although screening keeps it
        return float(50.0 * (theta[0] - 2.0) ** 2 + 30.0 * (theta[1] - 1.0) ** 2 + 20.0 * np.random.default_rng(ss).normal())

    r = cal.calibrate(noisy, [0.5, 0.2], [(0, 4), (0, 2)], ["a", "b"], holdout_criteria=lambda th: {"passed": abs(th[0] - 2) < 0.2}, ledger=cal.HoldoutLedger(), lineage="L", holdout_id="H", calibration_id="A", verification_passed=True, master_seed=3)
    assert r["screen"]["kept_after_screen"] == ["a", "b"]  # mu*_b / mu*_a = 0.15 >= 5 %
    assert [p["identifiable"] for p in r["profiles"]] == [True, False] and r["free"] == ["a"] and r["frozen"] == {"b": 0.2}
    assert r["theta"][1] == 0.2 and r["theta"][0] == pytest.approx(2.0, abs=0.1)


def test_spsa_fit_runs_and_improves_the_loss():
    r = _run(fit="spsa", max_evals=600, holdout_criteria=lambda th: {"passed": True})
    ref = np.mean([_loss(np.array(KW["theta0"]), s) for s in np.random.SeedSequence(3).spawn(5)])
    assert r["loss"] < ref and r["free"] == ["a", "b"]


def test_calibrate_validation():
    for over in (
        {"morris_r": 10}, {"m_seeds": 1}, {"max_evals": 5}, {"fit": "gradient"},
        {"theta0": [9.0, 0.2, 0.5]}, {"bounds": [(0.0, 4.0), (2.0, 2.0), (0.0, 1.0)]}, {"names": ["a", "b"]},
    ):
        with pytest.raises(ValueError):
            _run(**over)
    with pytest.raises(ValueError):
        cal.calibrate(lambda th, ss: float("nan"), [0.5], [(0.0, 1.0)], ["a"], holdout_criteria=_hold, ledger=cal.HoldoutLedger(), lineage="L", holdout_id="H", calibration_id="A", verification_passed=True)


# --------------------------------------------------------------------------- posterior predictive and total uncertainty
def test_posterior_predictive_pvalue_flags_the_tails():
    rep = np.linspace(0.0, 1.0, 101)
    mid = cal.posterior_predictive_pvalue(0.5, rep)
    assert mid["p_B"] == pytest.approx(51 / 101) and not mid["warn"] and mid["n_rep"] == 101
    assert cal.posterior_predictive_pvalue(2.0, rep)["warn"] and cal.posterior_predictive_pvalue(2.0, rep)["p_B"] == 0.0  # the model never produces data like y_obs
    assert cal.posterior_predictive_pvalue(-1.0, rep)["p_B"] == 1.0 and cal.posterior_predictive_pvalue(-1.0, rep)["warn"]
    for bad in (lambda: cal.posterior_predictive_pvalue(0.5, rep[:10]), lambda: cal.posterior_predictive_pvalue(float("nan"), rep), lambda: cal.posterior_predictive_pvalue(0.5, np.where(rep > 0.5, np.nan, rep))):
        with pytest.raises(ValueError):
            bad()


def test_total_prediction_sigma_adds_variances():
    assert cal.total_prediction_sigma(3.0, 4.0, 0.0, 0.0) == pytest.approx(5.0)
    assert cal.total_prediction_sigma(1.0, 1.0, 1.0, 1.0) == pytest.approx(2.0)
    for bad in ((-1.0, 0.0, 0.0, 0.0), (1.0, float("nan"), 0.0, 0.0)):
        with pytest.raises(ValueError):
            cal.total_prediction_sigma(*bad)
