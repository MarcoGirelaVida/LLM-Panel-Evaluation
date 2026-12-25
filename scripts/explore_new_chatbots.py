"""Seventh study, after the result: why is the gain so much smaller than in the first study, and
is there a cheaper way to the same gain?

    python scripts/explore_new_chatbots.py

Reads   data/raw/softelo/
Writes  results/new_chatbots/exploratory.json

None of this was planned. The numbers are ideas for later, not findings. Every rule below may use
some columns of numbers. Its weights are learned on the duels without the graded chatbot, and where
a rule may pick a judge, it takes the one that explains most of these duels.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

from judgecommittee.estimators import Array
from judgecommittee.new_chatbots import (
    CRITERIA,
    Duels,
    add_up,
    everything,
    interval,
    learn,
    load_duels,
    log_worth,
    one_number,
    samples,
)
from run_new_chatbots import LEVEL, MIN_DUELS, SAVED, SEED, SETS

DRAWS = 1000
MARKS = len(CRITERIA) + 1  # six marks and the verdict

# What a judge tells us: only who is better (its own verdict, which can be a tie) / one number, as
# in the main comparison / all marks. Until the morning of 25 Dec 2026 the first one was the sign of
# the average mark. That is not what the judge said, and it is worth less.
SAYS = {"only who is better": 1, "one number": 1, "all marks": MARKS}
RATIOS = {
    "committee against best judge, only who is better": (
        "committee, only who is better",
        "best judge, only who is better",
    ),
    "best judge: all marks against one number": ("best judge, all marks", "best judge, one number"),
    "best judge with all marks against committee with one number": (
        "best judge, all marks",
        "committee, one number",
    ),
    "best judge: all marks against only who is better": (
        "best judge, all marks",
        "best judge, only who is better",
    ),
    "best judge with all marks against committee, only who is better": (
        "best judge, all marks",
        "committee, only who is better",
    ),
    "best judge: length added": ("best judge, one number, length", "best judge, one number"),
    "committee against best judge with length": (
        "committee, one number",
        "best judge, one number, length",
    ),
    "both with length, one number": (
        "committee, one number, length",
        "best judge, one number, length",
    ),
    "both with length, all marks": (
        "committee, all marks, length",
        "best judge, all marks, length",
    ),
}


def rules_for(judges: int) -> dict[str, list[Array]]:
    """name -> the sets of columns that the rule may choose from."""
    rules, start = {}, 0
    length = np.array([judges * sum(SAYS.values())])  # the last column
    for says, width in SAYS.items():
        blocks = [np.arange(start + j * width, start + (j + 1) * width) for j in range(judges)]
        rules[f"best judge, {says}"] = blocks
        rules[f"committee, {says}"] = [np.concatenate(blocks)]
        rules[f"best judge, {says}, length"] = [np.append(b, length) for b in blocks]
        rules[f"committee, {says}, length"] = [np.append(np.concatenate(blocks), length)]
        start += judges * width
    return rules | {"length alone": [length]}


def explore(duels: Duels) -> dict[str, Any]:
    rules = rules_for(len(duels.judge_names))
    chatbots = duels.models(MIN_DUELS)
    times = samples(duels, DRAWS, np.random.default_rng(SEED))
    logs = {name: np.empty((len(times), len(chatbots))) for name in rules}
    for c, chatbot in enumerate(chatbots):
        side = duels.side(chatbot)
        train = side == 0
        table = np.column_stack(
            [
                duels.answers[:, :, len(CRITERIA)],
                one_number(duels, train),
                everything(duels, train),
                duels.log_length,
                duels.human,
            ]
        )
        others = add_up(table[train], side[train], times[:, train])
        own = add_up(table[~train], side[~train], times[:, ~train])
        for name, choices in rules.items():
            learned = [learn(others, columns) for columns in choices]
            best = np.argmax([fit for _, fit in learned], axis=0)
            weights = np.zeros((len(times), table.shape[1] - 1))
            for i, columns in enumerate(choices):
                chosen = best == i
                weights[np.ix_(chosen, columns)] = learned[i][0][chosen]
            logs[name][:, c] = log_worth(own, weights)
    return {
        "chatbots": len(chatbots),
        "worth": {name: interval(found.mean(axis=1), LEVEL) for name, found in logs.items()},
        "ratios": {
            name: interval((logs[a] - logs[b]).mean(axis=1), LEVEL)
            for name, (a, b) in RATIOS.items()
        },
    }


def one_job(job: tuple[str, bool]) -> dict[str, Any]:
    name, ties = job
    duels = load_duels(name)
    return explore(duels if ties else duels.rows(duels.human != 0))


def main() -> None:
    jobs = {
        (name, ties): f"{name}{'' if ties else ', without ties'}"
        for name in SETS
        for ties in (1, 0)
    }
    with ProcessPoolExecutor(4) as pool:
        result = dict(zip(jobs.values(), pool.map(one_job, jobs), strict=True))
    text = json.dumps(result, indent=1)
    (SAVED / "exploratory.json").write_text(text + "\n")
    for name, found in result.items():
        print(name, found["chatbots"])
        for part in ("worth", "ratios"):
            for rule, v in found[part].items():
                print(f"  {rule:64s} {v['value']:.4f} [{v['low']:.4f}, {v['high']:.4f}]")


if __name__ == "__main__":
    main()
