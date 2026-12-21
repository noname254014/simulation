"""MOD-CORTEX: LinUCB contextual bandit baseline (§14.3, simplified).

LinUCB (Li et al. 2010): ridge regression per arm + UCB exploration bonus
    theta_a = A_a^-1 b_a,   A_a = I + sum x x^T,   b_a = sum r x
    UCB_a = theta_a . x + alpha * sqrt(x^T A_a^-1 x)
Choose arm maximizing UCB. Deterministic given seed; suitable as the
MVP-safe baseline before any neural policy (INV-* guards apply).
"""

from __future__ import annotations

import math
import random
from typing import Any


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
