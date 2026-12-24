"""What-if maths: how much could a committee save, if judges and people were different?

Imagine k judges that are all equally good and equally alike. Then their average vote explains

    R² = k · ρ² / (1 + (k - 1) · r)

of the human votes, where ρ is the correlation of one judge with a human vote and r the correlation
between two judges. With endless judges this grows only to ρ² / r. People limit it too: the next
person may see a pair differently. If two people agree on a share A of the pairs, nobody can explain
more than 2A - 1 of a single vote. Both formulas assume that half of the answers win ("balanced"
votes). See docs/AI/pilot/theory.md for the short proofs.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from judgecommittee.engine import Engine
from judgecommittee.estimators import Array
from judgecommittee.setup import Setup


def explained(agreement: float, alike: float, judges: float) -> float:
    """R² of the average vote of `judges` judges. `judges` may be infinite."""
    rho2 = (2 * agreement - 1) ** 2
    if np.isinf(judges):
        return rho2 / alike if alike > 0 else np.inf
    return judges * rho2 / (1 + (judges - 1) * alike)


def ceiling(human_agreement: float) -> float:
    """The largest share of a single human vote that anybody can explain."""
    return max(2 * human_agreement - 1, 0.0)


def with_more_votes(r2: float, human_agreement: float, votes_per_pair: int) -> float:
    """R² if the truth of every pair is the average of several human votes instead of one.

    Averaging removes the noise of the single voter from what has to be explained:
    Var(average of h votes) / Var(one vote) = C + (1 - C) / h, with C the ceiling.
    """
    c = ceiling(human_agreement)
    return r2 / (c + (1 - c) / votes_per_pair)


def saving(r2: float) -> float | None:
    """τ = 1 / (1 - R²), or None if the assumptions contradict each other (R² ≥ 1)."""
    return None if r2 >= 1 else 1 / (1 - r2)


# A yes/no judge that agrees with people on fewer pairs than this (but at least half) can't double
# the data, whatever the chatbot's win rate. About 82.8%. Proof in docs/AI/pilot/theory.md.
AGREEMENT_FOR_TWICE = 2 * (2**0.5 - 1)


def best_yes_no(agreement: float, win_rate: float) -> float:
    """The largest ρ² of a yes/no judge that agrees with people on this share of the pairs.

    Needs an agreement of at least max(win_rate, 1 - win_rate). The best case is a judge whose
    mistakes all go in the same direction, so there are only two cases to compare.
    """
    wrong, options = 1 - agreement, []
    for b in (win_rate, 1 - win_rate):  # all mistakes are missed wins, or all are missed losses
        options.append((1 - b) * (b - wrong) / (b * (1 - b + wrong)))
    return max(options)


def saving_from_agreement(agreement: float, win_rate: float, judge_win_rate: float) -> float:
    """τ of a yes/no judge, from three shares that papers often print.

    agreement       how often the judge and the people agree
    win_rate        how often the chatbot wins according to people
    judge_win_rate  how often it wins according to the judge
    """
    a, b = 2 * win_rate - 1, 2 * judge_win_rate - 1
    rho = (2 * agreement - 1 - a * b) / ((1 - a**2) * (1 - b**2)) ** 0.5
    return float(1 / (1 - rho**2))


def what_if(
    agreement: float, alike: float, judges: int, human_agreement: float, votes_per_pair: int = 1
) -> dict[str, Any]:
    """Everything the 'What if' page shows for one position of the sliders."""
    top = ceiling(human_agreement)

    def tau(r2: float) -> float | None:
        return saving(with_more_votes(min(r2, top), human_agreement, votes_per_pair))

    now, limit = explained(agreement, alike, judges), explained(agreement, alike, np.inf)
    counts = sorted({1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 32, 40, 50, 64, 80, 100, judges})
    return {
        "tau": tau(now),
        "limit": tau(limit),
        "ceiling": tau(top),
        "explained": min(now, top),
        "possible": bool(now <= top + 1e-9),
        "curve": [{"x": k, "y": tau(explained(agreement, alike, k))} for k in counts],
        "needed_likeness": (2 * agreement - 1) ** 2 / 0.5,
        "effective_judges": judges / (1 + (judges - 1) * alike),
    }


def what_if_map(
    judges: float, human_agreement: float, votes_per_pair: int, steps: int = 41
) -> dict[str, Any]:
    """τ for every combination of judge agreement (x) and likeness (y), for the map.

    `lines` holds the agreement at which the map reaches a level of τ, for every likeness. `edge` is
    where the judges would explain as much as another person could. Right of it is impossible:
    judges that all agree with people must also agree with each other.
    """
    x, y = np.linspace(0.5, 0.95, steps), np.linspace(0, 1, steps)
    top = ceiling(human_agreement)
    whole = top + (1 - top) / votes_per_pair

    def skill_for(r2: float) -> list[float]:
        """The agreement that one judge needs, solved from `explained`."""
        return [float(0.5 + 0.5 * np.sqrt(r2 * (1 + (judges - 1) * r) / judges)) for r in y]

    needed = {level: (1 - 1 / level) * whole for level in (1.25, 1.5, 2.0)}
    values = [
        [
            saving(
                with_more_votes(min(explained(a, r, judges), top), human_agreement, votes_per_pair)
            )
            for a in x.tolist()
        ]
        for r in y.tolist()
    ]
    return {
        "x": x.tolist(),
        "y": y.tolist(),
        "tau": values,
        "lines": [
            {"level": level, "x": skill_for(r2)} for level, r2 in needed.items() if r2 <= top + 1e-9
        ],
        "edge": skill_for(top),
    }


def inside_correlations(engine: Engine, setup: Setup) -> tuple[Array, Array]:
    """Correlations of the votes *inside* the pairs of one chatbot, averaged over graded chatbots.

    Returns (voter with voter, voter with human). Inside one chatbot matters because the win rate
    itself is what we estimate: knowing that GPT-4 usually wins does not help to grade GPT-4.
    """
    setup = replace(setup, extras=())
    data, graded = engine.slice_of(setup), engine.graded(setup)
    size = len(engine.voters) + 1
    total = np.zeros((size, size))
    for c in graded:
        total += np.corrcoef(data.graded_votes(c).T)
    total /= len(graded)
    return total[:-1, :-1], total[:-1, -1]


def typical(engine: Engine, setup: Setup, judges: Sequence[int]) -> dict[str, float]:
    """Average skill and likeness of some judges, as positions on the what-if map."""
    between, human = inside_correlations(engine, setup)
    chosen = np.asarray(judges)
    square = between[np.ix_(chosen, chosen)]
    k = len(chosen)
    alike = (square.sum() - k) / (k * (k - 1)) if k > 1 else 1.0
    return {"agreement": float((1 + human[chosen].mean()) / 2), "alike": float(alike), "judges": k}
