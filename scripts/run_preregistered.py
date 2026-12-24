"""Step 4 of the plan: the preregistered analysis on Preference Dissection.

    python scripts/run_preregistered.py               the real run
    python scripts/run_preregistered.py --rehearsal   the same on made-up votes, to test the code

Writes tables and main numbers to results/preregistered/ (or results/rehearsal/).

Choices fixed before any vote was analysed (see docs/AI/pilot/log.md):
    - evaluated chatbots: those with at least 400 pairs;
    - gain = geometric mean over chatbots of τ_ridge / τ_best single;
    - interval = estimate ± 1.96 · bootstrap spread on the log scale, 2,000 draws of questions;
    - ridge penalty 100, best single judge = most agreements with the human on the training pairs.
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np

from judgecommittee import analysis
from judgecommittee.data import RAW, load_preference_dissection, to_votes
from judgecommittee.simulate import JUDGE_NAMES, World, as_file_table, make_votes
from judgecommittee.votes import Votes

RESULTS = Path(__file__).parents[1] / "results"
MIN_PAIRS = 400
SEED = 20261224


def write_rehearsal_file(path: Path) -> None:
    """A made-up dataset with the size, format and judge names of the real one."""
    votes = make_votes(World(), 5240, np.random.default_rng(1))
    named = Votes(
        votes.model_1,
        votes.model_2,
        votes.human,
        votes.judges,
        JUDGE_NAMES,
        votes.query,
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    as_file_table(named).to_parquet(path)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rehearsal", action="store_true")
    rehearsal = parser.parse_args().rehearsal

    path = RAW / ("rehearsal.parquet" if rehearsal else "preference_dissection.parquet")
    if rehearsal:
        write_rehearsal_file(path)
    out = RESULTS / ("rehearsal" if rehearsal else "preregistered")
    out.mkdir(parents=True, exist_ok=True)

    votes = to_votes(load_preference_dissection(path))
    chatbots = votes.models(MIN_PAIRS)
    start = time.time()

    main_result = analysis.main_result(votes, chatbots, draws=2000, seed=SEED)
    summary, by_chatbot = analysis.compare_committees(votes, chatbots, draws=400, seed=SEED)
    summary.to_csv(out / "committees.csv")
    by_chatbot.to_csv(out / "committees_by_chatbot.csv")
    analysis.random_committees(votes, chatbots, repeats=20, seed=SEED).to_csv(
        out / "random_committees.csv"
    )
    analysis.single_judges(votes, chatbots).to_csv(out / "single_judges.csv")
    analysis.resampled(votes, chatbots, (50, 100, 200), repeats=1000, seed=SEED).to_csv(
        out / "resampled.csv", index=False
    )
    correlations = analysis.error_correlations(votes)
    correlations.to_csv(out / "error_correlations.csv")
    analysis.growth(votes, chatbots, orders=20, seed=SEED).to_csv(out / "growth.csv")

    numbers = {
        "pairs_used": len(votes),
        "chatbots": chatbots,
        "main": main_result,
        "tau_best_single": summary.loc[analysis.BASELINE, "tau"],
        "tau_committee": summary.loc[analysis.PRIMARY, "tau"],
        "any_chatbot_and_committee_surely_above_2": bool((by_chatbot["tau_low"] > 2).any()),
        "effective_judges": analysis.effective_judges(correlations),
    }
    (out / "main.json").write_text(json.dumps(numbers, indent=1) + "\n")
    print(json.dumps(numbers, indent=1))
    print(summary.round(3).to_string())
    print(f"{time.time() - start:.0f} seconds")


if __name__ == "__main__":
    main()
