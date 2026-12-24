"""Third study: one judge of 2026 with two questions, against the committee of 32 judges of 2023.

Same data and same rules as the first study: to grade one chatbot, all weights are learned on pairs
in which it doesn't appear. New is one judge that read some of the pairs (the sample) and said

    vote   which answer is better, from -2 to 2
    full   which answer gives more of what the person needs, from -2 to 2

Both are "first minus second" here, like the votes of the first study.

The committee may learn from all other pairs, also from those that the new judge never read. The new
judge learns only from the sample. That is a head start for the committee.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from judgecommittee.committees import PENALTY as COMMITTEE_PENALTY
from judgecommittee.estimators import Array
from judgecommittee.votes import Votes

PENALTY = 20.0  # for the few columns of the new judge, as in the second study
COMMITTEE = "32 old judges"


@dataclass(frozen=True)
class Reading:
    """The votes of the first study, which pairs the new judge read, and what it said there."""

    votes: Votes
    sample: NDArray[np.bool_]
    columns: Mapping[str, Array]  # name -> one value per pair, 0 outside the sample


def weighted_ridge(x: Array, y: Array, weights: Array, penalty: float) -> Array:
    """Ridge weights without intercept. `weights` says how often a pair counts."""
    left = (x * weights[:, None]).T @ x + penalty * np.eye(x.shape[1])
    return np.asarray(np.linalg.solve(left, x.T @ (weights * y)))


def saving(score: Array, human: Array, weights: Array) -> float:
    """τ = 1 / (1 - ρ²) with weighted pairs."""
    w = weights / weights.sum()
    s, y = score - w @ score, human - w @ human
    spread = (w @ s**2) * (w @ y**2)
    return float(1 / (1 - (w @ (s * y)) ** 2 / spread)) if spread > 0 else 1.0


def savings(
    reading: Reading, setups: Mapping[str, Sequence[str]], chatbots: Sequence[str], weights: Array
) -> dict[str, Array]:
    """log τ per chatbot for the committee and for every setup (a list of columns).

    A setup may contain COMMITTEE: then the committee's score is one more column. It is learned
    without the graded chatbot too.
    """
    votes, sample = reading.votes, reading.sample
    scaled = {}
    for name, column in reading.columns.items():
        size = np.sqrt((column[sample] ** 2).mean())
        scaled[name] = column / size if size > 0 else column
    found: dict[str, list[float]] = {name: [] for name in (COMMITTEE, *setups)}
    for chatbot in chatbots:
        side = (votes.model_1 == chatbot).astype(float) - (votes.model_2 == chatbot)
        other = side == 0
        graded = ~other & sample & (weights > 0)
        learn = other & sample
        w = weighted_ridge(
            votes.judges[other], votes.human[other], weights[other], COMMITTEE_PENALTY
        )
        columns = {**scaled, COMMITTEE: votes.judges @ w}
        own, count = side[graded], weights[graded]
        human = votes.human[graded] * own
        found[COMMITTEE].append(np.log(saving(columns[COMMITTEE][graded] * own, human, count)))
        for name, parts in setups.items():
            x = np.column_stack([columns[p] for p in parts])
            fit = weighted_ridge(x[learn], votes.human[learn], weights[learn], PENALTY)
            found[name].append(np.log(saving(x[graded] @ fit * own, human, count)))
    return {name: np.array(v) for name, v in found.items()}
