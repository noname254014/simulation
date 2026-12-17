"""Learned surrogates and world models (DOC-02 section 14.10; research bridge, status Watch).

Rule: a surrogate NEVER replaces the simulator at the acceptance step; Cortex proposals are verified by a simulator dry run at
the shield (chi_5, chi_6) when feasible.  This module holds the model-independent machinery:

* admission gate (``admit_surrogate``): relative L2 error on *held-out scenarios* <= eps_s (U: 5 %), conformal coverage inside
  the Beta band (14.8.3), conservation / INV-08 / INV-09 residuals inside tolerance, measured speed-up >= 10x (U).  Every
  required check that is not supplied counts as ``missing`` (fail-closed), never as passed;
* the four protection layers: (1) conformal half-width of the surrogate residual added as an extra bias source delta_psi,
  (2) OOD / ensemble-CV router that falls back to the simulator, (3) conservative flux update and projection on the linear
  constraint manifold (no clipping), (4) measured speed-up and break-even number of calls;
* reduced-order models with exact identities for testing: POD (Eckart-Young), exact DMD (Tu et al. 2014) and EDMD (Koopman);
* the JEPA-family world model is only a *secondary objective*: admitted iff the pre-registered ablation (14.7) keeps it.

MeshGraphNets / FNO / DeepONet training is out of scope of the core (no data, no accelerator); only their admission contract is.
"""

from __future__ import annotations

import hashlib
import itertools
import math
from typing import Any, Callable, Mapping, Sequence

import numpy as np

import conformal

EPS_S = 0.05  # U: relative L2 admission error
MIN_SPEEDUP = 10.0  # U: measured speed-up
OOD_LEVEL = 0.99  # U: chi-square level of the Mahalanobis gate (same as shield.ood_check)

FAMILIES: dict[str, dict[str, str]] = {  # 14.10 table (status: Watch; labels T/U)
    "mesh_graph_net": {"use": "flow / distribution on road, power and water graphs", "source": "Pfaff et al. 2021", "label": "T/U"},
    "neural_operator": {"use": "2D flood depth field (T2)", "source": "Li et al. 2021; Lu et al. 2021", "label": "T/U"},
    "reduced_order": {"use": "many-query optimisation, MPC (POD / DMD / Koopman)", "source": "T", "label": "T"},
    "world_model_jepa": {"use": "secondary objective of the 14.2 encoder", "source": "EV-017 (V-JEPA 2)", "label": "Watch"},
}


# =============================================================================================================
# metrics and held-out scenarios
# =============================================================================================================
def relative_l2(pred: Sequence[float], truth: Sequence[float]) -> float:
    """||pred - truth||_2 / ||truth||_2 (flattened); a zero reference is an error, not 0 or inf."""
    p, t = np.asarray(pred, float).ravel(), np.asarray(truth, float).ravel()
    if p.shape != t.shape or p.size == 0:
        raise ValueError("pred and truth must have the same non-zero size")
    if not (np.all(np.isfinite(p)) and np.all(np.isfinite(t))):
        raise ValueError("inputs must be finite")
    ref = float(np.linalg.norm(t))
    if ref == 0.0:
        raise ValueError("relative L2 error is undefined for a zero reference")
    return float(np.linalg.norm(p - t)) / ref


def scenario_errors(pred_by_scenario: Mapping[str, Sequence[float]], truth_by_scenario: Mapping[str, Sequence[float]]) -> dict[str, Any]:
    """Per-scenario relative L2 error plus the pooled error (all scenarios stacked) and the worst scenario."""
    if set(pred_by_scenario) != set(truth_by_scenario) or not pred_by_scenario:
        raise ValueError("predictions and truths must cover the same non-empty set of scenarios")
    per = {k: relative_l2(pred_by_scenario[k], truth_by_scenario[k]) for k in sorted(pred_by_scenario)}
    pooled = relative_l2(np.concatenate([np.asarray(pred_by_scenario[k], float).ravel() for k in sorted(per)]),
                         np.concatenate([np.asarray(truth_by_scenario[k], float).ravel() for k in sorted(per)]))
    worst = max(per, key=lambda k: (per[k], k))
    return {"per_scenario": per, "pooled": pooled, "max": per[worst], "worst": worst, "mean": float(np.mean(list(per.values())))}


