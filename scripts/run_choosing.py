"""Fourth study: is a human vote worth more if the judges choose the pairs that people vote on?

    python scripts/run_choosing.py               the comparison
    python scripts/run_choosing.py --rehearsal   the same with made-up votes: what should we expect?
    python scripts/run_choosing.py --shuffled    the votes are mixed up: nothing should be gained

Reads   data/raw/preference_dissection.parquet                   (pixi run data)
        data/raw/agent_arena/outcomes/, results/agents/*.csv     (scripts/make_agent_tasks.py)
Writes  results/choosing/result.json, draws.csv, by_chatbot.csv  (only without an option)

The two main comparisons are in docs/AI/pilot/plan-4.md. Everything else is only a description.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.special import expit
from scipy.stats import norm

import run_agents
from judgecommittee.choosing import best_saving, choose, estimate, logistic, rate, saving
from judgecommittee.committees import PENALTY, best_judges
from judgecommittee.data import load_preference_dissection, to_votes
from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights
from judgecommittee.modern_judge import weighted_ridge
from judgecommittee.votes import Votes

SAVED = Path(__file__).parents[1] / "results" / "choosing"
SEED, DRAWS, WORKERS = 20261227, 2000, 4
MIN_PAIRS = 400  # as in the first study
HIDINGS = 2000
AGENT_JUDGE = ["both done", "both yes"]


@dataclass(frozen=True)
class Graded:
    """Everything that is needed to grade one chatbot, or all agents together."""

    yes: Array  # what people said: 1 or 0
    score: Array  # what the judges say
    chance: Array  # the chance of a yes, as far as the judges know
    rate: Array  # how often to choose the pair
    weights: Array


def grade_chatbot(votes: Votes, chatbot: str, weights: Array) -> Graded:
    """Everything is learned on the pairs without this chatbot."""
    side = (votes.model_1 == chatbot).astype(float) - (votes.model_2 == chatbot)
    other = side == 0
    w = weighted_ridge(votes.judges[other], votes.human[other], weights[other], PENALTY)
    score = votes.judges @ w
    # No constant: a pair and the same pair with its answers swapped must get opposite chances.
    slope = logistic(score[other, None], (votes.human[other] > 0).astype(float), weights[other])
    p = expit(slope[0] * score[other])
    average = float(np.average(np.sqrt(p * (1 - p)), weights=weights[other]))
    mine = ~other & (weights > 0)
    own = score[mine] * side[mine]
    chance = expit(slope[0] * own)
    yes = (votes.human[mine] * side[mine] > 0).astype(float)
    return Graded(yes, own, chance, rate(chance, average), weights[mine])


def grade_agents(columns: Array, yes: Array, group: NDArray[np.int64], weights: Array) -> Graded:
    """All agents together. The chances for one agent are learned from the other agents."""
    x = np.column_stack([np.ones(len(yes)), (columns - columns.mean(axis=0)) / columns.std(axis=0)])
    chance, often = np.zeros(len(yes)), np.zeros(len(yes))
    for g in np.unique(group):
        mine = group == g
        p = expit(x @ logistic(x[~mine], yes[~mine], weights[~mine]))
        average = float(np.average(np.sqrt(p * (1 - p))[~mine], weights=weights[~mine]))
        chance[mine], often[mine] = p[mine], rate(p[mine], average)
    keep = weights > 0
    return Graded(yes[keep], chance[keep], chance[keep], often[keep], weights[keep])


def both_ways(g: Graded) -> tuple[float, float]:
    """log τ with pairs drawn by chance, and with pairs chosen by the judges."""
    alike = np.ones(len(g.yes))
    return (
        float(np.log(saving(g.yes, g.score, alike, g.weights))),
        float(np.log(saving(g.yes, g.score, g.rate, g.weights))),
    )


@dataclass(frozen=True)
class Data:
    votes: Votes
    chatbots: list[str]
    columns: Array
    yes: Array
    group: NDArray[np.int64]
    people: NDArray[np.int64]


def load() -> Data:
    votes = to_votes(load_preference_dissection())
    table, yes = run_agents.load()
    return Data(
        votes,
        votes.models(MIN_PAIRS),
        table[AGENT_JUDGE].to_numpy(dtype=float),
        yes,
        pd.factorize(table["model"], sort=True)[0].astype(np.int64),
        pd.factorize(table["user_pseudonym"])[0].astype(np.int64),
    )


def made_up(data: Data, strength: float, rng: np.random.Generator) -> Data:
    """Votes from the judges' own beliefs. Then the judges are exactly as sure as they should be."""
    votes = data.votes
    human = (votes.human > 0).astype(float)
    score = votes.judges @ weighted_ridge(votes.judges, votes.human, np.ones(len(human)), PENALTY)
    p = expit(logistic(score[:, None], human, np.ones(len(human)))[0] * score)
    judge = data.columns.mean(axis=1)
    chance = expit(1.6 + strength * (judge - judge.mean()) / judge.std())
    return replace(
        data,
        votes=replace(votes, human=np.where(rng.random(len(p)) < p, 1.0, -1.0)),
        yes=(rng.random(len(chance)) < chance).astype(float),
    )


