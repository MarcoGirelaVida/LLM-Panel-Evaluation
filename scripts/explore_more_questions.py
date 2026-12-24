"""Second study, after its result was known: WHY does a checklist help?

    python scripts/explore_more_questions.py

None of this was planned. The weights showed that "full" (which answer gives more of what the person
needs) is almost the only point that counts. So we ask:

1. Is "full" just the length of the answer, which we could count for free?
2. How far does the vote get with this one extra question, and what is left without it?
3. Is it the same in the first dataset, with GPT-4's ratings?
4. How good is one more person as the judge, on the same pairs?

Careful: one question and the checklist were read by two different readers of the same model. So
"vote and full" joins two readings, and part of its gain is only the second reading. "one reader"
takes both answers from the checklist, where the vote came last.

Writes results/more_questions/exploratory.json
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

from judgecommittee.data import RAW
from judgecommittee.engine import Dataset, Engine
from judgecommittee.estimators import Array
from judgecommittee.extras import Extra
from judgecommittee.more_questions import Pairs, cross_fitted, value
from judgecommittee.multipref import JUDGES, POINTS, SAVED, SEED, Judges
from judgecommittee.panel.server import dataset_from
from judgecommittee.setup import Setup
from judgecommittee.studies import BEST, paired

DRAWS, WORKERS = 2000, 4
FULL, LAST = POINTS.index("full"), POINTS.index("vote")
REST = [i for i in range(len(POINTS)) if i != FULL]


def setups(j: Judges, weights: Array) -> dict[str, float]:
    """log τ of every way to ask, as the average over the three judges."""
    target = j.pairs.votes.mean(axis=1)

    def fit(*columns: Array) -> float:
        score = cross_fitted(np.column_stack(columns), target, j.folds, weights)
        return float(np.log(value(score, j.pairs, weights)))

    ways: dict[str, Callable[[Array, Array], tuple[Array, ...]]] = {
        "vote": lambda vote, points: (vote,),
        "vote without its strength": lambda vote, points: (np.sign(vote),),
        "vote and length": lambda vote, points: (vote, j.longer),
        "vote and full": lambda vote, points: (vote, points[:, [FULL]]),
        "vote, one reader": lambda vote, points: (points[:, [LAST]],),
        "vote and full, one reader": lambda vote, points: (points[:, [LAST, FULL]],),
        "vote and length, one reader": lambda vote, points: (points[:, [LAST]], j.longer),
        "vote, full and length, one reader": lambda vote, points: (
            points[:, [LAST, FULL]],
            j.longer,
        ),
        "vote, full and length": lambda vote, points: (vote, points[:, [FULL]], j.longer),
        "checklist": lambda vote, points: (points,),
        "checklist without full": lambda vote, points: (points[:, REST],),
        "checklist and length": lambda vote, points: (points, j.longer),
        "checklist without full, and length": lambda vote, points: (points[:, REST], j.longer),
    }
    found = {}
    for name, columns in ways.items():
        each = [fit(*columns(j.answers.plain[g], j.answers.checklist[g])) for g in JUDGES]
        found[name] = float(np.mean(each))
        found |= {f"{name}, {g}": v for g, v in zip(JUDGES, each, strict=True)}
    found["length alone"] = fit(j.longer)
    found["all judges and length"] = fit(*j.answers.plain.values(), j.longer)
    people = []
    for person in range(4):
        votes = np.delete(j.pairs.votes, person, axis=1)
        others = Pairs(j.pairs.first, j.pairs.second, votes)
        score = cross_fitted(j.opinions[:, person, 3:], votes.mean(axis=1), j.folds, weights)
        people.append(np.log(value(score, others, weights)))
    found["one more person"] = float(np.mean(people))
    return found


def some_draws(judges: Judges, task: tuple[int, int]) -> list[dict[str, float]]:
    rng = np.random.default_rng([SEED, 2, task[0]])
    n = len(judges.folds)
    even = np.full(n, 1 / n)
    return [setups(judges, rng.multinomial(n, even).astype(float)) for _ in range(task[1])]


COMPARISONS = {
    "five possible votes against three": ("vote", "vote without its strength"),
    "adding length to the vote": ("vote and length", "vote"),
    "adding full to the vote": ("vote and full", "vote"),
    "adding full to the vote, one reader": ("vote and full, one reader", "vote, one reader"),
    "adding full to vote and length, one reader": (
        "vote, full and length, one reader",
        "vote and length, one reader",
    ),
    "checklist against vote and full, one reader": ("checklist", "vote and full, one reader"),
    "checklist against vote and length": ("checklist", "vote and length"),
    "checklist against vote and full": ("checklist", "vote and full"),
    "checklist without full against vote": ("checklist without full", "vote"),
    "adding length to the checklist": ("checklist and length", "checklist"),
    "adding full to vote and length": ("vote, full and length", "vote and length"),
    "one more person against opus with one question": ("one more person", "vote, opus"),
}


def second_dataset() -> dict[str, object]:
    judges = Judges()
    parts = 40
    with ProcessPoolExecutor(WORKERS) as pool:
        waiting = [pool.submit(some_draws, judges, (i, DRAWS // parts)) for i in range(parts)]
        draws = pd.DataFrame([row for w in waiting for row in w.result()])
    log = pd.Series(setups(judges, np.ones(len(judges.folds))))

    def row(value: float, draw: pd.Series) -> dict[str, float]:
        reach = 1.96 * float(draw.std(ddof=1))
        low, middle, high = np.exp([value - reach, value, value + reach]).round(4).tolist()
        return {"value": middle, "low": low, "high": high}

    full = np.column_stack([judges.answers.checklist[g][:, FULL] for g in JUDGES]).mean(axis=1)
    people = judges.pairs.votes.mean(axis=1)
    table = np.corrcoef(np.vstack([judges.longer[:, 0], full, people]))
    return {
        "τ": {name: row(log[name], draws[name]) for name in log.index},
        "comparisons": {
            name: row(log[a] - log[b], draws[a] - draws[b]) for name, (a, b) in COMPARISONS.items()
        },
        "correlation of length and full": round(float(table[0, 1]), 3),
        "correlation of length and people": round(float(table[0, 2]), 3),
        "correlation of full and people": round(float(table[1, 2]), 3),
    }


def first_dataset() -> dict[str, object]:
    """GPT-4's vote with parts of its checklist. Weights are learned on other chatbots."""
    data: Dataset = dataset_from(pd.read_parquet(RAW / "preference_dissection.parquet"))
    checklist, layout = data.extras["checklist"], data.extras["layout"]

    def part(extra: Extra, keep: list[str]) -> Extra:
        index = [extra.names.index(n) for n in keep]
        return Extra(tuple(keep), extra.values[:, index])

    rich = "information richness"
    data.extras["words"] = part(layout, ["words"])
    data.extras["rich"] = part(checklist, [rich])
    data.extras["others"] = part(checklist, [n for n in checklist.names if n != rich])
    engine = Engine(data)
    alone = {"members": "chosen", "chosen": (BEST,), "voting": "ridge", "length": False}
    found = {
        name: engine.run(Setup(**alone, extras=extras), 1000)
        for name, extras in {
            "vote": (),
            "vote and length": ("words",),
            "vote and richness": ("rich",),
            "vote, richness and length": ("rich", "words"),
            "vote and checklist": ("checklist",),
            "vote and checklist without richness": ("others",),
            "vote, checklist and length": ("checklist", "words"),
        }.items()
    }
    single = {}
    for name in checklist.names:
        data.extras["one"] = part(checklist, [name])
        one = Engine(data).run(Setup(**alone, extras=("one",)), 0)
        single[name] = round(
            (one.committee["value"] or 1) / (found["vote"].committee["value"] or 1), 4
        )
    return {
        "τ": {name: o.committee for name, o in found.items()},
        "against the vote alone": {name: paired(o, found["vote"]) for name, o in found.items()},
        "checklist against vote and richness": paired(
            found["vote and checklist"], found["vote and richness"]
        ),
        "checklist against vote and length": paired(
            found["vote and checklist"], found["vote and length"]
        ),
        "gain of the vote with one rating": dict(sorted(single.items(), key=lambda x: -x[1])),
    }


def main() -> None:
    result = {"second dataset": second_dataset(), "first dataset": first_dataset()}
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "exploratory.json").write_text(text + "\n")
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