def heldout_scenario_split(scenario_ids: Sequence[str], fraction: float = 0.2, seed: int = 0) -> dict[str, list[str]]:
    """Whole scenarios are held out (never time steps of a training scenario).  Deterministic: scenarios are ordered by
    SHA-256('surrogate|seed|id') and the first ceil(fraction n) (at least 1, at most n-1) go to the test set (U: new stream prefix)."""
    ids = list(dict.fromkeys(str(s) for s in scenario_ids))
    if len(ids) < 2 or not 0.0 < fraction < 1.0:
        raise ValueError("need at least 2 scenarios and 0 < fraction < 1")
    ordered = sorted(ids, key=lambda s: hashlib.sha256(f"surrogate|{int(seed)}|{s}".encode()).hexdigest())
    k = min(len(ids) - 1, max(1, math.ceil(fraction * len(ids))))
    return {"test": sorted(ordered[:k]), "train": sorted(ordered[k:])}


def measured_speedup(t_sim_s: float, t_surrogate_s: float, *, t_train_s: float = 0.0) -> dict[str, float]:
    """Per-call speed-up t_sim / t_sur (the gate quantity) and the break-even number of calls t_train / (t_sim - t_sur)
    after which training pays for itself (inf if the surrogate is not faster)."""
    if not (t_sim_s > 0 and t_surrogate_s > 0 and t_train_s >= 0 and all(math.isfinite(v) for v in (t_sim_s, t_surrogate_s, t_train_s))):
        raise ValueError("times must be finite, t_sim > 0, t_surrogate > 0, t_train >= 0")
    gain = t_sim_s - t_surrogate_s
    return {"speedup": t_sim_s / t_surrogate_s, "break_even_calls": (t_train_s / gain) if gain > 0 else math.inf}


# =============================================================================================================
# admission
# =============================================================================================================
def _check(status: str, value: Any = None, limit: Any = None, **extra: Any) -> dict[str, Any]:
    return {"status": status, "value": value, "limit": limit, **extra}


