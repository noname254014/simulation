"""DOC-02 section 14.2: heterogeneous message passing, contract errors, masks, read-out."""

from __future__ import annotations

import numpy as np
import pytest

import rgcn

X0 = np.array([[1.0, 0.2], [0.9, 0.5], [0.8, 0.9]])  # A = power source, B = pump station, C = hospital
W1 = np.array([[0.5, 0.1], [0.0, 0.5]])  # "supplied with power": A -> B, A -> C
W2 = np.array([[0.3, 0.0], [0.1, 0.3]])  # "supplied with water": B -> C
REL = {"power": [(0, 1), (0, 2)], "water": [(1, 2)]}
EXPECTED = [[1.0, 0.2], [1.42, 0.60], [1.59, 1.24]]


def test_hand_example_of_the_document_legacy_and_new_layer():
    legacy = rgcn.rgcn_forward(X0, REL, np.eye(2), {"power": W1, "water": W2})["output"]
    new = rgcn.rgcn_layer(X0, REL, np.eye(2), {"power": W1, "water": W2})
    assert np.array(legacy) == pytest.approx(np.array(EXPECTED), abs=1e-12) and new == pytest.approx(np.array(EXPECTED), abs=1e-12)


def test_the_hospital_sees_both_suppliers_after_one_layer_and_the_power_shock_through_the_pump_after_two():
    chain = {"power": [(0, 1)], "water": [(1, 2)]}  # A -> B (power), B -> C (water): C is not directly supplied with power
    layer = {"W_self": np.eye(2), "W_rel": {"power": W1, "water": W2}}
    X_shock = X0.copy()
    X_shock[0] += np.array([0.5, 0.5])  # a shock at the power source
    one = rgcn.rgcn_stack(X0, chain, [layer]), rgcn.rgcn_stack(X_shock, chain, [layer])
    two = rgcn.rgcn_stack(X0, chain, [layer, layer]), rgcn.rgcn_stack(X_shock, chain, [layer, layer])
    assert one[0][2] == pytest.approx(one[1][2])  # one layer: C cannot see A
    assert not np.allclose(two[0][2], two[1][2])  # two layers: the shock reaches C through the pump
    direct = rgcn.rgcn_layer(X0, REL, np.eye(2), {"power": W1, "water": W2})
    assert direct[2][0] > X0[2][0]  # C collects power AND water messages in ONE layer


def test_permutation_equivariance():
    rng = np.random.default_rng(1)
    n, d = 7, 3
    X = rng.standard_normal((n, d))
    rel = {"a": [(0, 1), (1, 2), (3, 2), (4, 5), (6, 0)], "b": [(2, 4), (5, 4), (0, 6)]}
    W = {"a": rng.standard_normal((4, d)), "b": rng.standard_normal((4, d))}
    Ws = rng.standard_normal((4, d))
    base = rgcn.rgcn_layer(X, rel, Ws, W)
    perm = rng.permutation(n)  # new index of old node i is perm[i]
    Xp = np.empty_like(X)
    Xp[perm] = X
    relp = {r: [(int(perm[u]), int(perm[v])) for u, v in e] for r, e in rel.items()}
    out = rgcn.rgcn_layer(Xp, relp, Ws, W)
    assert out[perm] == pytest.approx(base, abs=1e-12)  # relabelling the nodes only relabels the output (14.2.3 a)


def test_absent_package_and_empty_neighbourhoods():
    only_self = rgcn.rgcn_layer(X0, {"power": [], "water": []}, np.eye(2), {})  # no weights needed for a relation without edges
    assert only_self == pytest.approx(np.maximum(X0, 0.0))
    out = rgcn.rgcn_layer(X0, REL, np.eye(2), {"power": W1, "water": W2})
    assert out[0] == pytest.approx(X0[0])  # node A has no incoming edge: only the self term, nothing divided by 0
    partial = rgcn.rgcn_layer(X0, {"power": REL["power"]}, np.eye(2), {"power": W1, "water": W2})  # water package absent
    assert partial[2] == pytest.approx(np.maximum(X0[2] + W1 @ X0[0], 0.0))


def test_set_semantics_for_the_neighbourhood_versus_the_legacy_multigraph():
    rel = {"r": [(0, 2), (0, 2), (1, 2)]}  # duplicate edge 0 -> 2
    W = {"r": np.eye(2)}
    new = rgcn.rgcn_layer(X0, rel, np.zeros((2, 2)), W)
    assert new[2] == pytest.approx((X0[0] + X0[1]) / 2)  # N_r(2) = {0, 1}
    legacy = np.array(rgcn.rgcn_forward(X0, rel, np.zeros((2, 2)), W)["output"])
    assert legacy[2] == pytest.approx((2 * X0[0] + X0[1]) / 3)  # the legacy multigraph counts the duplicate twice
    rng = np.random.default_rng(3)  # without duplicates they agree (the analysis graph has none)
    edges = sorted({(int(a), int(b)) for a, b in rng.integers(0, 5, (12, 2))})
    Xr, Ws, Wr = rng.standard_normal((5, 3)), rng.standard_normal((2, 3)), rng.standard_normal((2, 3))
    assert np.array(rgcn.rgcn_forward(Xr, {"r": edges}, Ws, {"r": Wr})["output"]) == pytest.approx(rgcn.rgcn_layer(Xr, {"r": edges}, Ws, {"r": Wr}), abs=1e-12)


