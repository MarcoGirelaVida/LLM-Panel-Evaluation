"""Estimate a win rate from a few human votes, with and without the help of a judge.

A person looks at two chatbot answers and picks the better one. The win rate of a chatbot is the
share of its pairs that people prefer. People are expensive, so we only have their vote for n pairs.
A judge is cheap, so we have its score for every pair.

Letters used in the whole project
    y      human vote for one pair: 1 if the person prefers the chatbot's answer, 0 if not
    s      the judge's score for the same pair (one judge's vote, or the score of a committee)
    n      number of pairs that have a human vote
    ρ      correlation between y and s, pair by pair
    τ      saving factor: variance of the human-only estimate / variance of the PPI++ estimate.
           τ = 2 means that every human vote counts double.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.stats import norm

Array = NDArray[np.float64]


@dataclass(frozen=True)
class Estimate:
    """An estimated win rate and the estimated variance of that estimate."""

    value: float
    variance: float

    def interval(self, level: float = 0.95) -> tuple[float, float]:
        """Normal confidence interval: value ± z · standard error."""
        half_width = float(norm.ppf(0.5 + level / 2)) * self.variance**0.5
        return self.value - half_width, self.value + half_width


def human_only(y: Array) -> Estimate:
    """The baseline: the average of the n human votes."""
    return Estimate(float(y.mean()), float(y.var(ddof=1) / len(y)))


def tuned_weight(y: Array, s: Array, s_unlabelled: Array) -> float:
    """How much PPI++ should trust the judge: the λ that makes the estimate least variable.

    λ = Cov(y, s) / ((1 + n/N) · Var(s)), with N the number of pairs that only the judge has seen.
    With a very large N this is the slope of the regression of y on s. A useless judge gets λ ≈ 0.
    Source: Angelopoulos, Duchi & Zrnic, "PPI++", arXiv 2311.01453, Example 6.1.
    """
    variance_s = float(np.concatenate([s, s_unlabelled]).var(ddof=1))
    if variance_s == 0.0:  # the judge gives every pair the same score, so it says nothing
        return 0.0
    covariance = float(np.cov(y, s, ddof=1)[0, 1])
    return covariance / ((1 + len(s) / len(s_unlabelled)) * variance_s)


def ppi_plus_plus(y: Array, s: Array, s_unlabelled: Array) -> Estimate:
    """PPI++: the human average, corrected by what the judge sees on all the other pairs.

    value    = mean(y) + λ · (mean of s on the unlabelled pairs - mean of s on the labelled pairs)
    variance = Var(y - λ·s) / n + λ² · Var(s) / N
    """
    lam = tuned_weight(y, s, s_unlabelled)
    value = y.mean() + lam * (s_unlabelled.mean() - s.mean())
    variance = (y - lam * s).var(ddof=1) / len(y) + lam**2 * s_unlabelled.var(ddof=1) / len(
        s_unlabelled
    )
    return Estimate(float(value), float(variance))


def saving_factor(y: Array, s: Array) -> float:
    """τ = 1 / (1 - ρ²): what the score s is worth when the judge has seen very many pairs.

    ρ² is the share of the variation in human votes that the score explains.
    Source: Dorner, Nastl & Hardt, ICLR 2025, arXiv 2410.13341.
    """
    if y.std() == 0.0 or s.std() == 0.0:
        return 1.0
    rho = float(np.corrcoef(y, s)[0, 1])
    return 1.0 / (1.0 - rho**2)


def resampled_saving_factor(
    y: Array, scores: Array, n: int, repeats: int, rng: np.random.Generator
) -> Array:
    """τ measured by an experiment: hide all votes but n, estimate, repeat, compare the spread.

    y        all human votes of one chatbot. Their average is the truth we try to recover.
    scores   pairs × judges (or committees); every column gets its own saving factor.

    All columns are tried on the same random draws, so their saving factors can be compared.
    """
    total = len(y)
    human = np.empty(repeats)
    assisted = np.empty((repeats, scores.shape[1]))
    score_sums = scores.sum(axis=0)
    score_variance = scores.var(axis=0, ddof=1)
    share_unlabelled = 1 - n / total  # equals 1 / (1 + n/N)
    for r in range(repeats):
        drawn = rng.choice(total, size=n, replace=False)
        y_n, s_n = y[drawn], scores[drawn]
        s_mean = s_n.mean(axis=0)
        s_mean_unlabelled = (score_sums - n * s_mean) / (total - n)
        covariance = (y_n - y_n.mean()) @ (s_n - s_mean) / (n - 1)
        lam = np.divide(
            share_unlabelled * covariance,
            score_variance,
            out=np.zeros_like(covariance),
            where=score_variance > 0,
        )
        human[r] = y_n.mean()
        assisted[r] = human[r] + lam * (s_mean_unlabelled - s_mean)
    truth = y.mean()
    return np.asarray(((human - truth) ** 2).mean() / ((assisted - truth) ** 2).mean(axis=0))
