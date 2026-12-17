"""MOD-CORTEX: multi-sector reward and action menu (14.1), the gated, modulated graph cell with three-factor plasticity (14.6,
a HYPOTHESIS: ADR-022) and the ablation protocol with its pre-registered decision rule (14.7, TST-AI-03).  DOC-02.

* ``multi_sector_reward``  r_k = - sum_s w_s dJ_s / J_s^ref (w >= 0, sum w = 1); the component vector is always returned.
* ``build_action_menu`` / ``static_mask``  theta is discretised into a menu of at most 64 arms; the mask removes levers that are
  not available (package off, cooldown, no concurrent slot).  The mask handles STATIC availability only (dynamic safety = shield).
* ``GatedModulatedGraphCell``  f = f_max sigma(.), c_k = f c_{k-1} + m (i * c~), h = o tanh(c), global gain m_k, eligibility trace
  e and fast weights omega (reset at the start of every run).  |c| < m_max / (1 - f_max) = 15 (BIBO of the cell state only --
  not a safety guarantee).  Ablation switches: ``modulate=False`` (m == 1, branch A3), ``plastic=False`` / eta = 0 (A4), both (A2).
* ``paired_sample_size`` (exact, non-central t), ``rtf_budget``, ``paired_t_summary``, ``bootstrap_percentile_ci``,
  ``branch_conditions`` + ``ablation_decision``: keep A5 iff conditions (1)-(5) hold, else A2, else A0.
Status labels: T = theory, C = reproduced by code, U = unvalidated default (listed in the docstrings and in PROGRESS.md).
"""

from __future__ import annotations

import hashlib
import math
from typing import Any, Mapping, Sequence

import numpy as np

# ----------------------------------------------------------------------------------------------- 14.1 reward and menu

MAX_MENU = 64  # U


def multi_sector_reward(delta_j: Mapping[str, float], j_ref: Mapping[str, float], weights: Mapping[str, float]) -> dict[str, Any]:
    """r = - sum_s w_s * dJ_s / J_s^ref.  J_ref comes from the baseline run of the SAME scenario (dimensionless terms, INV-10).
    The weights are a policy parameter (ADR-049): non-negative and summing to 1; the sector vector is returned next to the scalar."""
    sectors = set(weights)
    if set(delta_j) != sectors or set(j_ref) != sectors or not sectors:
        raise ValueError("delta_j, j_ref and weights must cover exactly the same non-empty set of sectors")
    for name, vals in (("delta_j", delta_j), ("j_ref", j_ref), ("weights", weights)):
        if any(not math.isfinite(v) for v in vals.values()):
            raise ValueError(f"{name} must be finite")
    if any(w < 0.0 for w in weights.values()) or abs(sum(weights.values()) - 1.0) > 1e-9:
        raise ValueError("weights must be non-negative and sum to 1")
    if any(v <= 0.0 for v in j_ref.values()):
        raise ValueError("J_ref must be positive")
    comp = {s: -weights[s] * delta_j[s] / j_ref[s] for s in sorted(sectors)}
    return {"reward": sum(comp.values()), "components": comp}


def build_action_menu(levers: Mapping[str, Sequence[Any]], max_items: int = MAX_MENU) -> list[dict[str, Any]]:
    """Discretise theta into a menu (<= 64 entries, U); one entry = one bandit arm.  Levers are ordered by name so that arm
    indices are stable (CRN)."""
    menu: list[dict[str, Any]] = []
    for lever in sorted(levers):
        opts = list(levers[lever])
        if not opts:
            raise ValueError(f"lever {lever!r} has no parameter options")
        for theta in opts:
            menu.append({"index": len(menu), "lever": lever, "theta": theta})
    if len(menu) > max_items:
        raise ValueError(f"menu has {len(menu)} entries (> {max_items}, U)")
    return menu


def static_mask(menu: Sequence[Mapping[str, Any]], enabled: set[str], cooldown: set[str] = frozenset(), exhausted: set[str] = frozenset()) -> np.ndarray:
    """m_kappa(o) in {0,1}: lever present (package enabled), not cooling down, concurrency slot left."""
    return np.array([m["lever"] in enabled and m["lever"] not in cooldown and m["lever"] not in exhausted for m in menu], dtype=bool)


