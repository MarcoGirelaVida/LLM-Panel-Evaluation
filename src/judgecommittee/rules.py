"""Voting rules: how a committee turns the votes of its members into one score.

A rule looks at training pairs, where the human vote is known, and returns **one weight per judge**.
The score of a new pair is the weighted sum of the judges' votes (+1 or -1). A rule with
`sign=True` only keeps the side of the sum, like a majority vote.

To add your own rule, write a function and put `@rule(...)` above it. The control panel then offers
it by itself:

    @rule("squared", "Weights that grow with the square of a judge's skill.")
    def squared(train: Training, members: Index, penalty: float) -> Array:
        return on(members, train, (2 * train.agreement[members] - 1) ** 2)
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array

Index = NDArray[np.int64]


@dataclass(frozen=True)
class Training:
    """What a rule may know about the training pairs. Votes are +1 or -1.

    pairs     number of training pairs
    products  for judges i and j: sum over the pairs of vote_i · vote_j
    human     for judge j: sum over the pairs of vote_j · human vote
    """

    pairs: float
    products: Array
    human: Array

    @property
    def agreement(self) -> Array:
        """For every judge, the share of pairs on which it agrees with the human."""
        return (1 + self.human / self.pairs) / 2


RuleFunction = Callable[[Training, Index, float], Array]


@dataclass(frozen=True)
class VotingRule:
    name: str
    help: str
    sign: bool
    uses_penalty: bool
    weights: RuleFunction


RULES: dict[str, VotingRule] = {}


def rule(
    name: str, help: str, sign: bool = False, uses_penalty: bool = False
) -> Callable[[RuleFunction], RuleFunction]:
    """Register a function as a voting rule."""

    def register(function: RuleFunction) -> RuleFunction:
        RULES[name] = VotingRule(name, help, sign, uses_penalty, function)
        return function

    return register


def on(members: Index, train: Training, values: Array | float) -> Array:
    """Weights for all judges: `values` for the members, 0 for everybody else."""
    weights = np.zeros(len(train.human))
    weights[members] = values
    return weights


@rule("majority", "Every member has one vote. Only the winning side counts.", sign=True)
def majority(train: Training, members: Index, penalty: float) -> Array:
    return on(members, train, 1.0)


@rule("average", "Every member has one vote. The score is the share of votes, so 30:2 counts more.")
def average(train: Training, members: Index, penalty: float) -> Array:
    return on(members, train, 1 / len(members))


@rule("log-odds", "Better judges get more weight, as if all judges made independent mistakes.")
def log_odds(train: Training, members: Index, penalty: float) -> Array:
    right = np.clip(train.agreement[members], 0.01, 0.99)
    return on(members, train, np.log(right / (1 - right)))


@rule("ridge", "Learns the best weights and takes into account who copies whom.", uses_penalty=True)
def ridge(train: Training, members: Index, penalty: float) -> Array:
    """Weights w that minimise Σ (human - votes · w)² + penalty · Σ w².

    There is no intercept: turning a pair around must flip the score and nothing else.
    """
    products = train.products[np.ix_(members, members)] + penalty * np.eye(len(members))
    return on(members, train, np.linalg.solve(products, train.human[members]))
