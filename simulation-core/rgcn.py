"""R-GCN-lite: relation-aware graph convolution forward pass (§14.2.2) + section 14.2 contract helpers.

Legacy ``rgcn_forward`` / ``rgcn_multi_layer`` are kept (``analysis`` calls them); they now reject invalid edge indices
(a negative index used to wrap silently around the node array) and non-finite inputs -- valid inputs behave exactly as before.
Section 14.2 additions: ``check_contract`` (unknown node type / relation => error, never an implicit inference),
``rgcn_layer`` (set semantics for N_r(v), W_0 per node type, relation term dropped when N_r(v) is empty),
``rgcn_stack`` (L <= 3, U), ``readout`` (mean + max) and ``masked_softmax`` (pi ∝ exp(l) m).

Implements the message-passing layer described in the spec:

    h_v' = activation( W_self h_v + sum_r W_r * mean_{u in N_r(v)} h_u )

with per-relation weight matrices and mean aggregation (R-GCN style).
Deterministic, numpy-only, synthetic weights — NOT trained.
"""

from __future__ import annotations

from typing import Any

import numpy as np


MAX_LAYERS = 3  # U: the typical dependency chain (power -> pump -> hospital) has length 2; deeper stacks over-smooth
MAX_RELATIONS = 8  # U


def _check_edges(n: int, relations: dict[str, list[tuple[int, int]]]) -> None:
    """Every edge endpoint must be an integer in [0, n): a negative index would silently wrap in numpy."""
    for rname, edges in relations.items():
        for e in edges:
            src, dst = e
            for v in (src, dst):
                if int(v) != v or not 0 <= v < n:
                    raise ValueError(f"relation {rname!r}: edge {tuple(e)} references a node outside [0, {n})")


def rgcn_forward(
    node_features: np.ndarray,
    relations: dict[str, list[tuple[int, int]]],
    weights_self: np.ndarray,
    weights_rel: dict[str, np.ndarray],
    activation: str = "relu",
) -> dict[str, Any]:
    """One R-GCN propagation step.

    node_features: (n, d_in)
    relations: {relation_name: [(src, dst), ...]} directed edges src->dst
    weights_self: (d_out, d_in)
    weights_rel: {relation_name: (d_out, d_in)}
    """
    X = np.asarray(node_features, dtype=float)
    n, d_in = X.shape
    if not np.all(np.isfinite(X)):
        raise ValueError("node features must be finite")
    _check_edges(n, relations)
    Ws = np.asarray(weights_self, dtype=float)
    weights_rel = {k: np.asarray(v, dtype=float) for k, v in weights_rel.items()}
    d_out = Ws.shape[0]
    if Ws.shape[1] != d_in:
        raise ValueError("weights_self shape mismatch")

    out = X @ Ws.T
    agg_counts = np.zeros(n)
    for rname, edges in relations.items():
        if rname not in weights_rel:
            raise ValueError(f"missing weights for relation {rname!r}")
        W = weights_rel[rname]
        if W.shape != (d_out, d_in):
            raise ValueError(f"weights for {rname!r} shape mismatch")
        # accumulate neighbor messages per dst
        msg_sum = np.zeros((n, d_out))
        deg = np.zeros(n)
        for src, dst in edges:
            msg_sum[dst] += X[src] @ W.T
            deg[dst] += 1
        mean_msg = np.zeros((n, d_out))
        mask = deg > 0
        mean_msg[mask] = msg_sum[mask] / deg[mask, None]
        out += mean_msg
        agg_counts += deg

    if activation == "relu":
        H = np.maximum(out, 0.0)
    elif activation == "tanh":
        H = np.tanh(out)
    elif activation == "none":
        H = out
    else:
        raise ValueError(f"unknown activation {activation!r}")

    return {
        "output": H.tolist(),
        "shape": list(H.shape),
        "n_nodes": n,
        "relations_used": sorted(relations.keys()),
        "note": "Untrained R-GCN-lite forward pass; deterministic; U.",
    }


def rgcn_multi_layer(
    node_features: np.ndarray,
    relations: dict[str, list[tuple[int, int]]],
    layer_params: list[dict[str, Any]],
    activation: str = "relu",
) -> dict[str, Any]:
    """Stack several R-GCN layers (each with self + per-relation weights)."""
    H = np.asarray(node_features, dtype=float)
    for i, lp in enumerate(layer_params):
        res = rgcn_forward(H, relations, lp["W_self"], lp["W_rel"], activation)
        H = np.asarray(res["output"], dtype=float)
    return {
        "output": H.tolist(),
        "n_layers": len(layer_params),
        "note": "Multi-layer R-GCN-lite; no normalization/dropout; U.",
    }


# ----------------------------------------------------------------------------------------------- section 14.2 additions


