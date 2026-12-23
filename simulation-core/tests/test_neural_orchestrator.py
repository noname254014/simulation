"""Tests of the neural orchestrator trainer (numpy reference of nn/mlp.ts)."""
import json
from pathlib import Path

import numpy as np
import pytest

import neural_orchestrator as no


def test_contract_constants():
    assert no.LAYERS == (16, 32, 16, 8)
    assert len(no.FEATURE_NAMES) == no.N_FEATURES
    assert len(no.CONTROL_SPECS) == no.N_OUTPUTS
    for _, lo, hi, neutral in no.CONTROL_SPECS:
        assert lo < hi and lo <= neutral <= hi


def test_u_control_roundtrip_and_nan_guard():
    u = [0.0, 0.25, 0.5, 1.0, 0.5, 0.1, 0.9, 0.5]
    c = no.u_to_control(u)
    back = no.control_to_u(c)
    assert back == pytest.approx(u)
    c2 = no.u_to_control([float("nan")] * 8)
    for (k, lo, hi, neutral) in no.CONTROL_SPECS:
        assert c2[k] == pytest.approx(neutral)
    c3 = no.u_to_control([7.0] * 8)
    for (k, lo, hi, _) in no.CONTROL_SPECS:
        assert c3[k] == pytest.approx(hi)


def test_forward_shape_range_and_determinism():
    m = no.MLP.glorot(1)
    x = np.linspace(-1, 1, 16)
    y = m.predict(x)
    assert y.shape == (8,)
    assert np.all((y > 0) & (y < 1))
    assert np.array_equal(y, no.MLP.glorot(1).predict(x))


def test_gradient_matches_finite_differences():
    m = no.MLP.glorot(2)
    rng = np.random.default_rng(0)
    X = rng.normal(size=(6, 16))
    Y = rng.uniform(size=(6, 8))
    _, gW, gb = m._grads(X, Y)
    eps = 1e-6
    for l in range(3):
        for _ in range(4):
            i = rng.integers(m.W[l].shape[0])
            j = rng.integers(m.W[l].shape[1])
            m.W[l][i, j] += eps
            lp = float(np.mean((m.forward(X) - Y) ** 2))
            m.W[l][i, j] -= 2 * eps
            lm = float(np.mean((m.forward(X) - Y) ** 2))
            m.W[l][i, j] += eps
            assert gW[l][i, j] == pytest.approx((lp - lm) / (2 * eps), rel=1e-4, abs=1e-8)
        i = rng.integers(m.b[l].shape[0])
        m.b[l][i] += eps
        lp = float(np.mean((m.forward(X) - Y) ** 2))
        m.b[l][i] -= 2 * eps
        lm = float(np.mean((m.forward(X) - Y) ** 2))
        m.b[l][i] += eps
        assert gb[l][i] == pytest.approx((lp - lm) / (2 * eps), rel=1e-4, abs=1e-8)


def test_json_roundtrip(tmp_path):
    m = no.MLP.glorot(3)
    p = tmp_path / "w.json"
    m.save(p, {"note": "x"})
    m2 = no.MLP.load(p)
    x = np.random.default_rng(1).normal(size=(5, 16))
    assert np.array_equal(m.forward(x), m2.forward(x))
    j = json.loads(p.read_text())
    assert j["schema"] == no.WEIGHTS_SCHEMA
    nan_w = dict(j, W=[[float("nan")] * len(j["W"][0])] + j["W"][1:])
    with pytest.raises(ValueError):
        no.MLP.from_json(nan_w)
    bad = dict(j, schema="other")
    with pytest.raises(ValueError):
        no.MLP.from_json(bad)


def test_behaviour_cloning_learns_a_smooth_teacher():
    rng = np.random.default_rng(7)
    X = rng.uniform(-1, 1, size=(1500, 16))
    # smooth teacher: each output a sigmoid of a different linear/tanh mix of three features
    A = rng.normal(size=(16, 8)) * 0.35
    U = 1 / (1 + np.exp(-(np.tanh(X) @ A)))
    r = no.train_bc(X, U, epochs=300, seed=0)
    base = float(np.mean((U - U.mean(axis=0)) ** 2))
    assert r.val_loss < 0.1 * base
    assert r.val_loss < 5e-4


def test_train_rejects_bad_shapes_and_nan():
    with pytest.raises(ValueError):
        no.train_bc(np.zeros((10, 5)), np.zeros((10, 8)))
    X = np.zeros((30, 16))
    U = np.zeros((30, 8))
    U[0, 0] = np.nan
    with pytest.raises(ValueError):
        no.train_bc(X, U)


def test_aggregate_concatenates():
    a = (np.zeros((3, 16)), np.zeros((3, 8)))
    b = (np.ones((2, 16)), np.ones((2, 8)))
    X, U = no.aggregate([a, b])
    assert X.shape == (5, 16) and U.shape == (5, 8)


def test_golden_vectors_self_consistent():
    g = no.golden(no.MLP.glorot(4), n=5)
    m = no.MLP.from_json(g["weights"])
    assert np.allclose(m.forward(np.asarray(g["inputs"])), np.asarray(g["outputs"]), atol=1e-12)


GOLDEN = Path(__file__).parent / "data" / "orchestrator_golden.json"


@pytest.mark.skipif(not GOLDEN.exists(), reason="golden file written by frontend/web/tools/nn_parity.ts")
def test_typescript_parity_golden_file():
    """The TypeScript MLP (nn/mlp.ts) wrote its outputs for random inputs; numpy must reproduce them to 1e-9."""
    g = json.loads(GOLDEN.read_text())
    m = no.MLP.from_json(g["weights"])
    y = m.forward(np.asarray(g["inputs"]))
    assert np.max(np.abs(y - np.asarray(g["outputs"]))) < 1e-9
