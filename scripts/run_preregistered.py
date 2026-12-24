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
from judgecommittee.simulate import World, as_file_table, make_votes
from judgecommittee.votes import Votes

RESULTS = Path(__file__).parents[1] / "results"
MIN_PAIRS = 400
SEED = 20261224
NAMES = (
    "gpt-3.5-turbo-1106 gpt-4-1106-preview llama-2-13b llama-2-13b-chat llama-2-70b "
    "llama-2-70b-chat llama-2-7b llama-2-7b-chat mistral-7b mistral-7b-instruct-v0.1 "
    "mistral-7b-instruct-v0.2 mistral-8x7b mistral-8x7b-instruct-v0.1 qwen-14b qwen-14b-chat "
    "qwen-72b qwen-72b-chat qwen-7b qwen-7b-chat tulu-2-dpo-13b tulu-2-dpo-70b tulu-2-dpo-7b "
    "vicuna-13b-v1.5 vicuna-7b-v1.5 wizardLM-13b-v1.2 wizardLM-70b-v1.0 yi-34b yi-34b-chat yi-6b "
    "yi-6b-chat zephyr-7b-alpha zephyr-7b-beta"
)


def write_rehearsal_file(path: Path) -> None:
    """A made-up dataset with the size, format and judge names of the real one."""
    votes = make_votes(World(), 5240, np.random.default_rng(1))
    named = Votes(
        votes.model_1,
        votes.model_2,
        votes.human,
        votes.judges,
        tuple(NAMES.split()),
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
