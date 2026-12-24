"""Second study: is it better to ask one judge more questions, or to ask more judges?

The data is MultiPref (Miranda et al., arXiv 2410.19133): two answers to the same question, and the
votes of four people. Every vote and every rating is a number in the frame "second minus first":
+1 means that the second answer is better, -1 the first, 0 a tie. Turning a pair around flips every
sign, so no intercept is needed.

    votes      pairs × people, each vote -1, 0 or +1
    features   pairs × columns, what one judge or a committee said about the pairs

The value of a judge is again τ = 1 / (1 - ρ²): what one human vote is worth with the judge's help.
Here ρ is the correlation with ONE human vote. We measure it with the average of all four votes,
which has the same covariance with the judge but less noise.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array

Integers = NDArray[np.int64]
PENALTY = 20.0  # counts like 20 extra pairs that say "every weight is zero"
FOLDS = 10


@dataclass(frozen=True)
class Pairs:
    """The pairs of the study, without what the judges said."""

    first: NDArray[np.str_]  # chatbot that wrote the first answer
    second: NDArray[np.str_]
    votes: Array  # pairs × people

    @property
    def chatbots(self) -> list[str]:
        return sorted(set(self.first) | set(self.second))


def folds_of(n: int, seed: int) -> Integers:
    """Put every pair into one of ten groups, all of the same size (up to one pair)."""
    return np.random.default_rng(seed).permutation(n) % FOLDS


def shared_part(votes: Array, weights: Array | None = None) -> float:
    """The share of one person's vote that a perfect judge could explain (0 to 1).

    It is the correlation of two people's votes: their average covariance divided by the variance of
    one vote. No judge can reach a ρ² above it, because a judge doesn't know which person will vote.
    So the highest possible τ is 1 / (1 - shared part). One person's vote explains much less of
    another person's vote, only the square of this number.
    """
    covariance = np.atleast_2d(np.cov(votes.T, aweights=weights))
    people = len(covariance)
    between = (covariance.sum() - np.trace(covariance)) / (people * (people - 1))
    return float(between / np.diag(covariance).mean())


def cross_fitted(
    features: Array, target: Array, folds: Integers, weights: Array, penalty: float = PENALTY
) -> Array:
    """One score per pair. Its ridge weights are learned only from pairs in the other nine folds.

    weights says how often a pair counts: 1 for the real data, 0, 1, 2, ... in a bootstrap sample.
    """
    scale = np.sqrt((features**2).mean(axis=0))
    x = features / np.where(scale > 0, scale, 1.0)
    member = (folds[:, None] == np.arange(FOLDS)).T * weights  # fold × pair
    squares = np.einsum("fi,ij,ik->fjk", member, x, x, optimize=True)
    products = np.einsum("fi,ij,i->fj", member, x, target, optimize=True)
    left = squares.sum(axis=0) - squares + penalty * np.eye(x.shape[1])
    right = products.sum(axis=0) - products
    coefficients = np.linalg.solve(left, right[..., None])[..., 0]  # fold × column
    return np.asarray((x * coefficients[folds]).sum(axis=1))


def _moments(a: Array, b: Array, w: Array) -> float:
    """Weighted covariance."""
    total = w.sum()
    return float((w * a * b).sum() / total - (w * a).sum() * (w * b).sum() / total**2)


def value_per_chatbot(score: Array, pairs: Pairs, weights: Array) -> Array:
    """τ for the win rate of each chatbot, on the pairs in which it plays against another one."""
    mean_vote = pairs.votes.mean(axis=1)
    found = []
    for chatbot in pairs.chatbots:
        side = (pairs.second == chatbot).astype(float) - (pairs.first == chatbot)
        plays = side != 0
        w, sign = weights[plays], side[plays]
        s = score[plays] * sign
        one_vote = np.mean([_moments(v * sign, v * sign, w) for v in pairs.votes[plays].T])
        spread = _moments(s, s, w)
        if spread <= 0:
            found.append(1.0)
            continue
        explained = _moments(s, mean_vote[plays] * sign, w) ** 2 / (spread * one_vote)
        found.append(1.0 / (1.0 - explained))
    return np.array(found)


def value(score: Array, pairs: Pairs, weights: Array) -> float:
    """One number: the geometric mean of τ over the chatbots."""
    return float(np.exp(np.log(value_per_chatbot(score, pairs, weights)).mean()))


def favourite(plain: Mapping[str, Array], target: Array, folds: Integers, w: Array) -> list[str]:
    """For each fold, the judge whose plain vote explains people best on the other folds."""
    chosen = []
    for fold in range(FOLDS):
        train = w * (folds != fold)
        fit = {}
        for name, columns in plain.items():
            x = columns[:, 0]
            size = (train * x * x).sum()
            fit[name] = (train * x * target).sum() ** 2 / size if size > 0 else 0.0
        chosen.append(max(fit, key=lambda name: fit[name]))
    return chosen


@dataclass(frozen=True)
class Answers:
    """What the judges said: for each judge its plain vote, and for some a checklist as well."""

    plain: Mapping[str, Array]  # judge -> pairs × 1
    checklist: Mapping[str, Array]  # judge -> pairs × (points and final vote)


def compare(pairs: Pairs, answers: Answers, folds: Integers, weights: Array) -> dict[str, float]:
    """τ of every setup that we compare, on one (real or bootstrap) sample."""
    target = pairs.votes.mean(axis=1)

    def fit(columns: Sequence[Array]) -> Array:
        return cross_fitted(np.column_stack(columns), target, folds, weights)

    scores: dict[str, Array] = {}
    for name, columns in answers.plain.items():
        scores[f"{name}, one question"] = fit([columns])
    for name, columns in answers.checklist.items():
        scores[f"{name}, checklist"] = fit([columns])
    asked_both = {name: answers.plain[name] for name in answers.checklist}
    best = favourite(asked_both, target, folds, weights)
    for way in ("one question", "checklist"):
        by_judge = {name: scores[f"{name}, {way}"] for name in asked_both}
        scores[f"best judge, {way}"] = np.array(
            [by_judge[best[f]][i] for i, f in enumerate(folds)], dtype=float
        )
    scores["all judges, one question"] = fit(list(answers.plain.values()))
    only_plain = [v for name, v in answers.plain.items() if name not in answers.checklist]
    scores["all judges, checklist"] = fit([*answers.checklist.values(), *only_plain])
    return {name: value(score, pairs, weights) for name, score in scores.items()}


def gains(found: Mapping[str, float], judges: Sequence[str]) -> dict[str, float]:
    """The comparisons of the plan, as logarithms: log(τ of one setup / τ of another)."""
    log = {name: float(np.log(v)) for name, v in found.items()}
    each = {
        f"checklist gain, {j}": log[f"{j}, checklist"] - log[f"{j}, one question"] for j in judges
    }
    return {
        "checklist gain": float(np.mean(list(each.values()))),
        "best judge with checklist against all judges": log["best judge, checklist"]
        - log["all judges, one question"],
        **each,
    }
