"""What if the committee has to learn from the same few human votes that grade the chatbot?

This is the hard case: no votes on other chatbots exist. We hide all votes of a chatbot but n and
split these n into 5 parts. The weights for each part are learned on the other 4, so no vote is used
twice ("cross-fitting"). PPI++ then estimates the win rate. We repeat this many times and compare
the spread of the estimates with the spread of the plain human average: τ = ratio of the variances.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from judgecommittee.estimators import Array
from judgecommittee.rules import RULES, Index, Training
from judgecommittee.setup import Setup

if TYPE_CHECKING:
    from judgecommittee.engine import Engine, Outcome

PARTS = 5
REPEATS = 300


def run_same_votes(engine: Engine, setup: Setup, repeats: int = REPEATS) -> Outcome:
    from judgecommittee.engine import SEED, Outcome

    data = engine.slice_of(setup)
    graded = [c for c in engine.graded(setup) if data.counted[c].sum() >= 2 * setup.n]
    if not graded:
        raise ValueError("Every graded chatbot needs at least 2n pairs. Lower n")
    rng = np.random.default_rng(SEED)
    sign = RULES[setup.voting].sign
    rows = []
    for c in graded:
        table = data.graded_votes(c).astype(np.float64)
        votes, human = table[:, :-1], table[:, -1]
        truth = human.mean()
        everything = Training(len(votes), votes.T @ votes, votes.T @ human)
        plain, committee, baseline = np.empty((3, repeats))
        weight_sum = np.zeros((2, votes.shape[1]))
        for r in range(repeats):
            drawn = rng.permutation(len(votes))[: setup.n]
            hidden = np.ones(len(votes), dtype=bool)
            hidden[drawn] = False
            part = np.arange(setup.n, dtype=np.int64) % PARTS
            weights = np.empty((2, PARTS, votes.shape[1]))
            for p in range(PARTS):
                x, y = votes[drawn[part != p]], human[drawn[part != p]]
                train = Training(len(y), x.T @ x, x.T @ y)
                weights[0, p] = engine.committee(setup, train)
                weights[1, p] = engine.baseline(setup, train, everything)
            weight_sum += weights.mean(axis=1)
            y = human[drawn]
            plain[r] = y.mean()
            committee[r] = ppi_in_parts(y, votes[drawn], votes[hidden], part, weights[0], sign)
            baseline[r] = ppi_in_parts(y, votes[drawn], votes[hidden], part, weights[1])
        error = ((plain - truth) ** 2).mean()
        rows.append(
            (
                len(votes),
                (1 + truth) / 2,
                error / ((committee - truth) ** 2).mean(),
                error / ((baseline - truth) ** 2).mean(),
                *(weight_sum / repeats),
            )
        )
    pairs, win_rate, tau, tau_baseline, w_committee, w_baseline = zip(*rows, strict=True)
    return Outcome(
        setup=setup,
        chatbots=[data.names[c] for c in graded],
        pairs=np.array(pairs),
        win_rate=np.array(win_rate),
        tau=np.array(tau),
        tau_baseline=np.array(tau_baseline),
        weights=np.array(w_committee),
        baseline_votes=np.array(w_baseline),
    )


def ppi_in_parts(
    y: Array, seen: Array, hidden: Array, part: Index, weights: Array, sign: bool = False
) -> float:
    """PPI++ where the pairs of part p are scored with weights learned without part p."""

    def score(votes: Array, w: Array) -> Array:
        s = votes @ w.T
        return np.asarray(np.sign(np.round(s, 9)) if sign else s)

    labelled = score(seen, weights)[np.arange(len(y)), part]
    unlabelled = score(hidden, weights)  # hidden pairs × parts
    gap = 0.0
    centred = labelled.copy()
    for p in range(PARTS):
        gap += (part == p).mean() * (unlabelled[:, p].mean() - labelled[part == p].mean())
        centred[part == p] -= unlabelled[:, p].mean()
    variance = unlabelled.var(axis=0).mean()
    if variance < 1e-12:
        return float(y.mean())
    covariance = ((y - y.mean()) * centred).sum() / (len(y) - 1)
    share_hidden = len(hidden) / (len(hidden) + len(y))
    return float(y.mean() + share_hidden * covariance / variance * gap)
