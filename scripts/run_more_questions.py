"""Second study: ask one judge more questions, or ask more judges?

    python scripts/run_more_questions.py

Reads   data/raw/multipref.parquet, data/raw/multipref_gpt4.parquet   (pixi run data)
        results/more_questions/pairs.csv, votes.csv                   the pairs and the judges
Writes  results/more_questions/result.json, draws.csv

The two main comparisons are in docs/AI/pilot/plan-2.md. Everything else is only a description. The
plan doesn't name these rows: "all judges, checklist", the comparisons that use it, "one question
and checklist", "last vote of the checklist" and "asking twice against once".
"""

from __future__ import annotations

import json
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

from judgecommittee.estimators import Array
from judgecommittee.more_questions import PENALTY, cross_fitted, value_per_chatbot
from judgecommittee.multipref import POINTS, SAVED, SEED, Judges, People

DRAWS, WORKERS = 2000, 4
MAIN = ["checklist gain", "best judge with checklist against all judges"]
Z_MAIN, Z_REST = (float(norm.ppf(0.5 + level / 2)) for level in (0.975, 0.95))
Measure = Callable[[Array], dict[str, float]]  # how often each pair counts -> named logarithms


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


def reachable(rows: dict[str, dict[str, float]]) -> dict[str, float]:
    """Which part of the explainable differences between human votes each setup explains (ρ²)."""
    share = {n: 1 - 1 / row["value"] for n, row in rows.items() if n.startswith("τ ")}
    highest = share.pop("τ limit")
    return {
        n.removeprefix("τ "): round(v / highest, 3) for n, v in share.items() if "person" not in n
    }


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
        "part of what a perfect judge could explain": reachable(rows),
        "weights of the points": point_weights(judges),
        "τ per chatbot, opus with checklist": dict(
            zip(
                judges.pairs.chatbots,
                value_per_chatbot(best, judges.pairs, ones).round(3).tolist(),
                strict=True,
            )
        ),
    }
    (SAVED / "result.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    draws.round(5).to_csv(SAVED / "draws.csv", index=False)
    print(json.dumps(result, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
