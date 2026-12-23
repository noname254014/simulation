"""sectorpack: anchored cascade (B40) and the documented differences of the legacy functions (B40, B41)."""

from __future__ import annotations

import pytest

import invariant_gate as g
import sectorpack as sp

PHI0 = {"power": 1.0, "water": 0.6, "comms": 0.9, "health": 1.0}
EDGES = [
    {"from": "power", "to": "water", "type": "requires"},
    {"from": "power", "to": "comms", "type": "requires"},
    {"from": "water", "to": "health", "type": "supports", "weight": 0.5},
    {"from": "comms", "to": "health", "type": "supports", "weight": 0.4},
]


def test_service_level_bands_and_no_clipping():
    assert [sp.service_level(v)["band"] for v in (1.0, 0.9, 0.5, 0.1, 0.0)] == [
        "nominal", "degraded_minor", "degraded_major", "critical", "failed"]
    for bad in (-1e-9, 1.0000001):
        with pytest.raises(ValueError):
            sp.service_level(bad)


def test_legacy_requires_chain_is_a_fixed_point_but_supports_decays_B40():
    assert sp.cascade_to_fixpoint({"a": 0.3, "b": 1.0}, [{"from": "a", "to": "b", "type": "requires"}])["phi"]["b"] == 0.3
    legacy = sp.cascade_to_fixpoint(PHI0, EDGES)
    assert legacy["rounds"] == 50 and legacy["phi"]["health"] < 1e-4  # no real fixed point: repeated multiplication
    one = sp.cascade_step(PHI0, EDGES)["phi"]["health"]
    assert one == pytest.approx(0.8)  # the first round is the correct one
    assert sp.cascade_step(sp.cascade_step(PHI0, EDGES)["phi"], EDGES)["phi"]["health"] == pytest.approx(0.64)  # 2nd: 0.8*0.8


def test_anchored_cascade_reaches_a_true_fixed_point():
    res = sp.cascade_fixpoint_anchored(PHI0, EDGES)
    assert res["converged"] and res["rounds"] == 2
    assert res["phi"] == pytest.approx({"power": 1.0, "water": 0.6, "comms": 0.9, "health": 0.8})
    # fixed point: one more round changes nothing, and the first anchored round equals the legacy first round
    again = sp.cascade_step_anchored(res["phi"], PHI0, EDGES)
    assert not again["changed"]
    assert sp.cascade_step_anchored(PHI0, PHI0, EDGES)["phi"] == pytest.approx(sp.cascade_step(PHI0, EDGES)["phi"])


def test_anchored_power_failure_propagates_through_requires_then_supports():
    res = sp.cascade_fixpoint_anchored(dict(PHI0, power=0.2), EDGES)
    assert res["phi"]["water"] == pytest.approx(0.2) and res["phi"]["comms"] == pytest.approx(0.2)
    assert res["phi"]["health"] == pytest.approx(min(1 - 0.5 * 0.8, 1 - 0.4 * 0.8))  # min over the two supports edges
    assert res["rounds"] == 3 and res["bands"]["health"] == "degraded_major"


def test_anchored_cycle_matches_the_closed_form():
    cyc = [{"from": "a", "to": "b", "type": "supports", "weight": 0.5}, {"from": "b", "to": "a", "type": "supports", "weight": 0.5}]
    res = sp.cascade_fixpoint_anchored({"a": 0.6, "b": 1.0}, cyc)
    # a = 0.6 (1 - 0.5 (1 - b)), b = 1 - 0.5 (1 - a)  =>  a = 0.45/0.85, b = 0.5 + a/2
    a = 0.45 / 0.85
    assert res["converged"] and res["phi"]["a"] == pytest.approx(a, abs=1e-10) and res["phi"]["b"] == pytest.approx(0.5 + a / 2, abs=1e-10)
    stuck = sp.cascade_fixpoint_anchored({"a": 0.6, "b": 1.0}, cyc, max_rounds=3)
    assert not stuck["converged"] and stuck["rounds"] == 3  # non-convergence is reported, never silent


def test_anchored_iterates_are_monotone_non_increasing():
    phi = dict(PHI0, power=0.3)
    prev = dict(phi)
    for _ in range(6):
        phi = sp.cascade_step_anchored(phi, PHI0, EDGES)["phi"]
        assert all(phi[k] <= prev[k] + 1e-15 for k in phi)
        prev = phi


def test_anchored_validation_does_not_repair():
    with pytest.raises(ValueError):
        sp.cascade_fixpoint_anchored(dict(PHI0, water=1.2), EDGES)
    with pytest.raises(ValueError):
        sp.cascade_fixpoint_anchored(PHI0, [{"from": "power", "to": "water", "type": "suports"}])  # typo is not 'supports'
    with pytest.raises(ValueError):
        sp.cascade_fixpoint_anchored(PHI0, [{"from": "power", "to": "water", "type": "supports", "weight": 1.5}])
    assert sp.cascade_fixpoint_anchored({"x": 0.5}, [])["rounds"] == 1  # no edges: nothing to propagate


def test_legacy_degrade_ladder_differs_from_the_spec_ladder_B41():
    # legacy: falls back when the budget is respected and goes 3 -> 4 on any exceedance
    assert sp.degrade_ladder_step(2, 5.0, 6.0, 5.0)["level"] == 1
    assert sp.degrade_ladder_step(3, 9.0, 6.0, 9.0)["level"] == 4
    # spec 13.3.5: the level never decreases within a run and level 4 needs RSS / disk exhaustion
    lad = g.DegradeLadder(patience_steps=2)
    for t in (9.0, 9.0, 9.0, 9.0, 9.0, 9.0):
        lad.update(t)
    assert lad.level == 3
    for _ in range(10):
        lad.update(1.0)
    assert lad.level >= 1 and lad.degraded  # never back to a clean run
    assert lad.update(1.0, rss_bytes=5 * 1024**3) == 4
