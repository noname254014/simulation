"""MOD-OPT: calibration - validation procedure with a protected hold-out (DOC-02 section 12.6 CALIBRATE, TST-VAL-06).

procedure CALIBRATE(Theta, theta0, A, A_holdout, budget)
  require V1 and V2 passed                      -> ``verification_passed`` (never tune to hide code defects)
  1. SCREEN    Morris(r >= 20); keep mu*_i >= 0.05 max_j mu*_j; freeze the others at theta0
  2. IDENTIFY  profile L along theta_i +- delta_i; change in L < 2 SE(L) => non-identifiable => freeze
  3. FIT       Nelder-Mead or SPSA on L(theta) with common random numbers, m seeds per evaluation
  4. VALIDATE  evaluate the acceptance criteria on A_holdout ONCE (``HoldoutLedger``); nothing flows back into theta
  5. pass -> freeze, write the manifest (hash, ids of A and A_holdout); fail -> diagnose the residual map, NO retuning
  6. a hold-out consumed twice for one parameter lineage is burned: a new hold-out is required

The loss callable is ``loss(theta, seed_sequence) -> float``; every theta is evaluated with the SAME m spawned seeds (CRN), so
differences between thetas are not drowned in seed noise.  Posterior-predictive check (TST-VAL-06): p_B = P(T(y_rep) >= T(y_obs)).
"""

from __future__ import annotations

import hashlib
import json
import math
from typing import Any, Callable, Sequence

import numpy as np
from scipy import optimize as sopt

import optimize as proj_opt
import uq


class HoldoutBurnedError(RuntimeError):
    """The hold-out was already consumed for this parameter lineage (or is burned): a new hold-out is required."""


class HoldoutLedger:
    """Counts how often each hold-out has been used by each parameter lineage; the second use burns it."""

    def __init__(self) -> None:
        self._uses: dict[tuple[str, str], int] = {}
        self._burned: set[tuple[str, str]] = set()

    def consume(self, lineage: str, holdout_id: str) -> int:
        key = (str(lineage), str(holdout_id))
        if key in self._burned or self._uses.get(key, 0) >= 1:
            self._burned.add(key)
            raise HoldoutBurnedError(f"hold-out {holdout_id!r} is burned for lineage {lineage!r}: a new hold-out is required")
        self._uses[key] = 1
        return 1

    def is_burned(self, lineage: str, holdout_id: str) -> bool:
        return (str(lineage), str(holdout_id)) in self._burned

    def uses(self, lineage: str, holdout_id: str) -> int:
        return self._uses.get((str(lineage), str(holdout_id)), 0)


# --------------------------------------------------------------------------- splits
def spatial_holdout_split(ids: Sequence[Any], fraction: float = 0.20, seed: int = 0) -> dict[str, list[Any]]:
    """Hold-out links: >= 20 % of the ids (U, 11.3), chosen with an explicit seed; calibration set A and hold-out A' are disjoint."""
    items = list(ids)
    if len(set(items)) != len(items):
        raise ValueError("ids must be unique")
    if not (0.20 <= fraction < 1.0):
        raise ValueError("hold-out fraction must be in [0.20, 1)")
    n_hold = max(1, math.ceil(fraction * len(items)))
    if n_hold >= len(items):
        raise ValueError("too few ids for a hold-out split")
    perm = np.random.default_rng(seed).permutation(len(items))
    hold = sorted(int(i) for i in perm[:n_hold])
    keep = sorted(int(i) for i in perm[n_hold:])
    return {"calibration": [items[i] for i in keep], "holdout": [items[i] for i in hold]}


def temporal_holdout_split(days: Sequence[Any], holdout_days: Sequence[Any]) -> dict[str, list[Any]]:
    """Split by time: whole days are either calibration or hold-out (never interleaved)."""
    d, h = list(days), set(holdout_days)
    if not h <= set(d):
        raise ValueError("hold-out days must be among the available days")
    if not h or len(h) == len(d):
        raise ValueError("both parts must be non-empty")
    return {"calibration": [x for x in d if x not in h], "holdout": [x for x in d if x in h]}


