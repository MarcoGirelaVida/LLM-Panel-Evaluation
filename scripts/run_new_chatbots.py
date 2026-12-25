"""Seventh study: does a committee still beat its best judge on newer chatbots?

    python scripts/run_new_chatbots.py               the comparison
    python scripts/run_new_chatbots.py --rehearsal   the same with made-up votes: is the test
                                                     honest, and how fine is it?

Reads   data/raw/softelo/                      (pixi run data)
Writes  results/new_chatbots/result.json, by_chatbot.csv, judges.csv    (nothing with --rehearsal)

The two main comparisons are in docs/AI/pilot/plan-7.md. Everything else is only a description.
"""

from __future__ import annotations

import json
import sys
from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from functools import cache, partial
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import norm

from judgecommittee.estimators import Array
from judgecommittee.new_chatbots import (
    RULES,
    compare,
    everything,
    few_votes,
    gain,
    growing,
    interval,
    load_duels,
    made_up,
    one_number,
    samples,
    with_old_weights,
)

SAVED = Path(__file__).parents[1] / "results" / "new_chatbots"
SETS = {"lmarena100k": "2024", "lmarena140k": "2025"}
SEED, DRAWS, WORKERS = 20261230, 2000, 4
MIN_DUELS = 400  # as in the first study
MAIN_LEVEL, LEVEL = 0.975, 0.95  # two main comparisons, so each gets 97.5%
FAILS_OFTEN = "Qwen3.5-27B"  # no valid scores on about a fifth of the duels
REPLICATES, REHEARSAL_DRAWS, STRENGTH = 200, 200, 2.0

duels_of = cache(load_duels)  # reading the files takes a few seconds


def worth(logs: Array) -> dict[str, dict[str, float]]:
    """What a human vote is worth with every rule: τ, averaged over chatbots, with its interval."""
    return {rule: interval(logs[:, :, r].mean(axis=1), LEVEL) for r, rule in enumerate(RULES)}


def main_gain(logs: Array, level: float = LEVEL) -> dict[str, float]:
    each = logs[0, :, 0] - logs[0, :, 1]
    return {
        **interval(gain(logs, "committee", "best judge"), level),
        "better for": int((each > 0).sum()),
        "of": len(each),
    }


def one_set(name: str) -> tuple[dict[str, Any], pd.DataFrame, pd.DataFrame]:
    """Everything that we report about one set of duels."""
    duels = duels_of(name)
    chatbots = duels.models(MIN_DUELS)
    times = samples(duels, DRAWS, np.random.default_rng(SEED))
    logs = compare(duels, chatbots, one_number, times)
    strict = compare(duels, chatbots, everything, times)
    each = logs[0, :, 0] - logs[0, :, 1]
    again = np.random.default_rng(SEED).choice(each, (10_000, len(each))).mean(axis=1)

    decided = duels.rows(duels.human != 0)
    decided_bots = decided.models(MIN_DUELS)
    larger = duels_of(name, leave_out=(FAILS_OFTEN,))
    larger_bots = larger.models(MIN_DUELS)
    few = np.array([few_votes(duels, c, [SEED, i]) for i, c in enumerate(chatbots)])

    result = {
        "duels": len(duels),
        "chatbots": len(chatbots),
        "judges": len(duels.judge_names),
        "ties": float((duels.human == 0).mean()),
        "main": main_gain(logs, MAIN_LEVEL),
        "worth": worth(logs),
        "chatbots drawn again instead of duels": interval(np.append(each.mean(), again), LEVEL),
        "average against best judge": interval(gain(logs, "plain average", "best judge"), LEVEL),
        "committee against average": interval(gain(logs, "committee", "plain average"), LEVEL),
        "strict: six marks and the verdict": {
            "gain": main_gain(strict, MAIN_LEVEL),
            "worth": worth(strict),
        },
        "without ties": main_gain(
            compare(
                decided,
                decided_bots,
                one_number,
                samples(decided, DRAWS, np.random.default_rng(SEED)),
            )
        ),
        f"without {FAILS_OFTEN}, more duels": {
            "duels": len(larger),
            "gain": main_gain(
                compare(
                    larger,
                    larger_bots,
                    one_number,
                    samples(larger, DRAWS, np.random.default_rng(SEED)),
                )
            ),
        },
        "learned from the same 100 votes": dict(
            zip(RULES, np.exp(few.mean(axis=0)).round(4).tolist(), strict=True)
        ),
    }
    table = pd.DataFrame(np.exp(logs[0]), index=chatbots, columns=list(RULES)).rename_axis(
        "chatbot"
    )
    side = np.array([np.abs(duels.side(c)).sum() for c in chatbots])
    table.insert(0, "duels", side.astype(int))
    table.insert(
        1,
        "win rate",
        [
            float((duels.side(c) @ duels.human / s + 1) / 2)
            for c, s in zip(chatbots, side, strict=True)
        ],
    )
    return result, table.reset_index(), growing(duels, chatbots)


