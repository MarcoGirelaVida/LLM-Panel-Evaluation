"""Third study: would one judge of 2026, with two questions, replace the committee of 32?

    python scripts/run_modern_judge.py               the comparison
    python scripts/run_modern_judge.py --shuffled    a test of this script: the human votes are
                                                     mixed up, so every τ must be about 1.00

Reads   data/raw/preference_dissection.parquet         (pixi run data)
        results/modern_judge/pairs.csv, votes.csv      the pairs and the new judge's answers
Writes  results/modern_judge/result.json, draws.csv, by_chatbot.csv    (nothing with --shuffled)

The two main comparisons are in docs/AI/pilot/plan-3.md. Everything else is only a description.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from judgecommittee.data import load_preference_dissection, to_votes
from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights
from judgecommittee.modern_judge import COMMITTEE, Reading, savings

SAVED = Path(__file__).parents[1] / "results" / "modern_judge"
SEED, DRAWS, WORKERS = 20261225, 2000, 4
MIN_PAIRS = 400  # in the full data, as in the first study
OLD_BEST = "gpt-4-1106-preview"

SETUPS = {
    "Opus, one vote": ["vote"],
    "Opus, vote and words": ["vote", "words"],
    "Opus, two questions": ["vote", "full"],
    "Opus, two questions and words": ["vote", "full", "words"],
    "GPT-4 Turbo": ["old best"],
    "GPT-4 Turbo and words": ["old best", "words"],
    "words alone": ["words"],
    "32 old judges and words": [COMMITTEE, "words"],
    "32 old judges and Opus with two questions": [COMMITTEE, "vote", "full"],
}
MAIN = {
    "1. Opus with two questions against 32 old judges": ("Opus, two questions", COMMITTEE),
    "2. the second question on top of vote and words": (
        "Opus, two questions and words",
        "Opus, vote and words",
    ),
}
DESCRIPTION = {
    "second question on top of the vote": ("Opus, two questions", "Opus, one vote"),
    "words on top of the vote": ("Opus, vote and words", "Opus, one vote"),
    "words on top of two questions": ("Opus, two questions and words", "Opus, two questions"),
    "Opus with one vote against GPT-4 Turbo": ("Opus, one vote", "GPT-4 Turbo"),
    "Opus with one vote against 32 old judges": ("Opus, one vote", COMMITTEE),
    "Opus with everything against 32 old judges": ("Opus, two questions and words", COMMITTEE),
    "Opus with everything against 32 old judges and words": (
        "Opus, two questions and words",
        "32 old judges and words",
    ),
    "Opus on top of 32 old judges": ("32 old judges and Opus with two questions", COMMITTEE),
    "32 old judges on top of Opus": (
        "32 old judges and Opus with two questions",
        "Opus, two questions",
    ),
}


def load() -> tuple[Reading, Array]:
    """The votes with the new judge's answers, and how many words the two answers of a pair have."""
    table = load_preference_dissection()
    votes = to_votes(table)
    pairs = pd.read_csv(SAVED / "pairs.csv")
    rows = pairs.loc[~pairs["left_out"], "row"].to_numpy()
    said = pd.read_csv(SAVED / "votes.csv").set_index("row").loc[rows].fillna(0)  # "equal"
    sample = np.zeros(len(votes), dtype=bool)
    sample[rows] = True

    def column(values: Array) -> Array:
        full = np.zeros(len(votes))
        full[rows] = values
        return full

    first, second = (
        np.array([len(answer["content"].split()) for answer in table[f"response_{i}"]], dtype=float)
        for i in (1, 2)
    )
    old = votes.judges[:, votes.judge_names.index(OLD_BEST)]
    columns = {
        "vote": column(said["vote"].to_numpy(dtype=float)),
        "full": column(said["full"].to_numpy(dtype=float)),
        "words": column((np.log1p(first) - np.log1p(second))[rows]),
        "old best": column(old[rows]),
    }
    return Reading(votes, sample, columns), first + second


def some_draws(
    reading: Reading, chatbots: list[str], task: tuple[int, int]
) -> list[dict[str, float]]:
    """Bootstrap samples of whole questions. Everything is learned again in each sample."""
    rng = np.random.default_rng([SEED, task[0]])
    counts = bootstrap_weights(reading.votes.query, task[1], rng).astype(float)
    return [
        {name: float(v.mean()) for name, v in savings(reading, SETUPS, chatbots, w).items()}
        for w in counts
    ]


def row(value: float, draws: pd.Series, level: float) -> dict[str, float]:
    reach = float(norm.ppf(0.5 + level / 2)) * float(draws.std(ddof=1))
    low, middle, high = np.exp([value - reach, value, value + reach]).round(4).tolist()
    return {"value": middle, "low": low, "high": high}


def main(shuffled: bool) -> None:
    reading, _ = load()
    votes = reading.votes
    chatbots = votes.models(MIN_PAIRS)
    if shuffled:
        mixed = np.random.default_rng(0).permutation(votes.human)
        reading = replace(reading, votes=replace(votes, human=mixed))
    each = savings(reading, SETUPS, chatbots, np.ones(len(votes)))
    parts = 40
    with ProcessPoolExecutor(WORKERS) as pool:
        waiting = [
            pool.submit(some_draws, reading, chatbots, (i, DRAWS // parts)) for i in range(parts)
        ]
        draws = pd.DataFrame([one for w in waiting for one in w.result()])
    log = {name: float(v.mean()) for name, v in each.items()}

    def against(pairs: dict[str, tuple[str, str]], level: float) -> dict[str, dict[str, float]]:
        return {
            name: {
                **row(log[a] - log[b], draws[a] - draws[b], level),
                "better for": int((each[a] > each[b]).sum()),
            }
            for name, (a, b) in pairs.items()
        }

    result = {
        "pairs": int(reading.sample.sum()),
        "chatbots": len(chatbots),
        "main": against(MAIN, 0.975),
        "description": against(DESCRIPTION, 0.95),
        "τ": {name: row(log[name], draws[name], 0.95) for name in log},
        "τ against twice the data": {
            name: row(log[name] - float(np.log(2)), draws[name], 0.95) for name in log
        },
    }
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if shuffled:
        return
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "result.json").write_text(text + "\n")
    draws.round(5).to_csv(SAVED / "draws.csv", index=False)
    pd.DataFrame(np.exp(pd.DataFrame(each, index=chatbots))).round(4).to_csv(
        SAVED / "by_chatbot.csv", index_label="chatbot"
    )


if __name__ == "__main__":
    main("--shuffled" in sys.argv[1:])