def test_per_node_type_self_weights():
    types = ["power", "pump", "hospital"]
    W0 = {"power": np.eye(2), "pump": 2 * np.eye(2), "hospital": 3 * np.eye(2)}
    out = rgcn.rgcn_layer(X0, {}, None, {}, node_types=types, W_self_by_type=W0, activation="none")
    assert out == pytest.approx(np.array([1, 2, 3])[:, None] * X0)
    with pytest.raises(ValueError):
        rgcn.rgcn_layer(X0, {}, None, {}, node_types=["power", "pump", "alien"], W_self_by_type=W0)  # unknown type: contract error
    with pytest.raises(ValueError):
        rgcn.rgcn_layer(X0, {}, None, {}, node_types=None, W_self_by_type=W0)


def test_contract_errors_and_limits():
    rgcn.check_contract(["road", "power"], {"flow": []}, {"road", "power"}, {"flow"})
    with pytest.raises(ValueError, match="unknown node types"):
        rgcn.check_contract(["road", "alien"], {}, {"road"}, None)
    with pytest.raises(ValueError, match="unknown relations"):
        rgcn.check_contract(None, {"teleport": []}, None, {"flow"})
    with pytest.raises(ValueError, match="at most 8"):
        rgcn.check_contract(None, {f"r{i}": [] for i in range(9)})
    with pytest.raises(ValueError, match="missing weights"):
        rgcn.rgcn_layer(X0, REL, np.eye(2), {"power": W1})  # relation with edges but no weights: no implicit inference
    layer = {"W_self": np.eye(2), "W_rel": {"power": W1, "water": W2}}
    assert rgcn.rgcn_stack(X0, REL, [layer] * 3).shape == (3, 2)
    with pytest.raises(ValueError, match="over-smoothing"):
        rgcn.rgcn_stack(X0, REL, [layer] * 4)
    for bad_act in ("gelu",):
        with pytest.raises(ValueError):
            rgcn.rgcn_layer(X0, REL, np.eye(2), {"power": W1, "water": W2}, activation=bad_act)


def test_invalid_edges_and_non_finite_inputs_are_rejected_instead_of_wrapping():
    for rel in ({"power": [(-1, 1)]}, {"power": [(0, 3)]}, {"power": [(0.5, 1)]}):
        with pytest.raises(ValueError, match="outside"):
            rgcn.rgcn_forward(X0, rel, np.eye(2), {"power": W1})  # (-1, 1) used to wrap silently to node 2
        with pytest.raises(ValueError, match="outside"):
            rgcn.rgcn_layer(X0, rel, np.eye(2), {"power": W1})
    Xn = X0.copy()
    Xn[1, 0] = np.nan
    with pytest.raises(ValueError):
        rgcn.rgcn_forward(Xn, REL, np.eye(2), {"power": W1, "water": W2})
    with pytest.raises(ValueError):
        rgcn.rgcn_layer(Xn, REL, np.eye(2), {"power": W1, "water": W2})


def test_readout():
    g = rgcn.readout(np.array([[1.0, -2.0], [3.0, 0.0], [2.0, 4.0]]))
    assert g["mean"] == pytest.approx([2.0, 2 / 3]) and g["max"] == pytest.approx([3.0, 4.0]) and g["vector"].shape == (4,)
    with pytest.raises(ValueError):
        rgcn.readout(np.zeros((0, 2)))


def test_masked_softmax():
    p = rgcn.masked_softmax(np.array([1.0, 2.0, 3.0, 0.5]), np.array([1, 0, 1, 1]))
    assert p[1] == 0.0 and p.sum() == pytest.approx(1.0)  # a masked action has probability exactly 0
    e = np.exp([1.0, 3.0, 0.5])
    assert p[[0, 2, 3]] == pytest.approx(e / e.sum())
    big = rgcn.masked_softmax(np.array([1000.0, 1001.0, -1e9]), np.array([1, 1, 1]))  # numerically stable
    assert big.sum() == pytest.approx(1.0) and big[1] > big[0] > 0
    shifted = rgcn.masked_softmax(np.array([1.0, 2.0, 3.0, 0.5]) + 50.0, np.array([1, 0, 1, 1]))
    assert shifted == pytest.approx(p)
    assert rgcn.masked_softmax(np.array([np.nan, 0.0]), np.array([0, 1]))[1] == 1.0  # a masked NaN logit is irrelevant ...
    with pytest.raises(ValueError, match="all masked"):
        rgcn.masked_softmax(np.array([1.0, 2.0]), np.array([0, 0]))
    with pytest.raises(ValueError):
        rgcn.masked_softmax(np.array([np.inf, 0.0]), np.array([1, 1]))  # ... but an admissible non-finite one is an error
    with pytest.raises(ValueError):
        rgcn.masked_softmax(np.array([1.0, 2.0]), np.array([1]))