# ----------------------------------------------------------------------------------------------- 14.6 gated modulated cell

F_MAX, M_MIN, M_MAX, OMEGA_MAX = 0.9, 0.5, 1.5, 0.5  # all U


def sigmoid(x: Any) -> Any:
    a = np.asarray(x, dtype=float)
    return np.where(a >= 0, 1.0 / (1.0 + np.exp(-np.abs(a))), np.exp(-np.abs(a)) / (1.0 + np.exp(-np.abs(a))))


def cell_update(c_prev: Any, f: Any, i: Any, c_tilde: Any, m: float) -> Any:
    """c_k = f c_{k-1} + m (i * c~)."""
    return np.asarray(f) * np.asarray(c_prev) + m * (np.asarray(i) * np.asarray(c_tilde))


def cell_bound(f_max: float = F_MAX, m_max: float = M_MAX) -> float:
    """sup |c_k| = m_max / (1 - f_max) (= 15 for the defaults) when c_0 = 0, |i| < 1, |c~| < 1, f <= f_max < 1."""
    if not 0.0 <= f_max < 1.0 or m_max <= 0.0:
        raise ValueError("need 0 <= f_max < 1 and m_max > 0")
    return m_max / (1.0 - f_max)


def modulation_gain(zeta: Sequence[float], w_m: Sequence[float], b_m: float, m_min: float = M_MIN, m_max: float = M_MAX) -> float:
    """m_k = m_min + (m_max - m_min) sigma(w_m' zeta + b_m),  zeta = [surprise u_k, 1 - T_k, hazard level rho_k] (normalised)."""
    if not 0.0 < m_min <= m_max:
        raise ValueError("need 0 < m_min <= m_max")
    z = np.asarray(zeta, float)
    w = np.asarray(w_m, float)
    if z.shape != w.shape or not np.all(np.isfinite(z)):
        raise ValueError("zeta and w_m must be finite and of equal shape")
    return float(m_min + (m_max - m_min) * sigmoid(float(w @ z) + b_m))


def third_factor(delta: float, sigma_delta: float) -> float:
    """M_k = clip(delta_k / sigma_delta, -1, 1)  (delta_k = TD error with a critic, else r_k - running-mean reward)."""
    if not (math.isfinite(delta) and math.isfinite(sigma_delta) and sigma_delta > 0.0):
        raise ValueError("need a finite delta and sigma_delta > 0")
    return min(1.0, max(-1.0, delta / sigma_delta))


def eligibility_update(e_prev: float, pre: float, post: float, gamma_e: float) -> float:
    """e_k = gamma_e e_{k-1} + pre_k post_k  (pre = mean |h_u|, post = mean |h_v|, both in [0, 1))."""
    return gamma_e * e_prev + pre * post


def plasticity_update(omega: float, M: float, e: float, eta: float, lam_omega: float, omega_max: float = OMEGA_MAX) -> float:
    """omega_{k+1} = clip((1 - lam) omega_k + eta M_k e_k, -omega_max, omega_max); omega_max < 1."""
    if not 0.0 < omega_max < 1.0:
        raise ValueError("need 0 < omega_max < 1")
    return min(omega_max, max(-omega_max, (1.0 - lam_omega) * omega + eta * M * e))


def n_parameters(d_x: int, d_a: int, d_h: int) -> dict[str, int]:
    """Per node type: four U blocks of size d_h x (d_x + d_a + d_h) plus four biases of size d_h (32/32/32: 12 288 + 128)."""
    return {"weights": 4 * d_h * (d_x + d_a + d_h), "biases": 4 * d_h}