def admit_surrogate(*, family: str, l2_errors: Mapping[str, float] | None = None, eps_s: float = EPS_S, statistic: str = "max",
                    coverage: Mapping[str, Any] | None = None, conservation_r: Sequence[float] | None = None,
                    field_r: Sequence[float] | None = None, t_sim_s: float | None = None, t_surrogate_s: float | None = None,
                    min_speedup: float = MIN_SPEEDUP) -> dict[str, Any]:
    """Admission of a learned surrogate / ROM (14.10 table).  Checks (all required):

    l2          ``statistic`` ("max" = worst held-out scenario, default; "mean") of the relative L2 errors <= eps_s
                (the pooled error of ``scenario_errors`` is passed as the single entry {"pooled": value});
    coverage    conformal coverage gate (c_hat, n, m, alpha[, z]) of 14.8.3 passes;
    conservation  every normalised conservation residual r <= 1 (INV-01/08/15/16 as applicable);
    fields      INV-08 / INV-09 normalised residuals of the surrogate output used as input r <= 1;
    speedup     t_sim / t_surrogate >= min_speedup.
    A check whose data are not supplied is ``missing`` and blocks admission.  The JEPA family is not admitted here: see
    ``world_model_admission`` (ablation 14.7)."""
    if family not in FAMILIES:
        raise ValueError(f"unknown family {family!r}; expected one of {sorted(FAMILIES)}")
    if family == "world_model_jepa":
        raise ValueError("world models are admitted by the ablation of 14.7: use world_model_admission")
    if statistic not in ("max", "mean"):
        raise ValueError("statistic must be 'max' or 'mean' (for the pooled error pass {'pooled': value})")
    if not 0.0 < eps_s < 1.0 or min_speedup <= 0:
        raise ValueError("need 0 < eps_s < 1 and min_speedup > 0")
    checks: dict[str, dict[str, Any]] = {}
    if not l2_errors:
        checks["l2"] = _check("missing", limit=eps_s)
    else:
        vals = [float(v) for v in l2_errors.values()]
        if any(not math.isfinite(v) or v < 0 for v in vals):
            raise ValueError("L2 errors must be finite and >= 0")
        stat = max(vals) if statistic == "max" else float(np.mean(vals))
        checks["l2"] = _check("pass" if stat <= eps_s else "fail", stat, eps_s, statistic=statistic, n_scenarios=len(vals))
    if coverage is None:
        checks["coverage"] = _check("missing")
    else:
        gate = conformal.coverage_gate(coverage["c_hat"], coverage["n"], coverage["m"], coverage["alpha"], coverage.get("z", 2.0))
        checks["coverage"] = _check("pass" if gate["passed"] else "fail", coverage["c_hat"], gate["lower_limit"], gate_status=gate["status"])
    for name, rs in (("conservation", conservation_r), ("fields", field_r)):
        if not rs:
            checks[name] = _check("missing", limit=1.0)
        else:
            worst = max(float(r) if math.isfinite(float(r)) else math.inf for r in rs)
            checks[name] = _check("pass" if worst <= 1.0 else "fail", worst, 1.0)
    if t_sim_s is None or t_surrogate_s is None:
        checks["speedup"] = _check("missing", limit=min_speedup)
    else:
        sp = measured_speedup(t_sim_s, t_surrogate_s)["speedup"]
        checks["speedup"] = _check("pass" if sp >= min_speedup else "fail", sp, min_speedup)
    failed = sorted(k for k, c in checks.items() if c["status"] != "pass")
    return {"admitted": not failed, "family": family, "checks": checks, "failed": failed, "label": "U", "program_status": "Watch",
            "replaces_simulator_at_acceptance": False}


def world_model_admission(ablation: Mapping[str, Any], variant: str) -> dict[str, Any]:
    """JEPA-family world model = secondary objective of the 14.2 encoder: admitted only if the pre-registered ablation
    (``cortex.ablation_decision``) keeps the variant that uses it; otherwise it is removed (ADR-022: keep what works).
    Never a hard dependency of the core (AP-10)."""
    keep = ablation.get("keep")
    if keep is None:
        raise ValueError("ablation result needs a 'keep' entry")
    ok = keep == variant
    return {"admitted": ok, "variant": variant, "kept": keep, "required": False, "program_status": "Watch",
            "reason": "improves decision quality in the pre-registered ablation" if ok else "not kept by the ablation rule"}


# =============================================================================================================
# the four protection layers
# =============================================================================================================
def surrogate_bias_halfwidth(residuals: Sequence[float], alpha: float = 0.1) -> dict[str, Any]:
    """Layer 1: split-conformal half-width of the surrogate residual |y_sim - y_surrogate| (14.8) - the extra bias source
    delta_psi that is added to the simulator's own delta (12.6).  Too few calibration points => q = +inf (flag), never clipped."""
    fit = conformal.fit_conformal([abs(float(r)) for r in residuals], alpha)
    return {"q_psi": fit["q_hat"], "infinite": fit["infinite"], "n": fit["n_calibration"], "alpha": alpha}


def combine_halfwidths(q_sim: float, q_psi: float, mode: str = "quadrature") -> float:
    """Total half-width of two independent bias sources: sqrt(q_sim^2 + q_psi^2) ('quadrature', default, assumes independence,
    U) or q_sim + q_psi ('sum', conservative).  inf stays inf."""
    if q_sim < 0 or q_psi < 0:
        raise ValueError("half-widths must be >= 0")
    if mode == "quadrature":
        return math.hypot(q_sim, q_psi)
    if mode == "sum":
        return q_sim + q_psi
    raise ValueError("mode must be 'quadrature' or 'sum'")


