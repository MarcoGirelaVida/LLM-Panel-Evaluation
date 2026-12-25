"""Sixth study: judges give a head start, on top of making every vote worth more.

So far we never trusted the judges: every estimate was corrected completely with human votes, and
the judges only made these votes count more (τ). But we can also ask how wrong the judges usually
are about a whole chatbot, and look at the other chatbots to find out.

    judges' guess     average chance p that people prefer the chatbot, over all its pairs
    correction        average of (vote - p) over the pairs with a human vote
    head start        judges' guess + trust · correction,   trust = A / (A + noise / votes)

A is the usual size (squared) of the judges' mistake about a whole chatbot, learned from the other
chatbots. With a huge A we trust only the votes, and this is PPI again. With a small A a few votes
hardly move the judges' guess.

This is the empirical Bayes estimate for many averages (Fay & Herriot 1979), and close to
"Prediction-Powered Adaptive Shrinkage" (Li & Ignatiadis, arXiv 2502.14166). The price: it is only
as good as the assumption that the next chatbot is like the others.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray
from scipy.special import expit

from judgecommittee.choosing import logistic
from judgecommittee.committees import PENALTY
from judgecommittee.estimators import Array
from judgecommittee.modern_judge import weighted_ridge
from judgecommittee.votes import Votes

SMALLEST = 0.01**2  # we never believe that the judges are wrong by less than one point


def chances(votes: Votes, chatbot: str) -> tuple[Votes, Array]:
    """The chatbot's pairs, and the chance of a win that the committee sees in each of them.

    The committee learns from the pairs without this chatbot.
    """
    train, own = votes.without(chatbot), votes.seen_from(chatbot)
    ones = np.ones(len(train))
    w = weighted_ridge(train.judges, train.human, ones, PENALTY)
    slope = logistic((train.judges @ w)[:, None], (train.human > 0).astype(float), ones)
    return own, expit(slope[0] * (own.judges @ w))


def usual_mistake(misses: Sequence[Array]) -> float:
    """A: the average squared mistake about a whole chatbot, without the noise of single votes.

    `misses` holds (vote - chance) for all pairs of every other chatbot.
    """
    squared = [m.mean() ** 2 - m.var(ddof=1) / len(m) for m in misses]
    return max(float(np.mean(squared)), SMALLEST)


def learned_mistake(votes: Votes, chatbot: str, chatbots: Sequence[str]) -> float:
    """A for grading `chatbot`. No pair of this chatbot is used, not even against the others."""
    others = votes.without(chatbot)
    misses = []
    for other in chatbots:
        if other != chatbot:
            own, p = chances(others, other)
            misses.append((own.human > 0) - p)
    return usual_mistake(misses)


@dataclass(frozen=True)
class Guess:
    value: float
    variance: float


def four_guesses(
    yes: Array, p: Array, drawn: NDArray[np.int64], mistake: float
) -> Mapping[str, Guess]:
    """Four estimates of the win rate. `drawn` holds the row numbers of the pairs with a vote."""
    n, pool = len(drawn), float(p.var(ddof=1) / len(p))
    judges = Guess(float(p.mean()), mistake + pool)
    if n < 2:
        return {"judges alone": judges, "head start": judges}
    y, miss = yes[drawn], yes[drawn] - p[drawn]
    noise = float(miss.var(ddof=1) / n)
    trust = mistake / (mistake + noise)
    return {
        "people alone": Guess(float(y.mean()), float(y.var(ddof=1) / n)),
        "committee": Guess(float(p.mean() + miss.mean()), noise + pool),
        "judges alone": judges,
        "head start": Guess(float(p.mean() + trust * miss.mean()), trust * noise + pool),
    }
