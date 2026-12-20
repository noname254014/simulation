"""neural_orchestrator.py - trainer / reference implementation of the "brain behind the city" (numpy only).

The live city (TypeScript, ``frontend/web/src/lib/hanoiLive``) lets a small MLP set eight city-wide control knobs every 15 simulated seconds
(signal cycle multiplier, adaptive-split gain, speed advisory, demand throttle, metro bias, metro dwell multiplier, risk aversion, sheltering
rate).  This module is the *offline* half:

* the same network forward pass as ``nn/mlp.ts`` (tanh, tanh, sigmoid; float64) so weights trained here run unchanged in the browser,
* behaviour cloning (supervised regression of the expert policy ``nn/teacher.ts``) with Adam, mini-batches and weight decay,
* DAgger bookkeeping (Ross, Gordon, Bagnell 2011): datasets from several iterations are aggregated, labels always come from the teacher,
* the weights file format ``hanoi-orchestrator-weights/1`` (JSON; ``W[l]`` row-major out x in, ``b[l]``) and golden-vector helpers used by the
  TypeScript <-> Python parity test.

Honesty label: the expert rule and the benchmark objective are engineering heuristics (label U) - the network learns to reproduce and
smooth them, it does not discover physics.  Nothing here touches the ``simulator._CODE_FILES`` hashed core.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

import numpy as np

WEIGHTS_SCHEMA = "hanoi-orchestrator-weights/1"
N_FEATURES = 16
N_OUTPUTS = 8
LAYERS = (N_FEATURES, 32, 16, N_OUTPUTS)

FEATURE_NAMES = (
    "sin_hour", "cos_hour", "rain", "wind", "fog", "speed_ratio", "queue_density", "stalled_share",
    "road_passable", "flooded_area", "metro_waiting", "peds_outdoors", "demand_level", "building_damage", "signals_dark", "stranded",
)

# (key, lo, hi, neutral) - must equal CONTROL_SPECS in nn/specs.ts
CONTROL_SPECS = (
    ("cycleMult", 0.7, 1.5, 1.0),
    ("adaptGain", 0.0, 2.0, 1.0),
    ("speedFactor", 0.5, 1.0, 1.0),
    ("demandThrottle", 0.0, 1.0, 1.0),
    ("metroBias", -1.0, 1.0, 0.0),
    ("metroDwellMult", 0.7, 1.5, 1.0),
    ("riskAversion", 0.5, 2.0, 1.0),
    ("shelterBoost", 0.5, 2.0, 1.0),
)


def u_to_control(u: Sequence[float]) -> dict[str, float]:
    """Normalised network output in [0, 1] -> control values (clamped to the declared ranges)."""
    out: dict[str, float] = {}
    for (key, lo, hi, neutral), v in zip(CONTROL_SPECS, u):
        v = (neutral - lo) / (hi - lo) if not math.isfinite(v) else min(1.0, max(0.0, float(v)))
        out[key] = lo + v * (hi - lo)
    return out


def control_to_u(c: dict[str, float]) -> list[float]:
    return [min(1.0, max(0.0, (c[k] - lo) / (hi - lo))) for k, lo, hi, _ in CONTROL_SPECS]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


@dataclass
class MLP:
    """Dense network ``16 -> 32 -> 16 -> 8``: tanh hidden layers, sigmoid output.  ``W[l]`` has shape (out, in)."""

    layers: tuple[int, ...] = LAYERS
    W: list[np.ndarray] = field(default_factory=list)
    b: list[np.ndarray] = field(default_factory=list)

    @classmethod
    def glorot(cls, seed: int = 0, layers: Sequence[int] = LAYERS) -> "MLP":
        rng = np.random.default_rng(seed)
        m = cls(layers=tuple(layers))
        for nin, nout in zip(layers[:-1], layers[1:]):
            lim = math.sqrt(6.0 / (nin + nout))
            m.W.append(rng.uniform(-lim, lim, size=(nout, nin)))
            m.b.append(np.zeros(nout))
        return m

    # ------------------------------------------------------------------ forward / backward
    def forward(self, x: np.ndarray, cache: bool = False):
        a = np.atleast_2d(np.asarray(x, dtype=np.float64))
        acts = [a]
        last = len(self.W) - 1
        for l, (W, b) in enumerate(zip(self.W, self.b)):
            z = a @ W.T + b
            a = _sigmoid(z) if l == last else np.tanh(z)
            acts.append(a)
        out = acts[-1]
        return (out, acts) if cache else out

    def predict(self, x: Sequence[float]) -> np.ndarray:
        return self.forward(np.asarray(x, dtype=np.float64))[0]

    def _grads(self, x: np.ndarray, y: np.ndarray):
        out, acts = self.forward(x, cache=True)
        n = x.shape[0]
        loss = float(np.mean((out - y) ** 2))
        # d loss / d z_last for MSE + sigmoid
        delta = (2.0 / (n * y.shape[1])) * (out - y) * out * (1.0 - out)
        gW: list[np.ndarray] = [None] * len(self.W)  # type: ignore[list-item]
        gb: list[np.ndarray] = [None] * len(self.W)  # type: ignore[list-item]
        for l in range(len(self.W) - 1, -1, -1):
            gW[l] = delta.T @ acts[l]
            gb[l] = delta.sum(axis=0)
            if l > 0:
                delta = (delta @ self.W[l]) * (1.0 - acts[l] ** 2)
        return loss, gW, gb

    # ------------------------------------------------------------------ io
    def to_json(self, meta: dict | None = None) -> dict:
        return {
            "schema": WEIGHTS_SCHEMA,
            "layers": list(self.layers),
            "W": [w.reshape(-1).tolist() for w in self.W],
            "b": [b.tolist() for b in self.b],
            "meta": meta or {},
        }

    @classmethod
    def from_json(cls, j: dict) -> "MLP":
        if j.get("schema") != WEIGHTS_SCHEMA:
            raise ValueError(f"unexpected schema {j.get('schema')!r}")
        layers = tuple(int(v) for v in j["layers"])
        if layers[0] != N_FEATURES or layers[-1] != N_OUTPUTS:
            raise ValueError("layer sizes do not match the orchestrator contract")
        m = cls(layers=layers)
        for l, (nin, nout) in enumerate(zip(layers[:-1], layers[1:])):
            w = np.asarray(j["W"][l], dtype=np.float64)
            b = np.asarray(j["b"][l], dtype=np.float64)
            if w.size != nin * nout or b.size != nout:
                raise ValueError(f"weights of layer {l} have the wrong size")
            if not (np.isfinite(w).all() and np.isfinite(b).all()):
                raise ValueError("non-finite weights")
            m.W.append(w.reshape(nout, nin))
            m.b.append(b)
        return m

    def save(self, path: str | Path, meta: dict | None = None) -> None:
        Path(path).write_text(json.dumps(self.to_json(meta), separators=(",", ":")), encoding="utf-8")

    @classmethod
    def load(cls, path: str | Path) -> "MLP":
        return cls.from_json(json.loads(Path(path).read_text(encoding="utf-8")))


@dataclass
class TrainResult:
    model: MLP
    train_loss: float
    val_loss: float
    epochs: int
    history: list[tuple[int, float, float]]


def train_bc(
    X: np.ndarray,
    U: np.ndarray,
    *,
    model: MLP | None = None,
    epochs: int = 400,
    lr: float = 3e-3,
    batch: int = 128,
    weight_decay: float = 1e-5,
    val_frac: float = 0.15,
    seed: int = 0,
    patience: int = 60,
) -> TrainResult:
    """Behaviour cloning: minimise mean squared error between the network and the teacher's normalised action (Adam, early stopping)."""
    X = np.asarray(X, dtype=np.float64)
    U = np.asarray(U, dtype=np.float64)
    if X.ndim != 2 or X.shape[1] != N_FEATURES or U.shape != (X.shape[0], N_OUTPUTS):
        raise ValueError("expected X (n, 16) and U (n, 8)")
    if not (np.isfinite(X).all() and np.isfinite(U).all()):
        raise ValueError("non-finite training data")
    rng = np.random.default_rng(seed)
    idx = rng.permutation(X.shape[0])
    n_val = int(round(val_frac * X.shape[0])) if X.shape[0] >= 20 else 0
    va, tr = idx[:n_val], idx[n_val:]
    m = model if model is not None else MLP.glorot(seed)
    mW = [np.zeros_like(w) for w in m.W]
    vW = [np.zeros_like(w) for w in m.W]
    mb = [np.zeros_like(b) for b in m.b]
    vb = [np.zeros_like(b) for b in m.b]
    b1, b2, eps = 0.9, 0.999, 1e-8
    step = 0
    best = (math.inf, None)
    hist: list[tuple[int, float, float]] = []
    bad = 0
    for ep in range(1, epochs + 1):
        order = rng.permutation(tr)
        run = 0.0
        nb = 0
        for s in range(0, len(order), batch):
            sel = order[s : s + batch]
            loss, gW, gb = m._grads(X[sel], U[sel])
            step += 1
            c1 = 1 - b1**step
            c2 = 1 - b2**step
            for l in range(len(m.W)):
                g = gW[l] + weight_decay * m.W[l]
                mW[l] = b1 * mW[l] + (1 - b1) * g
                vW[l] = b2 * vW[l] + (1 - b2) * g * g
                m.W[l] -= lr * (mW[l] / c1) / (np.sqrt(vW[l] / c2) + eps)
                mb[l] = b1 * mb[l] + (1 - b1) * gb[l]
                vb[l] = b2 * vb[l] + (1 - b2) * gb[l] * gb[l]
                m.b[l] -= lr * (mb[l] / c1) / (np.sqrt(vb[l] / c2) + eps)
            run += loss
            nb += 1
        tl = run / max(1, nb)
        vl = float(np.mean((m.forward(X[va]) - U[va]) ** 2)) if n_val else tl
        if ep % 10 == 0 or ep == 1:
            hist.append((ep, tl, vl))
        if vl < best[0] - 1e-9:
            best = (vl, ([w.copy() for w in m.W], [b.copy() for b in m.b]))
            bad = 0
        else:
            bad += 1
            if bad >= patience:
                break
    if best[1] is not None:
        m.W, m.b = best[1]
    final_tr = float(np.mean((m.forward(X[tr]) - U[tr]) ** 2))
    final_va = float(np.mean((m.forward(X[va]) - U[va]) ** 2)) if n_val else final_tr
    return TrainResult(m, final_tr, final_va, ep, hist)


