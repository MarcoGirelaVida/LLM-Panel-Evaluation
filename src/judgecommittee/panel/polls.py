"""Made-up polls for the start page: what happens if we ask n people again and again?

Every poll draws n pairs of one chatbot and looks at the real human votes on them. The truth is the
average of all its human votes. So the page can show the two things that matter without a formula:
how far a poll of people lands from the truth, and how much closer it gets with the judges' help.
"""

from __future__ import annotations

from typing import Any

import numpy as np

from judgecommittee.engine import Engine
from judgecommittee.estimators import Array
from judgecommittee.rules import RULES
from judgecommittee.setup import Setup

SEED = 7  # the same polls for every committee, so that only the committee makes a difference


def polls(y: Array, s: Array, people: int, tries: int) -> tuple[Array, Array]:
    """Estimated win rates of `tries` polls: from the people alone, and with the judges' help.

    y  human votes of one chatbot (1 = wins, 0 = loses), s  the judges' scores for the same pairs.

    helped = mean(y) + λ · (mean of s on all pairs - mean of s on the pairs of the poll). This is
    PPI++ (see `estimators.ppi_plus_plus`) for a judge that has seen very many pairs. λ comes from
    the votes of the poll itself. Pairs are drawn with replacement, as if the chatbot had endlessly
    many of them, so the variances differ by the factor τ.
    """
    drawn = np.random.default_rng(SEED).integers(0, len(y), (tries, people))
    y_n, s_n = y[drawn], s[drawn]
    alone, seen = y_n.mean(axis=1), s_n.mean(axis=1)
    together = ((y_n - alone[:, None]) * (s_n - seen[:, None])).sum(axis=1) / (people - 1)
    spread = s.var()
    trust = together / spread if spread > 0 else np.zeros(tries)
    return alone, alone + trust * (s.mean() - seen)


def poll_chatbot(
    engine: Engine, setup: Setup, chatbot: str, people: int, tries: int = 2000, show: int = 200
) -> dict[str, Any]:
    """Everything the start page draws about one chatbot and one committee."""
    if not 2 <= people <= 1000:
        raise ValueError("ask between 2 and 1,000 people")
    if setup.learn_from == "same votes":
        raise ValueError("the start page only shows committees that learned from other chatbots")
    outcome, data = engine.run(setup), engine.slice_of(setup)
    if chatbot not in outcome.chatbots:
        raise ValueError(f"{chatbot} has too few pairs")
    m = outcome.chatbots.index(chatbot)
    votes = data.graded_votes(data.names.index(chatbot)).astype(np.float64)
    human, score = (1 + votes[:, -1]) / 2, votes[:, :-1] @ outcome.weights[m]
    side = np.sign(np.round(score, 9))
    if RULES[setup.voting].sign:
        score = side
    alone, helped = polls(human, score, people, tries)
    truth = float(human.mean())
    return {
        "chatbot": chatbot,
        "people": people,
        "truth": truth,
        "judges_say": float((1 + side).mean() / 2) if side.any() else None,  # their own win rate
        "alone": alone[:show],
        "helped": helped[:show],
        # 9 of 10 polls land this close to the truth
        "alone_within": float(np.quantile(np.abs(alone - truth), 0.9)),
        "helped_within": float(np.quantile(np.abs(helped - truth), 0.9)),
        "worth": float(outcome.tau[m]),
        "worth_average": outcome.committee["value"],
    }