class SurrogateRouter:
    """Layer 2: OOD / ensemble-CV gate.  Outside the training domain, for a non-admitted model, or at an acceptance step the
    simulator is called.  The domain is the Gaussian (mean, cov) of the training inputs with the chi-square(d) ``level`` ball."""

    def __init__(self, mean: Sequence[float], cov: Sequence[Sequence[float]], *, level: float = OOD_LEVEL,
                 cv_max: float | None = None, admitted: bool = True) -> None:
        self.mean = [float(v) for v in mean]
        self.cov = [[float(v) for v in row] for row in cov]
        self.threshold = conformal.chi2_quantile(level, len(self.mean))
        self.level, self.cv_max, self.admitted = level, cv_max, bool(admitted)

    def route(self, x: Sequence[float], *, ensemble: Sequence[float] | None = None, acceptance_step: bool = False) -> dict[str, Any]:
        d2 = conformal.mahalanobis_d2(x, self.mean, self.cov)
        # fewer than 5 members: the CV component is absent (14.9), not zero and not an error
        cv = conformal.ensemble_cv(ensemble) if ensemble is not None and len(ensemble) >= 5 else None
        if acceptance_step:
            reason = "acceptance_step"
        elif not self.admitted:
            reason = "not_admitted"
        elif d2 > self.threshold:
            reason = "ood"
        elif self.cv_max is not None and cv is not None and cv > self.cv_max:
            reason = "high_ensemble_cv"
        else:
            reason = "in_domain"
        return {"use": "surrogate" if reason == "in_domain" else "simulator", "reason": reason, "d2": d2,
                "threshold": self.threshold, "cv": cv}


def conservative_flux_update(u: Sequence[float], flux: Sequence[float], dt: float, dx: float) -> dict[str, Any]:
    """Layer 3a: cell averages updated in flux form  u_i <- u_i - dt/dx (F_{i+1/2} - F_{i-1/2})  with ONE flux per interface
    (len(flux) = n + 1, boundary fluxes included).  The sum telescopes: sum(u) dx changes by exactly -dt (F_n - F_0), whatever the
    surrogate predicted for the interior fluxes."""
    uv, fv = np.asarray(u, float), np.asarray(flux, float)
    if fv.size != uv.size + 1 or dt <= 0 or dx <= 0:
        raise ValueError("need len(flux) = len(u) + 1, dt > 0, dx > 0")
    new = uv - dt / dx * (fv[1:] - fv[:-1])
    residual = (new.sum() - uv.sum()) * dx + dt * (fv[-1] - fv[0])
    return {"u": new, "conservation_residual": float(residual), "boundary_exchange": float(-dt * (fv[-1] - fv[0]))}


def project_onto_constraints(x: Sequence[float], A: Sequence[Sequence[float]], b: Sequence[float],
                             weights: Sequence[float] | None = None, bounds: tuple[float, float] | None = None) -> dict[str, Any]:
    """Layer 3b: weighted least-norm projection onto {x : A x = b}:  x' = x - W^-1 A' (A W^-1 A')^+ (A x - b).
    The projection can leave an admissible range; that is REPORTED (``out_of_bounds``), never clipped."""
    xv, Am, bv = np.asarray(x, float), np.atleast_2d(np.asarray(A, float)), np.asarray(b, float).ravel()
    if Am.shape != (bv.size, xv.size):
        raise ValueError("A must be (len(b), len(x))")
    w = np.ones_like(xv) if weights is None else np.asarray(weights, float)
    if w.shape != xv.shape or np.any(w <= 0):
        raise ValueError("weights must be positive and match x")
    winv = 1.0 / w
    gram = (Am * winv) @ Am.T
    corr = (winv[:, None] * Am.T) @ (np.linalg.pinv(gram) @ (Am @ xv - bv))
    out = xv - corr
    before, after = float(np.max(np.abs(Am @ xv - bv))), float(np.max(np.abs(Am @ out - bv)))
    oob: list[int] = []
    if bounds is not None:
        oob = [int(i) for i in np.flatnonzero((out < bounds[0]) | (out > bounds[1]))]
    return {"x": out, "residual_before": before, "residual_after": after, "out_of_bounds": oob}