def aggregate(datasets: Iterable[tuple[np.ndarray, np.ndarray]]) -> tuple[np.ndarray, np.ndarray]:
    """DAgger: concatenate the (state, teacher label) pairs gathered at every iteration."""
    xs, us = zip(*datasets)
    return np.concatenate(xs, axis=0), np.concatenate(us, axis=0)


def load_rows(paths: Iterable[str | Path]) -> tuple[np.ndarray, np.ndarray]:
    """Read the JSON files written by ``tools/nn_job.ts --record`` (a list of {f: [16], u: [8]})."""
    xs: list[list[float]] = []
    us: list[list[float]] = []
    for p in paths:
        for r in json.loads(Path(p).read_text(encoding="utf-8")):
            xs.append(r["f"])
            us.append(r["u"])
    return np.asarray(xs, dtype=np.float64), np.asarray(us, dtype=np.float64)


def golden(model: MLP, n: int = 12, seed: int = 5) -> dict:
    """Golden vectors for the TypeScript parity test: weights + random inputs + expected outputs."""
    rng = np.random.default_rng(seed)
    X = rng.uniform(-1.0, 1.5, size=(n, N_FEATURES))
    return {"weights": model.to_json({"purpose": "parity"}), "inputs": X.tolist(), "outputs": model.forward(X).tolist()}


