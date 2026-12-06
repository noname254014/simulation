"""R-GCN-lite: relation-aware graph convolution forward pass (§14.2.2, reduced).

Implements the message-passing layer described in the spec:

    h_v' = activation( W_self h_v + sum_r W_r * mean_{u in N_r(v)} h_u )

with per-relation weight matrices and mean aggregation (R-GCN style).
Deterministic, numpy-only, synthetic weights — NOT trained.
"""

from __future__ import annotations

from typing import Any

import numpy as np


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