def verify_with_dry_run(surrogate_kpi: Sequence[float], dry_run: Callable[[], Sequence[float]] | None, *,
                        eps_s: float = EPS_S) -> dict[str, Any]:
    """A Cortex proposal scored by a surrogate is checked by a simulator dry run when one is feasible: the simulator's KPI is
    authoritative.  No dry run => ``unverified`` (the shield lists chi_5/chi_6 as not evaluated; the proposal is not silently good)."""
    if dry_run is None:
        return {"verdict": "unverified", "authoritative": None, "surrogate": list(map(float, surrogate_kpi))}
    sim = [float(v) for v in dry_run()]
    err = relative_l2(surrogate_kpi, sim)
    return {"verdict": "confirmed" if err <= eps_s else "surrogate_disagrees", "authoritative": sim, "rel_l2": err}


# =============================================================================================================
# reduced-order models
# =============================================================================================================
def _snapshots(x: Sequence[Sequence[float]]) -> np.ndarray:
    a = np.asarray(x, float)
    if a.ndim != 2 or min(a.shape) < 1 or not np.all(np.isfinite(a)):
        raise ValueError("snapshots must be a finite 2-D array (n_state x n_snapshots)")
    return a


class PODModel:
    """Proper orthogonal decomposition via the thin SVD of the (optionally mean-centred) snapshot matrix.  ``rank`` is the
    smallest r with cumulative energy >= ``energy`` unless given.  Eckart-Young: ||X_c - Phi Phi' X_c||_F^2 = sum_{i>r} sigma_i^2."""

    def __init__(self, snapshots: Sequence[Sequence[float]], *, energy: float = 0.9999, rank: int | None = None, center: bool = True) -> None:
        x = _snapshots(snapshots)
        self.mean = x.mean(axis=1) if center else np.zeros(x.shape[0])
        xc = x - self.mean[:, None]
        u, s, _vt = np.linalg.svd(xc, full_matrices=False)
        total = float(np.sum(s**2))
        self.singular_values = s
        self.energy_curve = np.cumsum(s**2) / total if total > 0 else np.ones_like(s)
        if rank is None:
            if not 0.0 < energy <= 1.0:
                raise ValueError("energy must lie in (0, 1]")
            rank = int(np.searchsorted(self.energy_curve, energy - 1e-15) + 1)
        if not 1 <= rank <= s.size:
            raise ValueError("rank out of range")
        self.rank = int(rank)
        self.basis = u[:, : self.rank]
        self._xc = xc

    def project(self, x: Sequence[float]) -> np.ndarray:
        return self.basis.T @ (np.asarray(x, float) - self.mean)

    def reconstruct(self, a: Sequence[float]) -> np.ndarray:
        return self.mean + self.basis @ np.asarray(a, float)

    def snapshot_error(self) -> float:
        """Frobenius norm of the truncation error on the training snapshots = sqrt(sum_{i>r} sigma_i^2)."""
        return float(np.sqrt(np.sum(self.singular_values[self.rank:] ** 2)))


