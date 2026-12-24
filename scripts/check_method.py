"""Step 1 of the plan: check the method on made-up votes, where the right answer is known.

    python scripts/check_method.py          runs everything (about 7 minutes on 4 cores)

Writes results/method_check.json. No real vote is used here.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from judgecommittee.estimators import human_only, ppi_plus_plus
from judgecommittee.evaluate import MainComparison, bootstrap_weights, with_interval
from judgecommittee.simulate import World, make_copycats, make_votes
from judgecommittee.votes import Votes

OUT = Path(__file__).parents[1] / "results" / "method_check.json"
ALL_PAIRS, HALF = 5240, 2620  # size of the real dataset, and half of it
MIN_PAIRS = 400  # the README evaluates chatbots with enough pairs; this is the full-data limit


# --- Part 1: the estimator -----------------------------------------------------------------------


def check_estimator(task: tuple[float, float, int]) -> dict[str, float]:
    """Repeat one experiment many times: n human votes, 5,000 pairs seen only by the judge."""
    win_rate, accuracy, n = task
    repeats, unlabelled = 10_000, 5_000
    rng = np.random.default_rng([n, round(100 * accuracy), round(100 * win_rate)])
    baseline, assisted, covered = np.empty(repeats), np.empty(repeats), 0
    for r in range(repeats):
        truth = (rng.random(n + unlabelled) < win_rate).astype(float)
        judge = np.where(rng.random(n + unlabelled) < accuracy, truth, 1 - truth)
        estimate = ppi_plus_plus(truth[:n], judge[:n], judge[n:])
        low, high = estimate.interval()
        covered += low <= win_rate <= high
        baseline[r], assisted[r] = human_only(truth[:n]).value, estimate.value

    # Correlation between a human vote and a judge that is right with probability `accuracy`.
    says_win = win_rate * accuracy + (1 - win_rate) * (1 - accuracy)
    rho2 = (win_rate * (1 - win_rate) * (2 * accuracy - 1) ** 2) / (says_win * (1 - says_win))
    pool = n + unlabelled
    return {
        "win_rate": win_rate,
        "judge_accuracy": accuracy,
        "n": n,
        "bias": float(assisted.mean() - win_rate),
        "bias_noise": float(assisted.std() / repeats**0.5),
        "tau_measured": float(baseline.var() / assisted.var()),
        "tau_formula": 1 / (1 - rho2 * (1 - n / pool)),
        "coverage": covered / repeats,
    }


# --- Part 2: the main comparison -----------------------------------------------------------------


# Worlds that look like the published figures, once with a large and once with a small gain.
LOOKALIKES = {
    "lookalike": World(),
    "lookalike, small gain": World(shared_mistakes=0.97, group_mistakes=0.02),
}


def made_up(world: str | float, pairs: int, rng: np.random.Generator) -> Votes:
    """A name picks a lookalike world; a number is the accuracy of the outsider among copycats."""
    if isinstance(world, str):
        return make_votes(LOOKALIKES[world], pairs, rng)
    return make_copycats(pairs, 0.78, np.linspace(0.02, 0.40, 30), world, rng)


def one_study(task: tuple[str | float, int, int]) -> tuple[float, float, float, float, float]:
    """One made-up dataset, analysed exactly like the real one will be."""
    world, pairs, seed = task
    rng = np.random.default_rng([seed, pairs, 2024])
    votes = made_up(world, pairs, rng)
    comparison = MainComparison(votes, votes.models(MIN_PAIRS * pairs // ALL_PAIRS))
    gains = np.array([comparison.gain(w) for w in bootstrap_weights(votes.query, 200, rng)])
    result = with_interval(comparison.gain(), gains)
    middle_low, middle_high = np.quantile(gains, [0.025, 0.975])
    return result.value, result.low, result.high, float(middle_low), float(middle_high)


def summarise(world: str | float, pairs: int, studies: np.ndarray) -> dict[str, float | str]:
    """How often the interval contains the truth, and how often we would call the committee better.

    The truth is the average gain over all made-up datasets of this size.
    """
    value, low, high, middle_low, middle_high = studies.T
    truth = float(np.exp(np.log(value).mean()))
    return {
        "world": str(world),
        "pairs": pairs,
        "studies": len(studies),
        "true_gain": truth,
        "coverage": float(((low <= truth) & (truth <= high)).mean()),
        "coverage_middle_95_percent": float(
            ((middle_low <= truth) & (truth <= middle_high)).mean()
        ),
        "called_better": float((low > 1).mean()),
    }


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        settings = [(p, a, n) for p in (0.5, 0.7) for a in (0.6, 0.8, 0.9) for n in (50, 100, 200)]
        estimator = list(pool.map(check_estimator, settings))
        for row in estimator:
            print({k: round(v, 4) for k, v in row.items()})

        comparison = []
        for pairs in (HALF, ALL_PAIRS):
            for world in (0.5, 0.575, 0.60, 0.62, 0.64, 0.67, *LOOKALIKES):
                tasks = [(world, pairs, seed) for seed in range(300)]
                studies = np.array(list(pool.map(one_study, tasks, chunksize=5)))
                comparison.append(summarise(world, pairs, studies))
                print(
                    {k: v if isinstance(v, str) else round(v, 4) for k, v in comparison[-1].items()}
                )

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps({"estimator": estimator, "comparison": comparison}, indent=1) + "\n")


if __name__ == "__main__":
    main()
