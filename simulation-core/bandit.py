"""MOD-CORTEX: contextual-bandit baseline (DOC-02 section 14.3).

LinUCB (Li et al. 2010): ridge regression per arm + UCB exploration bonus
    theta_a = A_a^-1 b_a,   A_a = I + sum x x^T,   b_a = sum r x
    UCB_a = theta_a . x + alpha * sqrt(x^T A_a^-1 x)
Choose arm maximizing UCB. Deterministic given seed; suitable as the
MVP-safe baseline before any neural policy (INV-* guards apply).

Legacy: ``LinUCB`` and ``run_bandit_episode`` (kept unchanged).
Section 14.3 additions (``LinearBandit`` and helpers below):
  * Thompson sampling  theta~_a ~ N(theta^_a, v^2 A_a^-1), RNG stream keyed by (master seed, cortex, arm, step);
  * arm MASK (only allowed arms compete), tie -> smallest index, ``top_n`` ranking (POLICY_TOPN);
  * Sherman-Morrison O(d^2) inverse update; discounted LinUCB  A <- g A + x x' + (1-g) lam I,  b <- g b + r x  (Russac et al. 2019);
  * ``reset`` on a CUSUM regime-change alarm (section 14.9.4);
  * common-random-numbers pseudo-regret simulation reproducing the section 14.3 table (unit-norm theta and contexts).
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Any, Sequence

import numpy as np


def _solve(A: list[list[float]], b: list[float]) -> list[float]:
    n = len(A)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-12:
            raise ValueError("singular matrix")
        M[col], M[piv] = M[piv], M[col]
        for r in range(col + 1, n):
            f = M[r][col] / M[col][col]
            for c in range(col, n + 1):
                M[r][c] -= f * M[col][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        x[i] = (M[i][n] - sum(M[i][j] * x[j] for j in range(i + 1, n))) / M[i][i]
    return x


class LinUCB:
    """Contextual bandit with ridge regression + UCB bonus."""

    def __init__(self, n_arms: int, dim: int, alpha: float = 1.0, lam: float = 1.0):
        if n_arms < 1 or dim < 1:
            raise ValueError("n_arms and dim must be positive")
        self.n_arms = n_arms
        self.dim = dim
        self.alpha = alpha
        self.lam = lam
        self.A = [
            [[lam if i == j else 0.0 for j in range(dim)] for i in range(dim)]
            for _ in range(n_arms)
        ]
        self.b = [[0.0] * dim for _ in range(n_arms)]
        self.t = 0

    def _ucb(self, arm: int, x: list[float]) -> float:
        theta = _solve([r[:] for r in self.A[arm]], self.b[arm])
        mean = sum(theta[i] * x[i] for i in range(self.dim))
        # x^T A^-1 x via solving A z = x
        z = _solve([r[:] for r in self.A[arm]], x)
        var = sum(x[i] * z[i] for i in range(self.dim))
        return mean + self.alpha * math.sqrt(max(0.0, var))

    def select(self, x: list[float]) -> int:
        if len(x) != self.dim:
            raise ValueError("context dimension mismatch")
        return max(range(self.n_arms), key=lambda a: self._ucb(a, x))

    def update(self, arm: int, x: list[float], reward: float) -> None:
        for i in range(self.dim):
            self.b[arm][i] += reward * x[i]
            for j in range(self.dim):
                self.A[arm][i][j] += x[i] * x[j]
        self.t += 1


def run_bandit_episode(
    bandit: LinUCB,
    context_fn,
    reward_fn,
    n_steps: int,
    seed: int = 0,
) -> dict[str, Any]:
    """Run a synthetic episode; context_fn(t)->x, reward_fn(arm,x)->r."""
    rng = random.Random(seed)
    rewards = []
    arms = []
    for t in range(n_steps):
        x = context_fn(t)
        # epsilon-free LinUCB; optional tiny jitter for tie-breaking
        arm = bandit.select(x)
        r = reward_fn(arm, x) + rng.gauss(0, 1e-6)
        bandit.update(arm, x, r)
        rewards.append(r)
        arms.append(arm)
    return {
        "total_reward": sum(rewards),
        "mean_reward": sum(rewards) / n_steps if n_steps else 0.0,
        "arm_counts": {a: arms.count(a) for a in range(bandit.n_arms)},
        "steps": n_steps,
        "note": "LinUCB baseline only; not a trained policy (Cortex §14.3).",
    }


# ----------------------------------------------------------------------------------------------- section 14.3 additions


def stream_seed(master: int, *key: Any) -> int:
    """64-bit seed of the RNG stream named by ``key`` (SHA-256; adding/removing an arm never shifts another arm's numbers)."""
    text = "|".join(["bandit", str(int(master)), *(str(k) for k in key)])
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


def linucb_alpha(delta: float = 0.05) -> float:
    """alpha = 1 + sqrt(ln(2/delta)/2) (= 2.358 for delta = 0.05): the theory-backed bonus; alpha = 1 is a pragmatic choice (T)."""
    if not (math.isfinite(delta) and 0.0 < delta < 1.0):
        raise ValueError("delta must be in (0, 1)")
    return 1.0 + math.sqrt(math.log(2.0 / delta) / 2.0)


class LinearBandit:
    """Per-arm ridge regression with LinUCB or Thompson scoring.  E[r | x, a] = theta_a' x.

    ``gamma_d = 1`` is the stationary baseline (Sherman-Morrison inverse update); ``gamma_d < 1`` (default 0.995 is the
    spec's U-value, NOT forced here) discounts the UPDATED arm only: A <- g A + x x' + (1-g) lam I, b <- g b + r x.
    """

    def __init__(
        self,
        n_arms: int,
        dim: int,
        policy: str = "linucb",
        alpha: float = 1.0,
        v: float = 0.5,
        lam: float = 1.0,
        gamma_d: float = 1.0,
        seed: int = 0,
        cortex: str = "cortex0",
    ) -> None:
        if int(n_arms) != n_arms or n_arms < 1 or int(dim) != dim or dim < 1:
            raise ValueError("n_arms and dim must be positive integers")
        if policy not in ("linucb", "thompson"):
            raise ValueError("policy must be 'linucb' or 'thompson'")
        if not (math.isfinite(alpha) and alpha >= 0.0 and math.isfinite(v) and v >= 0.0):
            raise ValueError("alpha and v must be finite and >= 0")
        if not (math.isfinite(lam) and lam > 0.0):
            raise ValueError("lam must be positive")
        if not (math.isfinite(gamma_d) and 0.0 < gamma_d <= 1.0):
            raise ValueError("gamma_d must be in (0, 1]")
        self.n_arms, self.dim, self.policy = int(n_arms), int(dim), policy
        self.alpha, self.v, self.lam, self.gamma_d = float(alpha), float(v), float(lam), float(gamma_d)
        self.seed, self.cortex = int(seed), str(cortex)
        self.reset()
        self.step = 0

    # -- state ---------------------------------------------------------------------------------------------------
    def reset(self, arm: int | None = None) -> None:
        """Back to the prior (A = lam I, b = 0).  Used when CUSUM reports a regime change; ``step`` is kept."""
        K, d = self.n_arms, self.dim
        if arm is None:
            self.A = np.stack([self.lam * np.eye(d)] * K)
            self.b = np.zeros((K, d))
            self.A_inv = np.stack([np.eye(d) / self.lam] * K)
            self.counts = [0] * K
        else:
            self._check_arm(arm)
            self.A[arm] = self.lam * np.eye(d)
            self.b[arm] = 0.0
            self.A_inv[arm] = np.eye(d) / self.lam
            self.counts[arm] = 0

    def _check_arm(self, arm: int) -> None:
        if int(arm) != arm or not 0 <= arm < self.n_arms:
            raise ValueError("arm out of range")

    def _check_x(self, x: Sequence[float]) -> np.ndarray:
        xv = np.asarray(x, dtype=float)
        if xv.shape != (self.dim,):
            raise ValueError("context dimension mismatch")
        if not np.all(np.isfinite(xv)):
            raise ValueError("context must be finite")
        return xv

    def _arms(self, allowed: Sequence[int] | None) -> list[int]:
        if allowed is None:
            return list(range(self.n_arms))
        arms = sorted(set(int(a) for a in allowed))
        if not arms:
            raise ValueError("no allowed arms (empty mask)")
        for a in arms:
            self._check_arm(a)
        return arms

    # -- scoring -------------------------------------------------------------------------------------------------
    def theta_hat(self, arm: int | None = None) -> np.ndarray:
        if arm is None:
            return np.einsum("kij,kj->ki", self.A_inv, self.b)
        self._check_arm(arm)
        return self.A_inv[arm] @ self.b[arm]

    def _normals(self, arm: int, step: int) -> np.ndarray:
        rng = random.Random(stream_seed(self.seed, self.cortex, arm, step))
        return np.array([rng.gauss(0.0, 1.0) for _ in range(self.dim)])

    def scores(self, x: Sequence[float], allowed: Sequence[int] | None = None, step: int | None = None) -> dict[str, Any]:
        xv = self._check_x(x)
        arms = self._arms(allowed)
        st = self.step if step is None else int(step)
        out = {"arms": arms, "mean": [], "q": [], "score": []}
        for a in arms:
            th = self.A_inv[a] @ self.b[a]
            q = float(xv @ self.A_inv[a] @ xv)
            mean = float(th @ xv)
            if self.policy == "linucb":
                score = mean + self.alpha * math.sqrt(max(0.0, q))
            else:
                chol = np.linalg.cholesky(0.5 * (self.A_inv[a] + self.A_inv[a].T))
                score = float((th + self.v * (chol @ self._normals(a, st))) @ xv)
            out["mean"].append(mean)
            out["q"].append(q)
            out["score"].append(score)
        return out

    def select(self, x: Sequence[float], allowed: Sequence[int] | None = None, step: int | None = None) -> int:
        """argmax score over the allowed arms; ties -> the smallest index."""
        sc = self.scores(x, allowed, step)
        return sc["arms"][int(np.argmax(sc["score"]))]

    def top_n(self, x: Sequence[float], n: int, allowed: Sequence[int] | None = None) -> list[int]:
        """POLICY_TOPN: arms ranked by score (descending, ties -> smaller index first), at most n."""
        sc = self.scores(x, allowed)
        order = sorted(range(len(sc["arms"])), key=lambda i: (-sc["score"][i], sc["arms"][i]))
        return [sc["arms"][i] for i in order[: max(0, int(n))]]

    # -- learning ------------------------------------------------------------------------------------------------
    def update(self, arm: int, x: Sequence[float], reward: float) -> None:
        self._check_arm(arm)
        xv = self._check_x(x)
        if not math.isfinite(reward):
            raise ValueError("reward must be finite")
        if self.gamma_d == 1.0:
            ax = self.A_inv[arm] @ xv
            self.A_inv[arm] -= np.outer(ax, ax) / (1.0 + float(xv @ ax))  # Sherman-Morrison, O(d^2)
            self.A[arm] += np.outer(xv, xv)
            self.b[arm] += reward * xv
        else:
            g = self.gamma_d
            self.A[arm] = g * self.A[arm] + np.outer(xv, xv) + (1.0 - g) * self.lam * np.eye(self.dim)
            self.b[arm] = g * self.b[arm] + reward * xv
            self.A_inv[arm] = np.linalg.inv(self.A[arm])
        self.counts[arm] += 1
        self.step += 1


# ----------------------------------------------------------------------------------------------- regret simulation (CRN)


def crn_environment(seed: int, n_arms: int = 5, dim: int = 5, horizon: int = 2000, sigma: float = 0.1, unit_norm: bool = True) -> dict[str, Any]:
    """Common random numbers: the SAME theta, contexts, reward noise and exploration draws for every algorithm.
    The section 14.3 table is reproduced with unit-norm parameters and contexts ('chuan don vi')."""
    rng = np.random.default_rng(stream_seed(seed, "crn"))
    theta = rng.standard_normal((n_arms, dim))
    ctx = rng.standard_normal((horizon, dim))
    if unit_norm:
        theta /= np.linalg.norm(theta, axis=1, keepdims=True)
        ctx /= np.linalg.norm(ctx, axis=1, keepdims=True)
    return {
        "seed": int(seed),
        "theta": theta,
        "contexts": ctx,
        "noise": rng.standard_normal((horizon, n_arms)) * sigma,
        "u": rng.random(horizon),
        "explore_arm": rng.integers(0, n_arms, horizon),
        "random_arm": rng.integers(0, n_arms, horizon),
    }


def simulate_pseudo_regret(env: dict[str, Any], algorithm: str, alpha: float = 1.0, v: float = 0.5, epsilon: float = 0.1, gamma_d: float = 1.0) -> np.ndarray:
    """Cumulative pseudo-regret  sum_t (max_a theta_a'x_t - theta_{a_t}'x_t)  of one algorithm on a CRN environment.
    algorithm: 'linucb' | 'thompson' | 'eps_greedy' (greedy on the ridge estimate, uniform arm with prob. epsilon) | 'random'."""
    if algorithm not in ("linucb", "thompson", "eps_greedy", "random"):
        raise ValueError("unknown algorithm")
    theta, ctx, noise = env["theta"], env["contexts"], env["noise"]
    K, d = theta.shape
    T = ctx.shape[0]
    policy = "thompson" if algorithm == "thompson" else "linucb"
    bandit = LinearBandit(K, d, policy=policy, alpha=alpha if algorithm == "linucb" else 0.0, v=v, gamma_d=gamma_d, seed=env["seed"])
    reg = np.empty(T)
    for t in range(T):
        x = ctx[t]
        means = theta @ x
        if algorithm == "random":
            a = int(env["random_arm"][t])
        elif algorithm == "eps_greedy":
            a = int(env["explore_arm"][t]) if env["u"][t] < epsilon else int(np.argmax(bandit.theta_hat() @ x))
        else:
            a = bandit.select(x)
        reg[t] = means.max() - means[a]
        if algorithm != "random":
            bandit.update(a, x, float(means[a] + noise[t, a]))
    return np.cumsum(reg)