def stream_seed(master: int, *key: Any) -> int:
    text = "|".join(["cortex", str(int(master)), *(str(k) for k in key)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


class GatedModulatedGraphCell:
    """GNC over one node type (shared weights; equivariant under node relabelling).  Relations map name -> [(src u, dst v), ...]."""

    def __init__(
        self,
        n_nodes: int,
        relations: Mapping[str, Sequence[tuple[int, int]]],
        d_x: int,
        d_a: int,
        d_h: int,
        seed: int = 0,
        f_max: float = F_MAX,
        m_min: float = M_MIN,
        m_max: float = M_MAX,
        gamma_e: float = 0.9,
        eta: float = 0.1,
        lam_omega: float = 0.0,
        omega_max: float = OMEGA_MAX,
        modulate: bool = True,
        plastic: bool = True,
    ) -> None:
        if min(n_nodes, d_x, d_a, d_h) < 1 or not 0.0 <= f_max < 1.0 or not 0.0 < omega_max < 1.0 or not 0.0 < m_min <= m_max:
            raise ValueError("invalid sizes or bounds")
        self.n, self.d_x, self.d_a, self.d_h = int(n_nodes), int(d_x), int(d_a), int(d_h)
        self.f_max, self.m_min, self.m_max = f_max, m_min, m_max
        self.gamma_e, self.eta, self.lam_omega, self.omega_max = gamma_e, eta, lam_omega, omega_max
        self.modulate, self.plastic = bool(modulate), bool(plastic)
        self.relations = {r: sorted(set((int(u), int(v)) for u, v in edges)) for r, edges in relations.items()}
        for r, edges in self.relations.items():
            for u, v in edges:
                if not (0 <= u < self.n and 0 <= v < self.n):
                    raise ValueError(f"relation {r!r}: edge ({u}, {v}) outside [0, {self.n})")
        rng = np.random.default_rng(stream_seed(seed, "gnc-params"))
        dz = self.d_x + self.d_a + self.d_h
        sc = 1.0 / math.sqrt(dz)
        self.U = {g: rng.standard_normal((self.d_h, dz)) * sc for g in "fioc"}
        self.b = {g: np.zeros(self.d_h) for g in "fioc"}
        self.W = {r: rng.standard_normal((self.d_a, self.d_h)) * sc for r in sorted(self.relations)}
        self.w_m = rng.standard_normal(3) * 0.5
        self.b_m = 0.0
        self.reset_run()

    def reset_run(self) -> None:
        """Fast weights, traces and the cell state start from zero in EVERY run: no leakage between runs (reproducibility)."""
        self.c = np.zeros((self.n, self.d_h))
        self.h = np.zeros((self.n, self.d_h))
        self.omega = {(r, v, u): 0.0 for r, edges in self.relations.items() for u, v in edges}
        self.trace = {k: 0.0 for k in self.omega}

    def step(self, X: np.ndarray, u: float = 0.0, T: float = 1.0, rho: float = 0.0, third: float | None = None, m_override: float | None = None) -> dict[str, Any]:
        x = np.asarray(X, float)
        if x.shape != (self.n, self.d_x) or not np.all(np.isfinite(x)):
            raise ValueError("X must be a finite (n, d_x) array")
        h_prev, c_prev = self.h, self.c
        a = np.zeros((self.n, self.d_a))
        for r, edges in self.relations.items():
            by_dst: dict[int, list[int]] = {}
            for src, dst in edges:
                by_dst.setdefault(dst, []).append(src)
            for v, srcs in by_dst.items():
                acc = sum((1.0 + self.omega[(r, v, s)]) * (self.W[r] @ h_prev[s]) for s in srcs)
                a[v] += acc / len(srcs)  # relation term dropped when N_r(v) is empty (v absent from by_dst)
        z = np.concatenate([x, a, h_prev], axis=1)
        f = self.f_max * sigmoid(z @ self.U["f"].T + self.b["f"])
        i = sigmoid(z @ self.U["i"].T + self.b["i"])
        o = sigmoid(z @ self.U["o"].T + self.b["o"])
        c_tilde = np.tanh(z @ self.U["c"].T + self.b["c"])
        if m_override is not None:
            m = float(m_override)
        elif self.modulate:
            m = modulation_gain([u, 1.0 - T, rho], self.w_m, self.b_m, self.m_min, self.m_max)
        else:
            m = 1.0
        self.c = cell_update(c_prev, f, i, c_tilde, m)
        self.h = o * np.tanh(self.c)
        if self.plastic and third is not None:
            pre = np.abs(self.h).mean(axis=1)
            for key in self.omega:
                _r, v, s = key
                self.trace[key] = eligibility_update(self.trace[key], pre[s], pre[v], self.gamma_e)
                self.omega[key] = plasticity_update(self.omega[key], third, self.trace[key], self.eta, self.lam_omega, self.omega_max)
        return {"h": self.h.copy(), "c": self.c.copy(), "m": m}


# ----------------------------------------------------------------------------------------------- 14.7 ablation protocol


def normal_approx_sample_size(dz: float, alpha: float = 0.05, power: float = 0.80) -> float:
    """((z_{1-alpha/2} + z_power) / d_z)^2 -- LOWER than the exact t-test size (31.4 vs 34 for d_z = 0.5): use the exact one."""
    from scipy.stats import norm

    return ((norm.ppf(1 - alpha / 2) + norm.ppf(power)) / dz) ** 2


def paired_t_power(n: int, dz: float, alpha: float = 0.05) -> float:
    """Exact two-sided power of the paired t-test: non-central t with df = n - 1 and delta = d_z sqrt(n)."""
    from scipy.stats import nct, t

    df = n - 1
    crit = t.ppf(1 - alpha / 2, df)
    nc = dz * math.sqrt(n)
    return float(nct.sf(crit, df, nc) + nct.cdf(-crit, df, nc))


def paired_sample_size(dz: float, alpha: float = 0.05, power: float = 0.80) -> int:
    """Smallest number of (scenario, seed) pairs with exact power >= ``power``  (d_z = 0.5: 34 / 44 / 51; 0.2: 199 / 265 / 296)."""
    if not (math.isfinite(dz) and dz > 0.0 and 0.0 < alpha < 1.0 and 0.0 < power < 1.0):
        raise ValueError("need d_z > 0 and alpha, power in (0, 1)")
    n = 2
    while paired_t_power(n, dz, alpha) < power:
        n += 1
        if n > 100000:
            raise ValueError("effect size too small")
    return n


def rtf_budget(n_pairs: int, sim_hours: float, rtf: float = 10.0, workers: int = 4, efficiency: float = 0.7) -> dict[str, float]:
    """Each pair = 2 runs; run time = sim_hours / RTF; wall time = CPU time / (workers * efficiency)  (REQ-N-16)."""
    if min(n_pairs, sim_hours, rtf, workers, efficiency) <= 0:
        raise ValueError("all arguments must be positive")
    runs = 2 * int(n_pairs)
    run_h = sim_hours / rtf
    cpu = runs * run_h
    return {"runs": runs, "run_hours": run_h, "cpu_hours": cpu, "wall_hours": cpu / (workers * efficiency)}


def _finite_array(name: str, values: Sequence[float]) -> np.ndarray:
    a = np.asarray(values, dtype=float)
    if a.ndim != 1 or a.size < 2 or not np.all(np.isfinite(a)):
        raise ValueError(f"{name} must be a finite 1-D sample with at least 2 values")
    return a


def paired_differences(j_baseline: Sequence[float], j_a5: Sequence[float]) -> np.ndarray:
    """D_i = J_i^A - J_i^{A5}  (positive => A5 better).  Both arms see the same exogenous noise (CRN)."""
    a, b = _finite_array("j_baseline", j_baseline), _finite_array("j_a5", j_a5)
    if a.shape != b.shape:
        raise ValueError("paired samples must have equal length")
    return a - b


def paired_t_summary(D: Sequence[float], alpha: float = 0.05) -> dict[str, float]:
    """mean, sd, d_z = mean/sd, t, two-sided p and the (1-alpha) interval of a paired sample."""
    from scipy.stats import t

    d = _finite_array("D", D)
    n = d.size
    mean, sd = float(d.mean()), float(d.std(ddof=1))
    if sd == 0.0:
        raise ValueError("zero variance of the differences")
    tstat = mean / (sd / math.sqrt(n))
    half = float(t.ppf(1 - alpha / 2, n - 1)) * sd / math.sqrt(n)
    return {"n": n, "mean": mean, "sd": sd, "dz": mean / sd, "t": tstat, "p": float(2 * t.sf(abs(tstat), n - 1)), "ci_low": mean - half, "ci_high": mean + half}


def lower_confidence_bound(D: Sequence[float], confidence: float = 0.99) -> float:
    """One-sided lower bound of the mean difference."""
    from scipy.stats import t

    d = _finite_array("D", D)
    return float(d.mean() - t.ppf(confidence, d.size - 1) * d.std(ddof=1) / math.sqrt(d.size))


def upper_confidence_bound(D: Sequence[float], confidence: float = 0.99) -> float:
    from scipy.stats import t

    d = _finite_array("D", D)
    return float(d.mean() + t.ppf(confidence, d.size - 1) * d.std(ddof=1) / math.sqrt(d.size))


def bootstrap_percentile_ci(D: Sequence[float], B: int = 10000, level: float = 0.95, seed: int = 0) -> tuple[float, float]:
    """Percentile bootstrap interval of the mean (B = 1e4); deterministic through a named RNG stream."""
    d = _finite_array("D", D)
    rng = np.random.default_rng(stream_seed(seed, "bootstrap"))
    means = rng.choice(d, size=(int(B), d.size), replace=True).mean(axis=1)
    lo, hi = np.quantile(means, [(1 - level) / 2, 1 - (1 - level) / 2])
    return float(lo), float(hi)


def branch_conditions(
    D_vs_a0: Sequence[float],
    j_a0: Sequence[float],
    viol_diff_vs_a0: Sequence[float],
    class_of_pair: Sequence[str],
    loo_diff: Mapping[str, Sequence[float]],
    *,
    noninferiority_margin: float,
    loo_margin: float,
    delta_min: float = 0.02,
    confidence: float = 0.99,
    class_fraction: float = 0.80,
) -> dict[str, Any]:
    """Conditions (1)-(4) of the pre-registered rule for one candidate branch against A0:
    (1) LCB_99(mean D) > delta_min * mean(J^{A0})     [delta_min = 2 %, U]
    (2) UCB_99(violation-rate difference candidate - A0) <= m_ni     [non-inferiority; m_ni is U and must be given]
    (3) mean D > 0 in >= 80 % of the scenario CLASSES (Simpson)
    (4) leave-one-hazard-class-out: LCB_99(D on the held-out class) >= - loo_margin  for every held-out class  [margin U]"""
    D = _finite_array("D_vs_a0", D_vs_a0)
    classes = list(class_of_pair)
    if len(classes) != D.size:
        raise ValueError("class_of_pair must have one entry per pair")
    c1_bound = delta_min * float(np.mean(_finite_array("j_a0", j_a0)))
    lcb = lower_confidence_bound(D, confidence)
    ucb_v = upper_confidence_bound(viol_diff_vs_a0, confidence)
    per_class = {c: float(np.mean([d for d, k in zip(D, classes) if k == c])) for c in sorted(set(classes))}
    frac_pos = sum(1 for v in per_class.values() if v > 0.0) / len(per_class)
    loo = {c: lower_confidence_bound(v, confidence) for c, v in loo_diff.items()}
    out = {
        "c1": lcb > c1_bound,
        "c2": ucb_v <= noninferiority_margin,
        "c3": frac_pos >= class_fraction,
        "c4": bool(loo) and all(v >= -loo_margin for v in loo.values()),
        "details": {"lcb": lcb, "c1_bound": c1_bound, "viol_ucb": ucb_v, "class_means": per_class, "class_fraction_positive": frac_pos, "loo_lcb": loo},
    }
    out["passes"] = bool(out["c1"] and out["c2"] and out["c3"] and out["c4"])
    return out


def ablation_decision(a5: Mapping[str, Any], a2: Mapping[str, Any], D_a2_vs_a5: Sequence[float], j_a2: Sequence[float], delta_min: float = 0.02, confidence: float = 0.99) -> dict[str, Any]:
    """Keep A5 iff (1)-(4) hold AND (5) A5 beats A2 by criterion (1); else keep A2 if it passes (1)-(4); else keep A0 (ADR-022:
    remove the new neurons, keep what works).  ``a5`` / ``a2`` are ``branch_conditions`` results."""
    D52 = _finite_array("D_a2_vs_a5", D_a2_vs_a5)
    bound = delta_min * float(np.mean(_finite_array("j_a2", j_a2)))
    c5 = lower_confidence_bound(D52, confidence) > bound
    if a5["passes"] and c5:
        keep, why = "A5", "conditions (1)-(5) all hold"
    elif a2["passes"]:
        keep, why = "A2", "A5 failed (1)-(5) but A2 passes (1)-(4) against A0"
    else:
        keep, why = "A0", "no learned branch beats the LinUCB baseline under the pre-registered rule"
    return {"keep": keep, "reason": why, "c5": c5, "c5_lcb": lower_confidence_bound(D52, confidence), "c5_bound": bound}
