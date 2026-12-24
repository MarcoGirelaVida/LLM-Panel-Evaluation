"""Second study, before any real vote is used: does the comparison work in made-up worlds?

    python scripts/check_more_questions.py

World "useful": the six points of the checklist tell more than the judge's vote.
World "useless": all six ratings are the judge's overall impression again, with a little noise.
"""

from __future__ import annotations

import itertools
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.stats import norm

from judgecommittee.estimators import Array
from judgecommittee.more_questions import Answers, Pairs, compare, folds_of, gains, shared_part

PAIRS, DATASETS, DRAWS = 600, 100, 100
JUDGES = ["judge 0", "judge 1", "judge 2"]
LEVEL = 0.975  # two comparisons, so that both together are wrong in at most 5% of the cases


def five_answers(x: Array) -> Array:
    return np.clip(np.round(1.2 * x / np.sqrt((x**2).mean())), -2, 2)


def made_up(n: int, rng: np.random.Generator, useful: bool) -> tuple[Pairs, Answers]:
    """Six chatbots, four people, three judges with a checklist and one without."""
    matches = list(itertools.combinations("abcdef", 2))
    names = np.array([matches[i % len(matches)] for i in range(n)])
    strength = dict(zip("abcdef", np.linspace(-0.5, 0.5, 6), strict=True))
    gap = np.array([strength[b] - strength[a] for a, b in names])
    points = 0.6 * gap[:, None] + 0.7 * rng.normal(size=(n, 1)) + 0.7 * rng.normal(size=(n, 6))
    taste = points @ np.array([0.9, 0.6, 0.5, 0.3, 0.1, 0.0])
    truth = 0.85 * taste / taste.std() + 0.5 * rng.normal(size=n)
    opinion = 0.53 * truth[:, None] / truth.std() + 0.85 * rng.normal(size=(n, 4))
    votes = np.where(opinion > 0.33, 1.0, np.where(opinion < -0.33, -1.0, 0.0))
    slip = 0.6 * rng.normal(size=(n, 6))  # mistakes that all judges share
    plain, checklist = {}, {}
    tastes = [[5, 6, 5, 5, 5, 5], [7, 3, 4, 6, 5, 3], [8, 6, 3, 3, 3, 3]]
    for name, judge_taste in zip(JUDGES, tastes, strict=True):
        seen = points + slip + 0.7 * rng.normal(size=(n, 6))
        overall = seen @ np.array(judge_taste)
        overall /= overall.std()
        first, again = (five_answers(overall + 0.35 * rng.normal(size=n)) for _ in range(2))
        rated = seen if useful else overall[:, None] + 0.6 * rng.normal(size=(n, 6))
        if not useful:  # no noise in the single vote, so asking again adds nothing either
            first = again = five_answers(overall)
        plain[name] = first[:, None]
        checklist[name] = np.column_stack([*(five_answers(r) for r in rated.T), again])
    other = (points + slip + 0.9 * rng.normal(size=(n, 6))).sum(axis=1)
    plain["other judge"] = np.sign(other)[:, None]
    return Pairs(names[:, 0], names[:, 1], votes), Answers(plain, checklist)


def one_dataset(task: tuple[bool, int]) -> list[float]:
    useful, seed = task
    rng = np.random.default_rng([24, 12, seed])
    pairs, answers = made_up(PAIRS, rng, useful)
    folds = folds_of(PAIRS, seed)

    def two_gains(weights: Array) -> list[float]:
        return list(gains(compare(pairs, answers, folds, weights), JUDGES).values())[:2]

    estimate = two_gains(np.ones(PAIRS))
    even = np.full(PAIRS, 1 / PAIRS)
    draws = [two_gains(rng.multinomial(PAIRS, even).astype(float)) for _ in range(DRAWS)]
    return [*estimate, *np.std(draws, axis=0, ddof=1), shared_part(pairs.votes)]


def main() -> None:
    z = float(norm.ppf(0.5 + LEVEL / 2))
    result = {}
    with ProcessPoolExecutor(4) as pool:
        for useful in (True, False):
            tasks = [(useful, seed) for seed in range(DATASETS)]
            table = np.array(list(pool.map(one_dataset, tasks, chunksize=5)))
            estimate, spread = table[:, :2], table[:, 2:4]
            inside = np.abs(estimate - estimate.mean(axis=0)) < z * spread
            result["useful checklist" if useful else "useless checklist"] = {
                "people share": round(float(table[:, 4].mean()), 3),
                "mean gain": np.exp(estimate.mean(axis=0)).round(4).tolist(),
                "spread over datasets": estimate.std(axis=0, ddof=1).round(4).tolist(),
                "spread by bootstrap": spread.mean(axis=0).round(4).tolist(),
                "interval holds the mean gain": inside.mean(axis=0).round(3).tolist(),
                "called better": (estimate > z * spread).mean(axis=0).round(3).tolist(),
                "called worse": (estimate < -z * spread).mean(axis=0).round(3).tolist(),
            }
    path = Path(__file__).parents[1] / "results" / "more_questions" / "method_check.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
