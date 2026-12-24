"""Ways to turn the votes of many judges into one score per pair.

Every rule has the same form: it looks at training pairs, where the human vote may be used, and
learns which judges to use or how to weigh them. It then scores new pairs from the judges' votes
alone. "No cheating" means that the training pairs never contain the chatbot that is being
evaluated; `evaluate.py` makes sure of that.
"""

from __future__ import annotations

from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array
from judgecommittee.votes import Votes

# A rule learns from training pairs and then scores the judge votes of new pairs.
Rule = Callable[[Votes, Array], Array]

# Chooses the members of a committee from the training pairs.
Members = Callable[[Votes], NDArray[np.int64]]

# Fixed on made-up data, before any real vote was used: every value from 1 to 1,000 gave nearly the
# same committee. A penalty of 100 acts like 100 extra pairs on which every judge is useless.
PENALTY = 100.0


def agreement(train: Votes) -> Array:
    """For every judge, the share of pairs on which it agrees with the human vote."""
    return np.asarray((train.judges == train.human[:, None]).mean(axis=0))


def best_judges(train: Votes, k: int) -> NDArray[np.int64]:
    """The k judges that agree most often with the human votes of the training pairs."""
    order = np.argsort(-agreement(train), kind="stable")
    return order[:k]


def top(k: int) -> Members:
    """Members: the k judges that did best on the training pairs."""
    return lambda train: best_judges(train, k)


def best_of_each(groups: NDArray[np.int64]) -> Members:
    """Members: from every group of similar judges, the one that did best on the training pairs."""

    def members(train: Votes) -> NDArray[np.int64]:
        order = best_judges(train, len(groups))
        first = [order[groups[order] == g][0] for g in np.unique(groups)]
        return np.sort(np.array(first))

    return members


def fixed(chosen: NDArray[np.int64]) -> Members:
    """Members: a list fixed in advance, for example judges drawn at random."""
    return lambda train: chosen


def best_single(train: Votes, judges: Array) -> Array:
    """The baseline: use only the judge that did best on the training pairs."""
    return judges[:, best_judges(train, 1)[0]]


def average_vote(members: Members) -> Rule:
    """Score = share of the members' votes (from -1, all against, to +1, all in favour)."""

    def rule(train: Votes, judges: Array) -> Array:
        return np.asarray(judges[:, members(train)].mean(axis=1))

    return rule


def majority_vote(members: Members) -> Rule:
    """Score = what most members say: +1 or -1, and 0 for a tie."""

    def rule(train: Votes, judges: Array) -> Array:
        return np.sign(judges[:, members(train)].sum(axis=1))

    return rule


def ridge_weights(human: Array, judges: Array, penalty: float) -> Array:
    """Weights w that minimise Σ (human - judges · w)² + penalty · Σ w².

    There is no intercept: turning a pair around must flip the score and nothing else.
    """
    size = judges.shape[1]
    return np.linalg.solve(judges.T @ judges + penalty * np.eye(size), judges.T @ human)


def ridge(members: Members | None = None, penalty: float = PENALTY) -> Rule:
    """Weights learned with ridge regression. With all judges, this is the primary committee."""

    def rule(train: Votes, judges: Array) -> Array:
        chosen = np.arange(judges.shape[1]) if members is None else members(train)
        return judges[:, chosen] @ ridge_weights(train.human, train.judges[:, chosen], penalty)

    return rule