def compute(data: Data, pairs: Array, sessions: Array) -> dict[str, float]:
    """log τ for the committee (average over the chatbots) and for the judge of the agents."""
    each = [both_ways(grade_chatbot(data.votes, c, pairs)) for c in data.chatbots]
    alike, chosen = np.mean(each, axis=0)
    agents = both_ways(grade_agents(data.columns, data.yes, data.group, sessions))
    return {
        "committee, by chance": float(alike),
        "committee, chosen": float(chosen),
        "agents, by chance": agents[0],
        "agents, chosen": agents[1],
    }


def some_draws(data: Data, task: tuple[int, int]) -> list[dict[str, float]]:
    """Bootstrap samples of whole questions, and of whole people for the agents."""
    rng = np.random.default_rng([SEED, task[0]])
    pairs = bootstrap_weights(data.votes.query, task[1], rng).astype(float)
    sessions = bootstrap_weights(data.people, task[1], rng).astype(float)
    return [compute(data, a, b) for a, b in zip(pairs, sessions, strict=True)]


def hide_votes(g: Graded, n: int, rng: np.random.Generator) -> dict[str, float]:
    """The real thing: hide all votes but about n, estimate, compare with all votes."""
    truth, alike = g.yes.mean(), np.ones(len(g.yes))
    found = {}
    for name, u in (("by chance", alike), ("chosen", g.rate)):
        tries = [estimate(g.yes, g.score, u, choose(u, n, rng)) for _ in range(HIDINGS)]
        found[f"error {name}"] = float(np.mean([(t.value - truth) ** 2 for t in tries]))
        covered = [low <= truth <= high for low, high in (t.interval() for t in tries)]
        found[f"interval {name}"] = float(np.mean(covered))
    return found


def row(value: float, draws: pd.Series, level: float) -> dict[str, float]:
    reach = float(norm.ppf(0.5 + level / 2)) * float(draws.std(ddof=1))
    low, middle, high = np.exp([value - reach, value, value + reach]).round(4).tolist()
    return {"value": middle, "low": low, "high": high}


def compare(data: Data) -> tuple[dict[str, object], pd.DataFrame]:
    log = compute(data, np.ones(len(data.votes)), np.ones(len(data.yes)))
    parts = 40
    with ProcessPoolExecutor(WORKERS) as pool:
        waiting = [pool.submit(some_draws, data, (i, DRAWS // parts)) for i in range(parts)]
        draws = pd.DataFrame([one for w in waiting for one in w.result()])
    main = {
        name: row(
            log[f"{key}, chosen"] - log[f"{key}, by chance"],
            draws[f"{key}, chosen"] - draws[f"{key}, by chance"],
            0.975,
        )
        for name, key in (("1. the committee chooses", "committee"), ("2. agents", "agents"))
    }
    return {"main": main, "τ": {k: row(log[k], draws[k], 0.95) for k in log}}, draws


def describe(data: Data) -> tuple[pd.DataFrame, dict[str, float]]:
    """Every chatbot, and the agents: the promise of the judges, and the test with hidden votes."""
    rng = np.random.default_rng(SEED)
    rows = []
    for chatbot in data.chatbots:
        g = grade_chatbot(data.votes, chatbot, np.ones(len(data.votes)))
        best = best_judges(data.votes.without(chatbot), 1)[0]
        judge = data.votes.seen_from(chatbot).judges[:, best]
        alike, chosen = np.exp(both_ways(g))
        rows.append(
            {
                "chatbot": chatbot,
                "pairs": len(g.yes),
                "win rate": g.yes.mean(),
                "best judge": saving(g.yes, judge, np.ones(len(judge)), g.weights),
                "by chance": alike,
                "chosen": chosen,
                "promised": best_saving(g.chance),
                **hide_votes(g, 100, rng),
            }
        )
    g = grade_agents(data.columns, data.yes, data.group, np.ones(len(data.yes)))
    agents = {"promised": best_saving(g.chance), **hide_votes(g, 200, rng)}
    return pd.DataFrame(rows), agents


def main(option: str) -> None:
    data = load()
    if option == "--rehearsal":
        rng = np.random.default_rng(0)
        for strength in (0.3, 0.6, 1.0):
            result, _ = compare(made_up(data, strength, rng))
            print(strength, json.dumps(result, indent=1, ensure_ascii=False))
        return
    if option == "--shuffled":
        rng = np.random.default_rng(0)
        mixed = replace(data.votes, human=rng.permutation(data.votes.human))
        data = replace(data, votes=mixed, yes=rng.permutation(data.yes))
    result, draws = compare(data)
    each, agents = describe(data)
    result["agents"] = {k: round(v, 5) for k, v in agents.items()}
    print(json.dumps(result, indent=1, ensure_ascii=False))
    print(each.round(3).to_string())
    if option:
        return
    SAVED.mkdir(parents=True, exist_ok=True)
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "result.json").write_text(text + "\n")
    draws.round(5).to_csv(SAVED / "draws.csv", index=False)
    each.round(5).to_csv(SAVED / "by_chatbot.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
