"""Sixth study: do the judges give a head start, and does it break "twice the data"?

    python scripts/run_head_start.py               the comparison
    python scripts/run_head_start.py --rehearsal   the same with made-up votes: what can we expect?

Reads   data/raw/preference_dissection.parquet     (pixi run data)
Writes  results/head_start/result.json, by_chatbot.csv     (nothing with --rehearsal)

The two main comparisons are in docs/AI/pilot/plan-6.md. Everything else is only a description.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from scipy.stats import norm

from judgecommittee.data import load_preference_dissection, to_votes
from judgecommittee.headstart import chances, four_guesses, learned_mistake
from judgecommittee.votes import Votes

SAVED = Path(__file__).parents[1] / "results" / "head_start"
SEED, DRAWS, WORKERS = 20261229, 10_000, 4
MIN_PAIRS = 400  # as in the first study
TRUTH = 200  # pairs of every chatbot that only serve as the truth
SPLITS = 2000
BUDGETS = (0, 25, 50, 100, 200)
MAIN_BUDGET = 100


def grade(votes: Votes, chatbots: list[str], number: int) -> list[dict[str, float | str]]:
    """Hide the votes of one chatbot again and again, and measure how far off every estimate is.

    200 pairs are put aside as the truth. The judges read the others, people vote on some of them.
    The 200 votes are noisy themselves. This noise is the same for all and is taken away.
    """
    chatbot = chatbots[number]
    rng = np.random.default_rng([SEED, number])
    own, p = chances(votes, chatbot)
    mistake = learned_mistake(votes, chatbot, chatbots)
    yes = (own.human > 0).astype(float)
    one_vote = float(yes.var(ddof=1))
    first = np.arange(len(yes), dtype=np.int64)
    rows: list[dict[str, float | str]] = []
    for n in BUDGETS:
        errors: dict[str, list[float]] = {}
        inside: dict[str, list[bool]] = {}
        for _ in range(SPLITS):
            order = rng.permutation(len(yes))
            pool = order[TRUTH:]
            truth = yes[order[:TRUTH]].mean()
            for name, g in four_guesses(yes[pool], p[pool], first[:n], mistake).items():
                errors.setdefault(name, []).append((g.value - truth) ** 2)
                reach = 1.96 * np.sqrt(g.variance + one_vote / TRUTH)
                inside.setdefault(name, []).append(bool(abs(g.value - truth) <= reach))
        rows += [
            {
                "chatbot": chatbot,
                "pairs": len(yes),
                "win rate": float(yes.mean()),
                "judges' guess": float(p.mean()),
                "usual mistake": mistake**0.5,
                "votes": n,
                "estimate": name,
                "error": float(np.mean(e)) - one_vote / TRUTH,
                "inside": float(np.mean(inside[name])),
                "one vote": one_vote,
            }
            for name, e in errors.items()
        ]
    return rows


def compare(votes: Votes) -> tuple[dict[str, object], pd.DataFrame]:
    chatbots = votes.models(MIN_PAIRS)
    with ProcessPoolExecutor(WORKERS) as pool:
        parts = pool.map(partial(grade, votes, chatbots), range(len(chatbots)))
        each = pd.DataFrame([row for part in parts for row in part])
    error = each.pivot(index="chatbot", columns=["votes", "estimate"], values="error")
    one_vote = each.groupby("chatbot")["one vote"].first().loc[error.index]
    # The chatbots are drawn again: the next chatbot could be another one.
    rng = np.random.default_rng(SEED)
    again = rng.multinomial(len(error), np.full(len(error), 1 / len(error)), size=DRAWS)

    def ratio(above: pd.Series, below: pd.Series, level: float) -> dict[str, float]:
        """Average of one column / average of the other, with an interval on the log scale."""
        value = float(np.log(above.mean() / below.mean()))
        up, down = again @ above.to_numpy(), again @ below.to_numpy()
        fine = (up > 0) & (down > 0)  # an error can fall below 0 when the noise is taken away
        reach = float(norm.ppf(0.5 + level / 2)) * float(np.log(up[fine] / down[fine]).std(ddof=1))
        low, middle, high = np.exp([value - reach, value, value + reach]).round(4).tolist()
        found = {"value": middle, "low": low, "high": high}
        return found if fine.all() else {**found, "draws left out": int((~fine).sum())}

    start = error[MAIN_BUDGET, "head start"]
    result: dict[str, object] = {
        "main": {
            "1. error of the committee / with a head start": ratio(
                error[MAIN_BUDGET, "committee"], start, 0.975
            ),
            "2. worth of 100 votes with a head start / 200": ratio(
                one_vote / (2 * MAIN_BUDGET), start, 0.975
            ),
        },
        "worth, in human votes": {
            f"{key[0]} votes, {key[1]}": ratio(one_vote, error[key], 0.95) for key in error.columns
        },
        "95% intervals that contain the truth, average and worst chatbot": {
            name: [round(float(part.mean()), 3), round(float(part.min()), 3)]
            for name, part in each[each["votes"] == MAIN_BUDGET].groupby("estimate")["inside"]
        },
    }
    return result, each


def made_up(votes: Votes, size: float, rng: np.random.Generator) -> Votes:
    """Votes from the judges' own beliefs, but the judges are wrong about every chatbot by a bit."""
    names = np.unique(np.concatenate([votes.model_1, votes.model_2]))
    p = np.zeros(len(votes))
    for name in names:
        first = votes.model_1 == name
        mine = first | (votes.model_2 == name)
        _, chance = chances(votes, str(name))
        p[first] = chance[first[mine]]  # the chance that response 1 wins
    wrong = dict(zip(names, rng.normal(0, size, len(names)), strict=True))
    shift = np.array(
        [wrong[a] - wrong[b] for a, b in zip(votes.model_1, votes.model_2, strict=True)]
    )
    return replace(votes, human=np.where(rng.random(len(p)) < expit(logit(p) + shift), 1.0, -1.0))


def main(rehearsal: bool) -> None:
    votes = to_votes(load_preference_dissection())
    if rehearsal:
        rng = np.random.default_rng(1)
        for size in (0.0, 0.15, 0.3, 0.6):
            result, each = compare(made_up(votes, size, rng))
            print(size, "usual mistake", round(float(each["usual mistake"].mean()), 4))
            print(json.dumps(result["main"], indent=1, ensure_ascii=False))
        return
    result, each = compare(votes)
    print(json.dumps(result, indent=1, ensure_ascii=False))
    SAVED.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "result.json").write_text(text + "\n")
    each.round(6).to_csv(SAVED / "by_chatbot.csv", index=False)


if __name__ == "__main__":
    main("--rehearsal" in sys.argv[1:])
