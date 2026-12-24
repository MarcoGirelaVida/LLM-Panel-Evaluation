"""Second study: ask one judge more questions, or ask more judges?

    python scripts/run_more_questions.py

Reads   data/raw/multipref.parquet, data/raw/multipref_gpt4.parquet   (pixi run data)
        results/more_questions/pairs.csv, votes.csv                   the pairs and the judges
Writes  results/more_questions/result.json, draws.csv

The two main comparisons are in docs/AI/pilot/plan-2.md. Everything else is only a description, and
what the plan doesn't name is marked with "not in the plan".
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from judgecommittee.estimators import Array
from judgecommittee.more_questions import (
    PENALTY,
    Answers,
    Pairs,
    compare,
    cross_fitted,
    folds_of,
    gains,
    value,
    value_per_chatbot,
)

ROOT = Path(__file__).parents[1]
FOLDER = ROOT / "results" / "more_questions"
SEED, DRAWS, WORKERS = 20261224, 2000, 4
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
MAIN = ["checklist gain", "best judge with checklist against all judges"]
Z_MAIN, Z_REST = (float(norm.ppf(0.5 + level / 2)) for level in (0.975, 0.95))
Measure = Callable[[Array], dict[str, float]]  # how often each pair counts -> named logarithms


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
    chosen = pd.read_parquet(ROOT / "data/raw/multipref_gpt4.parquet").set_index("comparison_id")
    model = chosen.loc[table["comparison_id"], "chosen_model"].to_numpy()
    second, first = (model == table[f"model_{side}"].to_numpy() for side in "ba")
    if not (second ^ first).all():
        raise ValueError("GPT-4 chose a chatbot that is not in the pair")
    return np.where(second, 1.0, -1.0)[:, None]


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
        listed = pd.read_csv(FOLDER / "pairs.csv")
        listed = listed[~listed["left_out"]]
        everything = pd.read_parquet(ROOT / "data/raw/multipref.parquet")
        table = everything.set_index("comparison_id", drop=False).loc[listed["comparison_id"]]
        votes = pd.read_csv(FOLDER / "votes.csv").set_index(["judge", "way", "pair"]).sort_index()

        def said(judge: str, way: str, points: list[str]) -> Array:
            rows = votes.loc[(judge, way)].loc[listed["pair"], points]
            return rows.fillna(0).to_numpy(dtype=float)  # skipped or unusable: "equal"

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
        table = pd.read_parquet(ROOT / "data/raw/multipref.parquet")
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


def some_draws(measure: Measure, n: int, task: tuple[int, int]) -> list[dict[str, float]]:
    """Bootstrap samples of whole pairs. Everything is learned again in each sample."""
    rng = np.random.default_rng([SEED, task[0]])
    even = np.full(n, 1 / n)
    return [measure(rng.multinomial(n, even).astype(float)) for _ in range(task[1])]


def study(measure: Judges | People, pool: ProcessPoolExecutor) -> tuple[pd.Series, pd.DataFrame]:
    n = len(measure.folds)
    parts = 40
    waiting = [pool.submit(some_draws, measure, n, (i, DRAWS // parts)) for i in range(parts)]
    draws = pd.DataFrame([row for w in waiting for row in w.result()])
    return pd.Series(measure(np.ones(n))), draws


def point_weights(judges: Judges) -> dict[str, dict[str, float]]:
    """The weights of the checklist, learned on all pairs. Each point is scaled to the same size."""
    target = judges.pairs.votes.mean(axis=1)
    found = {}
    for judge, x in judges.answers.checklist.items():
        z = x / np.sqrt((x**2).mean(axis=0))
        w = np.linalg.solve(z.T @ z + PENALTY * np.eye(z.shape[1]), z.T @ target)
        found[judge] = {point: round(float(v), 3) for point, v in zip(POINTS, w, strict=True)}
    return found


def main() -> None:
    judges, people = Judges(), People()
    with ProcessPoolExecutor(WORKERS) as pool:
        found = [study(measure, pool) for measure in (judges, people)]
    estimate = pd.concat([f[0] for f in found])
    draws = pd.concat([f[1] for f in found], axis=1)
    spread = draws.std(ddof=1)
    rows = {}
    for name in estimate.index:
        z = Z_MAIN if name in MAIN else Z_REST
        low, high = (estimate[name] + sign * z * spread[name] for sign in (-1, 1))
        rows[name] = dict(
            zip(
                ("value", "low", "high"),
                np.exp([estimate[name], low, high]).round(4).tolist(),
                strict=True,
            )
        )
    ones = np.ones(len(judges.folds))
    target = judges.pairs.votes.mean(axis=1)
    best = cross_fitted(judges.answers.checklist["opus"], target, judges.folds, ones)
    result = {
        "pairs": len(judges.folds),
        "pairs of the people": len(people.folds),
        "main": {name: rows[name] for name in MAIN},
        "description": {name: row for name, row in rows.items() if name not in MAIN},
        "weights of the points": point_weights(judges),
        "τ per chatbot, opus with checklist": dict(
            zip(
                judges.pairs.chatbots,
                value_per_chatbot(best, judges.pairs, ones).round(3).tolist(),
                strict=True,
            )
        ),
    }
    (FOLDER / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    draws.round(5).to_csv(FOLDER / "draws.csv", index=False)
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
