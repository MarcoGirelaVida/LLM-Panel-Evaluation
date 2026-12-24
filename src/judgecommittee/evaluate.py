"""The main comparison: does a committee save more human votes than the best single judge?

For every chatbot we
    1. learn the committee, and pick the best single judge, on pairs of the *other* chatbots;
    2. score the chatbot's own pairs;
    3. compute the saving factor τ of each score.
The result is the average gain over chatbots: the geometric mean of τ_committee / τ_best.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.committees import PENALTY, Rule
from judgecommittee.estimators import Array, saving_factor
from judgecommittee.votes import Votes


def scores_without_cheating(
    votes: Votes, model: str, rules: Mapping[str, Rule]
) -> tuple[Array, Array]:
    """Human votes (0 or 1) and the score of every rule for the pairs of one chatbot.

    The rules only learn from pairs in which the chatbot does not take part.
    """
    train = votes.without(model)
    own = votes.seen_from(model)
    scores = np.column_stack([rule(train, own.judges) for rule in rules.values()])
    return (own.human + 1) / 2, scores


def saving_factors(votes: Votes, models: Sequence[str], rules: Mapping[str, Rule]) -> pd.DataFrame:
    """Table of saving factors: one row per chatbot, one column per rule."""
    table = {}
    for model in models:
        y, scores = scores_without_cheating(votes, model, rules)
        table[model] = [saving_factor(y, scores[:, j]) for j in range(scores.shape[1])]
    return pd.DataFrame.from_dict(table, orient="index", columns=list(rules))


def average_gain(factors: pd.DataFrame, rule: str, baseline: str) -> float:
    """Geometric mean over chatbots of τ_rule / τ_baseline. Above 1 the rule saves more votes."""
    return float(np.exp((np.log(factors[rule]) - np.log(factors[baseline])).mean()))


def bootstrap_weights(
    query: NDArray[np.int64], draws: int, rng: np.random.Generator
) -> NDArray[np.int64]:
    """For every bootstrap sample, how often each pair is in it (draws × pairs).

    We draw as many questions as there are, with replacement. Pairs that share a question are drawn
    together, because their votes are not independent.
    """
    questions, number = np.unique(query, return_inverse=True)
    share = np.full(len(questions), 1 / len(questions))
    return rng.multinomial(len(questions), share, size=draws)[:, number]


@dataclass(frozen=True)
class Gain:
    """A gain τ_committee / τ_best with its 95% confidence interval."""

    value: float
    low: float
    high: float

    @property
    def committee_is_better(self) -> bool:
        """The preregistered decision: the whole interval lies above 1."""
        return self.low > 1.0


def with_interval(gain: float, bootstrap_gains: Array) -> Gain:
    """The estimated gain with its 95% bootstrap interval, computed on the log scale.

    interval = estimate ± 1.96 · (standard deviation of the bootstrap gains)

    Why not simply take the middle 95% of the bootstrap gains? A bootstrap sample contains fewer
    different pairs than the data, so the committee learns worse weights in it, and the bootstrap
    gains are too low on average. On made-up data that interval missed the truth far too often
    (`scripts/check_method.py`). The spread of the bootstrap gains is still right, if a bit wide.
    """
    middle, spread = np.log(gain), np.log(bootstrap_gains).std(ddof=1)
    return Gain(gain, float(np.exp(middle - 1.96 * spread)), float(np.exp(middle + 1.96 * spread)))


class MainComparison:
    """The gain of the ridge committee over the best single judge, computed fast.

    `saving_factors` computes the same number pair by pair, and a test checks that both agree. This
    version is about 20 times faster, which the bootstrap needs. It uses that both rules only
    depend on a few sums per chatbot:
        products   Σ vote_i · vote_j over the chatbot's pairs, for all judges and the human
        wins       Σ vote_i over the chatbot's pairs, seen from the chatbot
    The sums over the pairs of all *other* chatbots are the total minus the chatbot's own sums.
    """

    def __init__(self, votes: Votes, models: Sequence[str], penalty: float = PENALTY) -> None:
        self.penalty = penalty
        everyone = votes.models()
        self.evaluated = np.array([everyone.index(m) for m in models])
        table = np.column_stack([votes.judges, votes.human])  # the human is the last column
        self.pairs, self.table, self.side = [], [], []
        for model in everyone:
            own = np.flatnonzero((votes.model_1 == model) | (votes.model_2 == model))
            self.pairs.append(own)
            self.table.append(table[own])
            self.side.append(np.where(votes.model_1[own] == model, 1.0, -1.0))

    def gain(self, weights: NDArray[np.int64] | None = None) -> float:
        """Geometric mean over chatbots of τ_ridge / τ_best, for one (bootstrap) sample.

        `weights` says how often every pair counts. Without it, every pair counts once.
        """
        size = self.table[0].shape[1]
        products = np.empty((len(self.table), size, size))
        wins = np.empty((len(self.table), size))
        count = np.empty(len(self.table))
        for m, (own, table, side) in enumerate(zip(self.pairs, self.table, self.side, strict=True)):
            w = np.ones(len(own)) if weights is None else weights[own].astype(float)
            products[m] = table.T @ (table * w[:, None])
            wins[m] = (w * side) @ table
            count[m] = w.sum()

        total = products.sum(axis=0) / 2  # every pair belongs to two chatbots
        own_products, own_wins = products[self.evaluated], wins[self.evaluated]
        own_count = count[self.evaluated]
        others = total - own_products
        judges = size - 1

        # Best single judge: the most agreements with the human on the other chatbots' pairs.
        best = np.zeros((len(self.evaluated), judges))
        best[np.arange(len(best)), np.argmax(others[:, :judges, judges], axis=1)] = 1.0

        # Ridge committee, learned on the other chatbots' pairs.
        left = others[:, :judges, :judges] + self.penalty * np.eye(judges)
        ridge = np.linalg.solve(left, others[:, :judges, judges, None])[:, :, 0]

        unexplained = []
        for w in (ridge, best):
            mean_human = own_wins[:, judges] / own_count
            mean_score = np.einsum("mj,mj->m", w, own_wins[:, :judges]) / own_count
            product = np.einsum("mj,mj->m", w, own_products[:, :judges, judges]) / own_count
            square = np.einsum("mi,mij,mj->m", w, own_products[:, :judges, :judges], w) / own_count
            covariance = product - mean_human * mean_score
            unexplained.append(1 - covariance**2 / ((1 - mean_human**2) * (square - mean_score**2)))
        return float(np.exp((np.log(unexplained[1]) - np.log(unexplained[0])).mean()))