def last_year() -> dict[str, Any]:
    """Slopes, weights and the best judge from the duels of 2024, used on the duels of 2025."""
    old, new = (duels_of(name) for name in SETS)
    old = old.of_judges(new.judge_names)
    chatbots = new.models(MIN_DUELS)
    times = samples(new, DRAWS, np.random.default_rng(SEED))
    logs = with_old_weights(old, new, chatbots, times)
    fresh = compare(new, chatbots, one_number, times)
    return {
        "gain": main_gain(logs),
        "old weights against fresh weights": interval(
            (logs[:, :, 0] - fresh[:, :, 0]).mean(axis=1), LEVEL
        ),
        "worth": worth(logs),
    }


# --- Rehearsal -------------------------------------------------------------------------------


def rehearse(name: str, say: Sequence[float], number: int) -> tuple[float, float, float, float]:
    """One made-up world: what the best judge and the committee are worth, the log gain, and the
    spread that the bootstrap gives it. The real votes are replaced before anything is computed."""
    duels = duels_of(name)
    chatbots = duels.models(MIN_DUELS)
    rng = np.random.default_rng([1, number])
    again = np.sort(rng.integers(len(duels), size=len(duels)))
    duels = made_up(duels.rows(again), np.array(say), STRENGTH, rng)
    logs = compare(duels, chatbots, one_number, samples(duels, REHEARSAL_DRAWS, rng))
    found = gain(logs, "committee", "best judge")
    best, committee = (
        np.exp(logs[0, :, RULES.index(r)].mean()) for r in ("best judge", "committee")
    )
    return float(best), float(committee), float(found[0]), float(found[1:].std(ddof=1))


def rehearsal() -> None:
    reach = norm.ppf(0.5 + MAIN_LEVEL / 2)
    for name in SETS:
        judges = len(duels_of(name).judge_names)
        worlds = {
            "people follow one judge": np.eye(judges)[0],
            "people follow two judges, one of them more": np.eye(judges)[0] * 0.8
            + np.eye(judges)[1] * 0.2,
            "people follow all judges alike": np.full(judges, 1 / judges),
        }
        for title, say in worlds.items():
            with ProcessPoolExecutor(WORKERS) as pool:
                job = partial(rehearse, name, say.tolist())
                runs = np.array(list(pool.map(job, range(REPLICATES))))
            best, committee, value, spread = runs.T
            truth = value.mean()
            inside = np.mean(np.abs(value - truth) <= reach * spread)
            better = np.mean(value - reach * spread > 0)
            print(
                f"{name}, {title}: best judge {best.mean():.3f}, committee {committee.mean():.3f}, "
                f"gain {np.exp(truth):.4f}; spread of the gain {value.std(ddof=1):.4f}, "
                f"by the bootstrap {spread.mean():.4f}; interval holds the average gain "
                f"{inside:.3f}, calls the committee better {better:.3f}",
                flush=True,
            )


def main() -> None:
    with ProcessPoolExecutor(WORKERS) as pool:
        later = pool.submit(last_year)
        parts = dict(zip(SETS, pool.map(one_set, SETS), strict=True))
        result: dict[str, Any] = {name: part[0] for name, part in parts.items()}
        result["learned on 2024, used on 2025"] = later.result()
    text = json.dumps(result, indent=2, ensure_ascii=False)
    print(text)
    SAVED.mkdir(parents=True, exist_ok=True)
    (SAVED / "result.json").write_text(text + "\n")
    for file, i in (("by_chatbot.csv", 1), ("judges.csv", 2)):
        tables = [part[i].assign(set=name) for name, part in parts.items()]
        pd.concat(tables).round(5).to_csv(SAVED / file, index=False)


if __name__ == "__main__":
    rehearsal() if "--rehearsal" in sys.argv[1:] else main()
