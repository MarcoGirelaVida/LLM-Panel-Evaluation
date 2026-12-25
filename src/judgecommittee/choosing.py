"""Fourth study: the judges also choose which pairs people should vote on.

So far the pairs for the human votes were drawn by chance. But the judges know more: where all of
them agree, a person nearly always agrees too, and the vote tells us little. So we ask people more
often where the judges are unsure. To stay fair, a pair that we choose half as often counts twice.

    rate u     how often a pair is chosen, compared with the other pairs
    estimate   average of c + λ·s over all pairs, plus the average of what is missing on the chosen
               pairs, (y - c - λ·s) / u, scaled by the average rate
    variance   average(u) · average((y - c - λ·s)² / u) / n

With u = 1 this is PPI++ and gives τ = 1 / (1 - ρ²). The best rate is the typical size of the
mistake, √(p(1 - p)), where p is the chance that the person says yes.

Source: Zrnic & Candès, "Active Statistical Inference", arXiv 2403.03208. The limit for the gain is
proved in docs/AI/pilot/theory.md, Section 8.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import expit

from judgecommittee.estimators import Array, Estimate

# Every pair keeps a tenth of its chance under "all pairs alike", also where the judges feel sure.
# This protects the estimate from judges that are sure and wrong.
ALIKE = 0.1


def logistic(x: Array, yes: Array, weights: Array, penalty: float = 1e-6) -> Array:
    """Weights b so that expit(x @ b) is the chance of a yes. Newton's method, at most 50 steps."""
    b = np.zeros(x.shape[1])
    for _ in range(50):
        p = expit(x @ b)
        slope = x.T @ (weights * (yes - p)) - penalty * b
        curve = (x * (weights * p * (1 - p))[:, None]).T @ x + penalty * np.eye(len(b))
        step = np.linalg.solve(curve, slope)
        b += step
        if np.abs(step).max() < 1e-9:
            break
    return b


def rate(chance: Array, average: float) -> Array:
    """How often to choose a pair whose chance of a yes is `chance`.

    `average` is the average of √(p(1 - p)) on the pairs from which the chances were learned.
    """
    mistake = np.sqrt(chance * (1 - chance))
    return np.asarray((1 - ALIKE) * mistake / average + ALIKE)


def line(y: Array, s: Array, weights: Array) -> tuple[float, float]:
    """c and λ that make the weighted average of (y - c - λ·s)² as small as possible."""
    w = weights / weights.sum()
    s_mean, y_mean = w @ s, w @ y
    spread = w @ (s - s_mean) ** 2
    slope = (w @ ((s - s_mean) * (y - y_mean))) / spread if spread > 1e-12 else 0.0
    return float(y_mean - slope * s_mean), float(slope)


def saving(y: Array, s: Array, u: Array, weights: Array) -> float:
    """τ if pairs are chosen with rate u: the variance of people alone, drawn by chance, / ours."""
    w = weights / weights.sum()
    c, slope = line(y, s, w / u)
    ours = (w @ u) * (w @ ((y - c - slope * s) ** 2 / u))
    return float(w @ (y - w @ y) ** 2 / ours)


def best_saving(chance: Array) -> float:
    """The largest τ that any choice of pairs can reach if a pair's chance of a yes is `chance`."""
    b = chance.mean()
    return float(b * (1 - b) / np.sqrt(chance * (1 - chance)).mean() ** 2)


def limit(tau: float, win_rate: float) -> float:
    """The most that judges can be worth with a choice, if they are worth τ by chance.

    This holds if τ belongs to the best possible use of the judges' votes (docs/AI/pilot/theory.md,
    Section 8) and if there are endlessly many pairs. For a learned score such as ridge, whose τ is
    a bit too small, it is only a rough guide.
    """
    return tau**2 / (4 * win_rate * (1 - win_rate))


@dataclass(frozen=True)
class Chosen:
    """The pairs that people vote on, and the chance that each pair of the pool had."""

    drawn: Array  # 1 if a person votes on the pair, 0 if not
    chance: Array


def choose(u: Array, n: int, rng: np.random.Generator) -> Chosen:
    """Every pair is chosen or not, independently. On average n pairs are chosen."""
    chance = np.minimum(1.0, n * u / u.sum())
    return Chosen((rng.random(len(u)) < chance).astype(float), chance)


def estimate(y: Array, s: Array, u: Array, chosen: Chosen) -> Estimate:
    """The average of y, from the votes on the chosen pairs and the score on all pairs."""
    seen = chosen.drawn > 0
    y_seen, s_seen, chance = y[seen], s[seen], chosen.chance[seen]
    c, slope = line(y_seen, s_seen, 1 / (chance * u[seen]))
    missing = y_seen - c - slope * s_seen
    value = c + slope * s.mean() + (missing / chance).sum() / len(y)
    variance = ((1 - chance) * missing**2 / chance**2).sum() / len(y) ** 2
    return Estimate(float(value), float(variance))