def check_contract(
    node_types: list[str] | None,
    relations: dict[str, list[tuple[int, int]]],
    allowed_node_types: set[str] | None = None,
    allowed_relations: set[str] | None = None,
) -> None:
    """Unknown node types or relations are a contract error ([10]), never an implicit inference (14.2.3 c)."""
    if allowed_node_types is not None and node_types is not None:
        bad = sorted(set(node_types) - set(allowed_node_types))
        if bad:
            raise ValueError(f"unknown node types: {bad}")
    if allowed_relations is not None:
        bad = sorted(set(relations) - set(allowed_relations))
        if bad:
            raise ValueError(f"unknown relations: {bad}")
    if len(relations) > MAX_RELATIONS:
        raise ValueError(f"at most {MAX_RELATIONS} relations (U), got {len(relations)}")


def rgcn_layer(
    X: np.ndarray,
    relations: dict[str, list[tuple[int, int]]],
    W_self: np.ndarray | None,
    W_rel: dict[str, np.ndarray],
    activation: str = "relu",
    node_types: list[str] | None = None,
    W_self_by_type: dict[str, np.ndarray] | None = None,
) -> np.ndarray:
    """h_v' = act( W_0 h_v + sum_r (1/|N_r(v)|) sum_{u in N_r(v)} W_r h_u ),  N_r(v) = {u : (u -r-> v)} (a SET: duplicate edges
    count once); the term of relation r is dropped when N_r(v) is empty.  W_0 is per node type when ``W_self_by_type`` is given."""
    H = np.asarray(X, dtype=float)
    if H.ndim != 2 or not np.all(np.isfinite(H)):
        raise ValueError("X must be a finite (n, d) array")
    n, d_in = H.shape
    _check_edges(n, relations)
    if W_self_by_type is not None:
        if node_types is None or len(node_types) != n:
            raise ValueError("node_types (one per node) are required with W_self_by_type")
        unknown = sorted(set(node_types) - set(W_self_by_type))
        if unknown:
            raise ValueError(f"no W_0 for node types {unknown}")
        d_out = np.asarray(next(iter(W_self_by_type.values()))).shape[0]
        out = np.stack([np.asarray(W_self_by_type[t], dtype=float) @ H[i] for i, t in enumerate(node_types)])
    else:
        if W_self is None:
            raise ValueError("W_self is required")
        Ws = np.asarray(W_self, dtype=float)
        d_out = Ws.shape[0]
        out = H @ Ws.T
    if out.shape != (n, d_out):
        raise ValueError("W_0 shape mismatch")
    for rname, edges in relations.items():
        uniq = sorted(set((int(a), int(b)) for a, b in edges))
        if not uniq:
            continue
        if rname not in W_rel:
            raise ValueError(f"missing weights for relation {rname!r}")
        W = np.asarray(W_rel[rname], dtype=float)
        if W.shape != (d_out, d_in):
            raise ValueError(f"weights for {rname!r} shape mismatch")
        acc = np.zeros((n, d_out))
        deg = np.zeros(n)
        for src, dst in uniq:
            acc[dst] += W @ H[src]
            deg[dst] += 1.0
        has = deg > 0
        out[has] += acc[has] / deg[has, None]
    if activation == "relu":
        return np.maximum(out, 0.0)
    if activation == "tanh":
        return np.tanh(out)
    if activation == "none":
        return out
    raise ValueError(f"unknown activation {activation!r}")


def rgcn_stack(
    X: np.ndarray,
    relations: dict[str, list[tuple[int, int]]],
    layers: list[dict[str, Any]],
    activation: str = "relu",
    node_types: list[str] | None = None,
    max_layers: int = MAX_LAYERS,
) -> np.ndarray:
    """L <= 3 stacked layers (U).  Each layer dict: W_self (or W_self_by_type) and W_rel."""
    if len(layers) > max_layers:
        raise ValueError(f"{len(layers)} layers exceed L <= {max_layers} (over-smoothing guard, U)")
    H = np.asarray(X, dtype=float)
    for lp in layers:
        H = rgcn_layer(H, relations, lp.get("W_self"), lp["W_rel"], activation, node_types, lp.get("W_self_by_type"))
    return H


def readout(H: np.ndarray) -> dict[str, Any]:
    """Global read-out g = [mean_v h_v ; max_v h_v] (14.2.3)."""
    A = np.asarray(H, dtype=float)
    if A.ndim != 2 or A.shape[0] == 0:
        raise ValueError("H must be a non-empty (n, d) array")
    return {"mean": A.mean(axis=0), "max": A.max(axis=0), "vector": np.concatenate([A.mean(axis=0), A.max(axis=0)])}


def masked_softmax(logits: np.ndarray, mask: np.ndarray) -> np.ndarray:
    """pi ∝ exp(l) m: masked logits are -inf BEFORE the softmax, so a masked action has probability exactly 0.
    An all-masked state is an error (no admissible action), not a uniform distribution."""
    l = np.asarray(logits, dtype=float)
    m = np.asarray(mask).astype(bool)
    if l.shape != m.shape or l.ndim != 1:
        raise ValueError("logits and mask must be 1-D arrays of equal length")
    if not m.any():
        raise ValueError("no admissible action (all masked)")
    if not np.all(np.isfinite(l[m])):
        raise ValueError("logits of admissible actions must be finite")
    z = np.where(m, l, -np.inf)
    z = z - z[m].max()
    e = np.where(m, np.exp(z), 0.0)
    return e / e.sum()