def dmd(snapshots: Sequence[Sequence[float]], *, rank: int | None = None, tol: float = 1e-10, dt: float | None = None) -> dict[str, Any]:
    """Exact DMD (Tu et al. 2014) of x_{k+1} = A x_k from a snapshot sequence (n_state x n_snapshots): with X = [x_0..x_{m-2}],
    X' = [x_1..x_{m-1}] = U S V*, A~ = U* X' V S^-1, A~ W = W Lambda, modes Phi = X' V S^-1 W.  The default rank drops singular
    values below tol * sigma_1.  ``dt`` adds the continuous-time eigenvalues ln(lambda)/dt."""
    x = _snapshots(snapshots)
    if x.shape[1] < 2:
        raise ValueError("need at least 2 snapshots")
    x1, x2 = x[:, :-1], x[:, 1:]
    u, s, vh = np.linalg.svd(x1, full_matrices=False)
    r = int(np.sum(s > tol * s[0])) if rank is None else int(rank)
    if not 1 <= r <= s.size:
        raise ValueError("rank out of range")
    u, s, v = u[:, :r], s[:r], vh[:r].conj().T
    atilde = u.conj().T @ x2 @ v @ np.diag(1.0 / s)
    lam, w = np.linalg.eig(atilde)
    modes = x2 @ v @ np.diag(1.0 / s) @ w
    out = {"eigenvalues": lam, "modes": modes, "rank": r, "atilde": atilde, "singular_values": s,
           "spectral_radius": float(np.max(np.abs(lam)))}
    if dt is not None:
        if dt <= 0:
            raise ValueError("dt must be positive")
        out["continuous_eigenvalues"] = np.log(lam.astype(complex)) / dt
    return out


def dmd_predict(model: Mapping[str, Any], x0: Sequence[float], steps: int) -> np.ndarray:
    """x_k = Re(Phi Lambda^k b), b = Phi^+ x_0, k = 0..steps (columns)."""
    if steps < 0:
        raise ValueError("steps must be >= 0")
    phi, lam = model["modes"], model["eigenvalues"]
    b = np.linalg.lstsq(phi, np.asarray(x0, complex), rcond=None)[0]
    cols = [(phi @ (lam**k * b)).real for k in range(steps + 1)]
    return np.stack(cols, axis=1)


def poly_dictionary(degree: int) -> Callable[[np.ndarray], np.ndarray]:
    """Monomials of total degree 1..degree of the state (rows of the input, one snapshot per column); the first d features are
    the state itself, so ``edmd_predict`` can read the state back."""
    if degree < 1:
        raise ValueError("degree must be >= 1")

    def psi(x: np.ndarray) -> np.ndarray:
        x = np.atleast_2d(np.asarray(x, float))
        feats = []
        for deg in range(1, degree + 1):
            for idx in itertools.combinations_with_replacement(range(x.shape[0]), deg):
                feats.append(np.prod(x[list(idx)], axis=0))
        return np.stack(feats, axis=0)

    return psi


def edmd(snapshots: Sequence[Sequence[float]], dictionary: Callable[[np.ndarray], np.ndarray], *, rcond: float = 1e-12) -> dict[str, Any]:
    """Extended DMD (finite-dimensional Koopman approximation): K = Psi(X') Psi(X)^+, i.e. Psi(x_{k+1}) ~ K Psi(x_k).  If the
    dictionary spans a Koopman-invariant subspace the fit is exact and the eigenvalues of K are Koopman eigenvalues."""
    x = _snapshots(snapshots)
    if x.shape[1] < 2:
        raise ValueError("need at least 2 snapshots")
    px, pxp = dictionary(x[:, :-1]), dictionary(x[:, 1:])
    k = pxp @ np.linalg.pinv(px, rcond=rcond)
    resid = float(np.linalg.norm(k @ px - pxp) / max(np.linalg.norm(pxp), 1e-300))
    return {"K": k, "eigenvalues": np.linalg.eigvals(k), "dictionary": dictionary, "fit_residual": resid, "n_state": x.shape[0]}


def edmd_predict(model: Mapping[str, Any], x0: Sequence[float], steps: int) -> np.ndarray:
    """State trajectory (columns k = 0..steps) from Psi_k = K^k Psi(x_0); the state is the first n_state features."""
    if steps < 0:
        raise ValueError("steps must be >= 0")
    psi = model["dictionary"](np.asarray(x0, float).reshape(-1, 1))[:, 0]
    out = []
    for _ in range(steps + 1):
        out.append(psi[: model["n_state"]].copy())
        psi = model["K"] @ psi
    return np.stack(out, axis=1)