def _cli() -> None:
    import argparse

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("train", help="behaviour-cloning from recorded rows")
    t.add_argument("--data", nargs="+", required=True)
    t.add_argument("--out", required=True)
    t.add_argument("--init", help="start from an existing weights file (DAgger iteration > 0)")
    t.add_argument("--epochs", type=int, default=600)
    t.add_argument("--lr", type=float, default=3e-3)
    t.add_argument("--seed", type=int, default=0)
    g = sub.add_parser("golden", help="write golden vectors for the TypeScript parity test")
    g.add_argument("--out", required=True)
    g.add_argument("--seed", type=int, default=3)
    a = ap.parse_args()
    if a.cmd == "train":
        X, U = load_rows(a.data)
        init = MLP.load(a.init) if a.init else None
        r = train_bc(X, U, model=init, epochs=a.epochs, lr=a.lr, seed=a.seed)
        r.model.save(a.out, {"samples": int(X.shape[0]), "train_mse": r.train_loss, "val_mse": r.val_loss, "epochs": r.epochs, "seed": a.seed, "feature_names": list(FEATURE_NAMES), "output_names": [c[0] for c in CONTROL_SPECS]})
        print(f"samples={X.shape[0]} train_mse={r.train_loss:.6f} val_mse={r.val_loss:.6f} epochs={r.epochs} -> {a.out}")
    else:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(golden(MLP.glorot(a.seed)), separators=(",", ":")), encoding="utf-8")
        print(f"golden vectors -> {a.out}")


if __name__ == "__main__":
    _cli()
