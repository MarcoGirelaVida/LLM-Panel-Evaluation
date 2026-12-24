"""Third study, after its result was known: how solid is "one judge of today beats the committee"?

    python scripts/explore_modern_judge.py

None of this was planned. Most of it repeats ideas of the separate checker with our own code:

1. Is it the second question, or having two of them? Is it the finer scale of five steps?
2. Does it hold for short and for long texts?
3. Could Opus know the human votes? They have been public since 2023. We can only look for signs.

Writes results/modern_judge/exploratory.json
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights
from judgecommittee.modern_judge import COMMITTEE, Reading, savings
from run_modern_judge import DRAWS, MIN_PAIRS, SAVED, SEED, WORKERS, load, row

SETUPS = {
    "both": ["vote", "full"],
    "vote": ["vote"],
    "full": ["full"],
    "both, only the side": ["side of vote", "side of full"],
    "vote, only the side": ["side of vote"],
    "full, only the side": ["side of full"],
}
COMPARISONS = {
    "second question alone against both": ("full", "both"),
    "second question alone against the first": ("full", "vote"),
    "second question alone against 32 old judges": ("full", COMMITTEE),
    "both without the steps against 32 old judges": ("both, only the side", COMMITTEE),
    "vote without the steps against 32 old judges": ("vote, only the side", COMMITTEE),
    "second question without the steps against 32 old judges": ("full, only the side", COMMITTEE),
}
Parts = dict[str, NDArray[np.bool_]]


def with_sides(reading: Reading) -> Reading:
    sides = {f"side of {q}": np.sign(reading.columns[q]) for q in ("vote", "full")}
    return replace(reading, columns={**reading.columns, **sides})


def halves(reading: Reading, size: Array) -> Parts:
    """Two halves of the drawn pairs: short and long texts, similar and different lengths."""
    s = reading.sample
    ratio = np.abs(reading.columns["words"])
    return {
        "short texts": size <= np.median(size[s]),
        "long texts": size > np.median(size[s]),
        "answers of similar length": ratio <= np.median(ratio[s]),
        "answers of different length": ratio > np.median(ratio[s]),
    }


def measure(
    reading: Reading, parts: Parts, chatbots: list[str], weights: Array
) -> dict[str, float]:
    whole = savings(reading, SETUPS, chatbots, weights)
    log = {name: float(v.mean()) for name, v in whole.items()}
    found = {name: log[a] - log[b] for name, (a, b) in COMPARISONS.items()}
    for name, part in parts.items():
        some = savings(reading, {"both": SETUPS["both"]}, chatbots, weights, part)
        found[f"{name}: both against 32 old judges"] = float(
            (some["both"] - some[COMMITTEE]).mean()
        )
    return found


def some_draws(
    reading: Reading, parts: Parts, chatbots: list[str], task: tuple[int, int]
) -> list[dict[str, float]]:
    rng = np.random.default_rng([SEED, 2, task[0]])
    counts = bootstrap_weights(reading.votes.query, task[1], rng).astype(float)
    return [measure(reading, parts, chatbots, w) for w in counts]


def signs_of_a_leak(reading: Reading, chatbots: list[str]) -> dict[str, object]:
    """How often does a judge side with the person when nearly all other old judges don't?

    A judge that knows the votes would be right there nearly always. But a judge that simply reads
    better is also right there more often, so this can't separate the two for sure.
    """
    s = reading.sample
    votes, human = reading.votes.judges[s], reading.votes.human[s]
    gpt4 = reading.columns["old best"][s]
    panel = votes.sum(axis=1) - gpt4  # the other 31
    united = np.abs(panel) >= 23  # at least 27 of 31 on one side
    side, opus = np.sign(panel), np.sign(reading.columns["vote"][s])
    against = united & (side == -human)
    leaves = united & (opus == -side)

    def agrees(judge: Array, where: NDArray[np.bool_]) -> float:
        return round(float(((judge == human)[where] + 0.5 * (judge == 0)[where]).mean()), 3)

    everywhere = np.ones(len(human), dtype=bool)
    return {
        "agrees with the person, all pairs": {
            "Opus": agrees(opus, everywhere),
            "GPT-4 Turbo": agrees(gpt4, everywhere),
        },
        "pairs where at least 27 of the 31 other old judges vote against the person": int(
            against.sum()
        ),
        "agrees with the person there": {
            "Opus": agrees(opus, against),
            "GPT-4 Turbo": agrees(gpt4, against),
        },
        "Opus votes against a united panel": int(leaves.sum()),
        "and the person agrees with Opus": round(float((human == opus)[leaves].mean()), 3),
        "gain over the 32 old judges if part of the pairs were known by heart": what_if_leaked(
            reading, chatbots
        ),
    }


def what_if_leaked(reading: Reading, chatbots: list[str], repeats: int = 25) -> dict[str, float]:
    """Say Opus knew the votes of some pairs by heart. Take that many of its right answers away.

    We don't know which ones, so we take them at random. The committee keeps all pairs.
    """
    even = np.ones(len(reading.sample))
    committee = savings(reading, {}, chatbots, even)[COMMITTEE].mean()
    right = np.flatnonzero(
        reading.sample & (np.sign(reading.columns["vote"]) == reading.votes.human)
    )
    rng = np.random.default_rng([SEED, 3])
    found = {}
    for percent in (0, 5, 10, 15, 20, 30):
        known = percent * int(reading.sample.sum()) // 100
        logs = []
        for _ in range(repeats if known else 1):
            weights = even.copy()
            weights[rng.choice(right, known, replace=False)] = 0
            both = savings(reading, {"both": SETUPS["both"]}, chatbots, weights)["both"]
            logs.append(both.mean() - committee)
        found[f"{percent}%"] = round(float(np.exp(np.mean(logs))), 3)
    return found


def main() -> None:
    reading, size = load()
    reading = with_sides(reading)
    chatbots = reading.votes.models(MIN_PAIRS)
    parts = halves(reading, size)
    value = measure(reading, parts, chatbots, np.ones(len(size)))
    tasks = [(i, DRAWS // 40) for i in range(40)]
    with ProcessPoolExecutor(WORKERS) as pool:
        waiting = [pool.submit(some_draws, reading, parts, chatbots, t) for t in tasks]
        draws = pd.DataFrame([one for w in waiting for one in w.result()])
    result = {
        "comparisons": {name: row(v, draws[name], 0.95) for name, v in value.items()},
        "could Opus know the votes?": signs_of_a_leak(reading, chatbots),
    }
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "exploratory.json").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