# --------------------------------------------------------------------------- identifiability by profile
def profile_identifiability(
    loss_with_se: Callable[[np.ndarray], tuple[float, float]], theta: Sequence[float], i: int, delta: float
) -> dict[str, Any]:
    """Change of L along theta_i +- delta (others fixed) against 2 SE(L): smaller change => practically non-identifiable => freeze.

    ``loss_with_se(theta) -> (mean over m CRN seeds, standard error)``; the change is max(|L+ - L0|, |L- - L0|) and SE(L) the largest
    of the three standard errors.
    """
    th = np.asarray(theta, dtype=float)
    if not (0 <= i < th.size) or not (delta > 0.0 and math.isfinite(delta)):
        raise ValueError("need a valid index and delta > 0")
    up, dn = th.copy(), th.copy()
    up[i] += delta
    dn[i] -= delta
    (l0, s0), (lp, sp), (lm, sm) = loss_with_se(th), loss_with_se(up), loss_with_se(dn)
    change = max(abs(lp - l0), abs(lm - l0))
    se = max(s0, sp, sm)
    return {"index": i, "delta": delta, "L0": l0, "L_plus": lp, "L_minus": lm, "change": change, "se": se, "identifiable": bool(change >= 2.0 * se and change > 0.0)}


# --------------------------------------------------------------------------- CALIBRATE
def _canonical_hash(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def calibrate(
    loss: Callable[[np.ndarray, np.random.SeedSequence], float],
    theta0: Sequence[float],
    bounds: Sequence[tuple[float, float]],
    names: Sequence[str],
    *,
    holdout_criteria: Callable[[np.ndarray], dict[str, Any]],
    ledger: HoldoutLedger,
    lineage: str,
    holdout_id: str,
    calibration_id: str,
    verification_passed: bool,
    master_seed: int = 0,
    m_seeds: int = 5,
    morris_r: int = 20,
    morris_p: int = 4,
    screen_frac: float = 0.05,
    delta_frac: float = 0.10,
    fit: str = "nelder-mead",
    max_evals: int = 400,
) -> dict[str, Any]:
    """Run steps 1-6 above.  ``holdout_criteria(theta*) -> {"passed": bool, ...}`` is called at most once per (lineage, hold-out)."""
    if not verification_passed:
        raise RuntimeError("V1 and V2 (TST-MMS, TST-CONV) must pass before calibrating: never tune to hide code defects")
    th0 = np.asarray(theta0, dtype=float)
    k = th0.size
    lo = np.array([b[0] for b in bounds], dtype=float)
    hi = np.array([b[1] for b in bounds], dtype=float)
    if k < 1 or len(bounds) != k or len(names) != k or np.any(lo >= hi) or np.any(th0 < lo) or np.any(th0 > hi):
        raise ValueError("theta0, bounds and names must have the same length; lo < hi and theta0 inside the box")
    if morris_r < 20:
        raise ValueError("screening needs Morris r >= 20")
    if m_seeds < 2 or max_evals < 10 or fit not in ("nelder-mead", "spsa"):
        raise ValueError("need m_seeds >= 2, max_evals >= 10 and fit in {nelder-mead, spsa}")
    seeds = np.random.SeedSequence(int(master_seed)).spawn(m_seeds)  # CRN: the same seeds for every theta
    evals = {"n": 0}

    def loss_with_se(theta: np.ndarray) -> tuple[float, float]:
        evals["n"] += 1
        v = np.array([float(loss(np.asarray(theta, dtype=float), s)) for s in seeds])
        if not np.all(np.isfinite(v)):
            raise ValueError("the loss returned a non-finite value")
        return float(v.mean()), float(v.std(ddof=1) / math.sqrt(m_seeds))

    span = hi - lo
    to_theta = lambda u: lo + np.asarray(u, dtype=float) * span  # noqa: E731

    # 1. SCREEN
    mo = uq.morris(lambda u: loss_with_se(to_theta(u))[0], k, r=morris_r, p=morris_p, seed=int(master_seed))
    keep = uq.morris_screen(mo["mu_star"], screen_frac)
    frozen = {names[i]: float(th0[i]) for i in range(k) if i not in keep}
    # 2. IDENTIFY
    profiles = []
    for i in list(keep):
        pr = profile_identifiability(loss_with_se, th0, i, delta_frac * span[i])
        profiles.append(pr)
        if not pr["identifiable"]:
            keep.remove(i)
            frozen[names[i]] = float(th0[i])
    free = sorted(keep)
    # 3. FIT (CRN, m seeds per evaluation); frozen parameters stay at theta0
    theta = th0.copy()
    if free:
        def obj(x: Sequence[float]) -> float:
            t = th0.copy()
            t[free] = np.clip(np.asarray(x, dtype=float), lo[free], hi[free])
            return loss_with_se(t)[0]

        x0 = th0[free]
        if fit == "nelder-mead":
            res = sopt.minimize(obj, x0, method="Nelder-Mead", bounds=[(lo[i], hi[i]) for i in free], options={"maxfev": max_evals, "xatol": 1e-8, "fatol": 1e-12})
            best = np.clip(res.x, lo[free], hi[free])
        else:
            sp = proj_opt.spsa_calibrate(obj, x0.tolist(), iterations=max(1, max_evals // 2), bounds=[(lo[i], hi[i]) for i in free], seed=int(master_seed), track_iterates=True)
            best = np.asarray(sp["x_best"], dtype=float)
        theta[free] = best
    l_fit, se_fit = loss_with_se(theta)
    # 4. VALIDATE: once, on the hold-out; the result is never fed back
    ledger.consume(lineage, holdout_id)
    verdict = dict(holdout_criteria(theta.copy()))
    passed = bool(verdict.get("passed", False))
    out: dict[str, Any] = {
        "theta": theta, "names": list(names), "free": [names[i] for i in free], "frozen": frozen, "loss": l_fit, "loss_se": se_fit,
        "screen": {"mu_star": mo["mu_star"], "kept_after_screen": [names[i] for i in uq.morris_screen(mo["mu_star"], screen_frac)], "runs": mo["runs"]},
        "profiles": profiles, "holdout": verdict, "passed": passed, "evaluations": evals["n"] * m_seeds, "retune_allowed": False,
    }
    # 5. pass -> manifest; fail -> diagnose (no retuning on the hold-out)
    if passed:
        body = {"theta": {names[i]: float(theta[i]) for i in range(k)}, "frozen": frozen, "A": calibration_id, "A_holdout": holdout_id, "lineage": lineage, "master_seed": int(master_seed)}
        out["status"] = "frozen"
        out["manifest"] = {**body, "hash": _canonical_hash(body)}
    else:
        out["status"] = "needs_diagnosis"
        out["next_step"] = "diagnose the residual map (link, time of day, class) -> structural issue; do NOT retune on the hold-out"
    return out


# --------------------------------------------------------------------------- posterior predictive and total uncertainty
def posterior_predictive_pvalue(T_obs: float, T_rep: Sequence[float]) -> dict[str, Any]:
    """p_B = P(T(y_rep) >= T(y_obs)); warn if p_B < 0.05 or > 0.95 (TST-VAL-06)."""
    rep = np.asarray(T_rep, dtype=float)
    if rep.ndim != 1 or rep.size < 20 or not np.all(np.isfinite(rep)) or not math.isfinite(T_obs):
        raise ValueError("need a finite observed statistic and >= 20 finite replicated statistics")
    p = float(np.mean(rep >= T_obs))
    return {"p_B": p, "warn": bool(p < 0.05 or p > 0.95), "n_rep": int(rep.size)}


def total_prediction_sigma(sigma_seed: float, sigma_param: float, sigma_delta: float, sigma_obs: float) -> float:
    """sigma_tot^2 ~ sigma_seed^2 + sigma_param^2 + sigma_delta^2 + sigma_obs^2 (independent sources, U)."""
    parts = (sigma_seed, sigma_param, sigma_delta, sigma_obs)
    if any(p < 0.0 or not math.isfinite(p) for p in parts):
        raise ValueError("standard deviations must be finite and >= 0")
    return math.sqrt(sum(p * p for p in parts))
