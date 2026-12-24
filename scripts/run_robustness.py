"""Does the main result depend on our choices? We change one choice at a time.

    python scripts/run_robustness.py

Everything here is exploratory: only the first row was preregistered. Writes results/robustness.csv.
"""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from judgecommittee.data import load_preference_dissection
from judgecommittee.engine import Engine, Outcome
from judgecommittee.panel.server import dataset_from
from judgecommittee.same_votes import run_same_votes
from judgecommittee.setup import Setup

OUT = Path(__file__).parents[1] / "results" / "robustness.csv"
DRAWS = 2000
REPEATS = 1000
MAIN = Setup()
GPT4 = "gpt-4-1106-preview"


def usual_interval(outcome: Outcome) -> tuple[float | None, float | None]:
    """The middle 95% of the bootstrap gains, the more common kind of bootstrap interval."""
    if outcome.draws_tau is None or outcome.draws_baseline is None:
        return None, None
    gains = np.exp(np.log(outcome.draws_tau / outcome.draws_baseline).mean(axis=1))
    low, high = np.percentile(gains, [2.5, 97.5])
    return float(low), float(high)


def row(name: str, outcome: Outcome) -> dict[str, float | str | None]:
    gain, usual = outcome.gain, usual_interval(outcome)
    return {
        "variant": name,
        "chatbots": len(outcome.chatbots),
        "committee": outcome.committee["value"],
        "compared_with": outcome.baseline["value"],
        "gain": gain["value"],
        "gain_low": gain["low"],
        "gain_high": gain["high"],
        "usual_low": usual[0],
        "usual_high": usual[1],
        "chatbots_ahead": int((outcome.tau > outcome.tau_baseline).sum()),
    }


def main() -> None:
    engine = Engine(dataset_from(load_preference_dissection()))
    without_gpt4 = tuple(j for j in engine.data.votes.judge_names if j != GPT4)
    variants = {
        "preregistered": MAIN,
        "ridge penalty 1": replace(MAIN, penalty=1.0),
        "ridge penalty 1,000": replace(MAIN, penalty=1000.0),
        "chatbots with 200 pairs or more": replace(MAIN, min_pairs=200),
        "chatbots with 100 pairs or more": replace(MAIN, min_pairs=100),
        "committee without GPT-4": replace(MAIN, members="chosen", chosen=without_gpt4),
        "best judge chosen in hindsight": replace(MAIN, baseline="hindsight"),
    }
    rows = [row(name, engine.run(setup, DRAWS)) for name, setup in variants.items()]
    for n in (50, 100, 200):
        setup = replace(MAIN, learn_from="same votes", n=n)
        rows.append(row(f"only the same {n} votes", run_same_votes(engine, setup, REPEATS)))
    table = pd.DataFrame(rows)
    table.to_csv(OUT, index=False)
    print(table.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
