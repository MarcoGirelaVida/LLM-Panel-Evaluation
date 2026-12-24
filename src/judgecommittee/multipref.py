"""The data of the second study: MultiPref, and what the new judges said about 599 of its pairs.

MultiPref (Miranda et al., arXiv 2410.19133) has 10,461 pairs of answers from six chatbots. Four
people rated each pair on four aspects. Everything here is "second minus first", from -2 to 2.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from judgecommittee.data import RAW
from judgecommittee.estimators import Array
from judgecommittee.more_questions import (
    Answers,
    Pairs,
    compare,
    cross_fitted,
    folds_of,
    gains,
    value,
)

SAVED = RAW.parents[1] / "results" / "more_questions"
SEED = 20261224
JUDGES = ["haiku", "sonnet", "opus"]
POINTS = ["asked", "true", "full", "clear", "length", "manner", "vote"]
ASPECTS = ["helpful", "truthful", "harmless", "overall"]
WORDS = {
    "A-is-clearly-better": -2,
    "A-is-slightly-better": -1,
    "Tie": 0,
    "B-is-slightly-better": 1,
    "B-is-clearly-better": 2,
}


def opinions(table: pd.DataFrame) -> Array:
    """pairs × people × (helpful, truthful, harmless, overall), from -2 to 2, second minus first."""
    people = table["normal_worker_annotations"].map(list) + table["expert_worker_annotations"].map(
        list
    )
    return np.array(
        [[[WORDS[p[f"{a}_pref"]] for a in ASPECTS] for p in four] for four in people], dtype=float
    )


def gpt4_votes(table: pd.DataFrame) -> Array:
    """+1 if GPT-4 Turbo chose the second answer, -1 if it chose the first."""
    chosen = pd.read_parquet(RAW / "multipref_gpt4.parquet").set_index("comparison_id")
    model = chosen.loc[table["comparison_id"], "chosen_model"].to_numpy()
    second, first = (model == table[f"model_{side}"].to_numpy() for side in "ba")
    if not (second ^ first).all():
        raise ValueError("GPT-4 chose a chatbot that is not in the pair")
    return np.where(second, 1.0, -1.0)[:, None]


def longer(table: pd.DataFrame) -> Array:
    """How much longer the second answer is, as the logarithm of the ratio of the word counts."""
    second, first = (
        np.log1p([len(str(text).split()) for text in table[f"completion_{side}"]]) for side in "ba"
    )
    return np.asarray(second - first, dtype=float)[:, None]


def pairs_of(table: pd.DataFrame, votes: Array) -> Pairs:
    first, second = (table[f"model_{side}"].to_numpy(dtype=str) for side in "ab")
    return Pairs(first, second, votes)


def limit(pairs: Pairs, weights: Array) -> float:
    """The highest τ that any judge could reach, as the geometric mean over the chatbots."""
    found = []
    for chatbot in pairs.chatbots:
        side = (pairs.second == chatbot).astype(float) - (pairs.first == chatbot)
        plays = side != 0
        covariance = np.cov((pairs.votes[plays] * side[plays, None]).T, aweights=weights[plays])
        people = len(covariance)
        between = (covariance.sum() - np.trace(covariance)) / (people * (people - 1))
        found.append(1 / (1 - between / np.diag(covariance).mean()))
    return float(np.exp(np.log(found).mean()))


class Judges:
    """What we measure on the drawn pairs, for one real or bootstrap sample."""

    def __init__(self) -> None:
        listed = pd.read_csv(SAVED / "pairs.csv")
        listed = listed[~listed["left_out"]]
        everything = pd.read_parquet(RAW / "multipref.parquet")
        table = everything.set_index("comparison_id", drop=False).loc[listed["comparison_id"]]
        votes = pd.read_csv(SAVED / "votes.csv")

        def said(judge: str, way: str, points: list[str]) -> Array:
            own = votes[(votes["judge"] == judge) & (votes["way"] == way)].set_index("pair")
            found = own.loc[listed["pair"], points].fillna(0)  # skipped or unusable: "equal"
            return np.asarray(found, dtype=float)

        self.pairs = pairs_of(table, np.sign(opinions(table)[:, :, 3]))
        self.answers = Answers(
            {
                **{j: said(j, "one question", ["vote"]) for j in JUDGES},
                "gpt-4-turbo": gpt4_votes(table),
            },
            {j: said(j, "checklist", POINTS) for j in JUDGES},
        )
        self.again = said("haiku", "one question again", ["vote"])
        self.folds = folds_of(len(table), SEED)
        self.opinions = opinions(table)
        self.longer = longer(table)

    def __call__(self, weights: Array) -> dict[str, float]:
        plain, checklist = self.answers.plain, self.answers.checklist
        found = compare(self.pairs, self.answers, self.folds, weights)
        target = self.pairs.votes.mean(axis=1)

        def fit(*columns: Array) -> float:
            score = cross_fitted(np.column_stack(columns), target, self.folds, weights)
            return value(score, self.pairs, weights)

        found["haiku, one question twice"] = fit(plain["haiku"], self.again)
        found["everything"] = fit(*plain.values(), *checklist.values(), self.again)
        for judge in JUDGES:
            found[f"{judge}, last vote of the checklist"] = fit(checklist[judge][:, -1:])
            found[f"{judge}, one question and checklist"] = fit(plain[judge], checklist[judge])
        highest = limit(self.pairs, weights)
        log = {name: float(np.log(v)) for name, v in found.items()}
        return {
            **gains(found, JUDGES),
            "haiku, checklist against asking twice": log["haiku, checklist"]
            - log["haiku, one question twice"],
            "haiku, asking twice against once": log["haiku, one question twice"]
            - log["haiku, one question"],
            "all judges, checklist against one question": log["all judges, checklist"]
            - log["all judges, one question"],
            "all judges against best judge, one question": log["all judges, one question"]
            - log["best judge, one question"],
            **{f"τ {name}": v for name, v in log.items()},
            "τ limit": float(np.log(highest)),
        }


class People:
    """The same question for people: does one person's checklist help to predict the next person?"""

    def __init__(self) -> None:
        table = pd.read_parquet(RAW / "multipref.parquet")
        table = table[table["model_a"] != table["model_b"]]
        self.opinions = opinions(table)
        self.pairs = pairs_of(table, np.sign(self.opinions[:, :, 3]))
        self.folds = folds_of(len(table), SEED)

    def __call__(self, weights: Array) -> dict[str, float]:
        logs: dict[str, list[float]] = {"τ a person's vote": [], "τ a person's checklist": []}
        for person in range(4):
            votes = np.delete(self.pairs.votes, person, axis=1)
            others = Pairs(self.pairs.first, self.pairs.second, votes)
            said = self.opinions[:, person]
            for name, columns in zip(logs, (said[:, 3:], said), strict=True):
                score = cross_fitted(columns, votes.mean(axis=1), self.folds, weights)
                logs[name].append(np.log(value(score, others, weights)))
        vote, checklist = (float(np.mean(v)) for v in logs.values())
        return {
            "people, checklist gain": checklist - vote,
            "τ a person's vote": vote,
            "τ a person's checklist": checklist,
        }
