"""Seventh study, after the result: where does the surprise come from?

    python scripts/explore_one_mark.py

Reads   data/raw/softelo/
Writes  results/new_chatbots/one_mark.json

One judge with all its marks beat a committee whose judges only say who is better. Is that because
one judge says six things, or because a mark also says *how much* better? Here every judge in the
committee answers one question again, but with a mark from 1 to 10: once for each of the six
questions. Not planned, so the numbers explain and prove nothing.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from judgecommittee.new_chatbots import (
    CRITERIA,
    add_up,
    everything,
    interval,
    learn,
    load_duels,
    log_worth,
    samples,
)
from run_new_chatbots import LEVEL, MIN_DUELS, SAVED, SEED, SETS

DRAWS = 1000
QUESTIONS = (*CRITERIA, "only who is better")  # the order of the columns of one judge


def explore(name: str) -> dict[str, Any]:
    duels = load_duels(name)
    chatbots = duels.models(MIN_DUELS)
    times = samples(duels, DRAWS, np.random.default_rng(SEED))
    of_judge = np.arange(len(duels.judge_names) * len(QUESTIONS)).reshape(-1, len(QUESTIONS))
    # name -> the sets of columns to choose from. The one that explains most other duels is taken.
    rules = {"best judge, all marks": list(of_judge)}
    for i, question in enumerate(QUESTIONS):
        rules[f"best judge, {question}"] = list(of_judge[:, [i]])
        rules[f"committee, {question}"] = [of_judge[:, i]]
    logs = {rule: np.empty((len(times), len(chatbots))) for rule in rules}
    for c, chatbot in enumerate(chatbots):
        side = duels.side(chatbot)
        train = side == 0
        table = np.column_stack([everything(duels, train), duels.human])
        others = add_up(table[train], side[train], times[:, train])
        own = add_up(table[~train], side[~train], times[:, ~train])
        for rule, choices in rules.items():
            learned = [learn(others, columns) for columns in choices]
            best = np.argmax([fit for _, fit in learned], axis=0)
            weights = np.zeros((len(times), of_judge.size))
            for i, columns in enumerate(choices):
                weights[np.ix_(best == i, columns)] = learned[i][0][best == i]
            logs[rule][:, c] = log_worth(own, weights)
    means = {rule: found.mean(axis=1) for rule, found in logs.items()}
    one_judge = means["best judge, all marks"]
    return {
        "worth": {rule: interval(found, LEVEL) for rule, found in means.items()},
        "best judge with all marks against committee with one question": {
            q: interval(one_judge - means[f"committee, {q}"], LEVEL) for q in QUESTIONS
        },
        "committee against best judge, one question": {
            q: interval(means[f"committee, {q}"] - means[f"best judge, {q}"], LEVEL)
            for q in QUESTIONS
        },
    }


def main() -> None:
    with ProcessPoolExecutor(2) as pool:
        result = dict(zip(SETS, pool.map(explore, SETS), strict=True))
    (SAVED / "one_mark.json").write_text(json.dumps(result, indent=1) + "\n")
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
