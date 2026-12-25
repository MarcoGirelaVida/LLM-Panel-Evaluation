"""Sixth study, after the result: why are the judges wrong, and does it work for the AI agents too?

    python scripts/explore_head_start.py

Reads   the data of the first and the fifth study
Writes  results/head_start/exploratory.json, guesses.csv, agents.csv

None of this was planned. The numbers are ideas for later, not findings.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.special import expit

import run_agents
import run_head_start
from judgecommittee.choosing import logistic
from judgecommittee.data import load_preference_dissection, to_votes
from judgecommittee.estimators import Array
from judgecommittee.headstart import SMALLEST, chances
from judgecommittee.votes import Votes

ROOT = Path(__file__).parents[1]
SAVED = ROOT / "results" / "head_start"
SEED, SPLITS, DRAWS = 20261230, 2000, 10_000


def stretched(guess: Array, truth: Array, noise: Array, middle: float) -> tuple[float, float]:
    """How much further from the middle than the judges' guess the truth is, and what is left.

    `noise` is the variance of (truth - guess) that comes from single votes.
    """
    x, y = guess - middle, truth - middle
    slope = float(x @ y / (x @ x))
    left = ((y - slope * x) ** 2 - noise).sum() / (len(x) - 1)
    return slope, max(float(left), SMALLEST)


def worth(one_vote: Array, error: Array, rng: np.random.Generator) -> list[float]:
    again = rng.multinomial(len(error), np.full(len(error), 1 / len(error)), size=DRAWS)
    down = again @ error
    draws = np.log((again @ one_vote)[down > 0] / down[down > 0])
    value, reach = np.log(one_vote.mean() / error.mean()), 1.96 * draws.std(ddof=1)
    return [round(float(np.exp(v)), 1) for v in (value, value - reach, value + reach)]


def chatbots(votes: Votes, rng: np.random.Generator) -> tuple[dict[str, object], pd.DataFrame]:
    names = votes.models(run_head_start.MIN_PAIRS)
    rows, errors = [], []
    for name in names:
        others = votes.without(name)
        found = []
        for other in names:
            if other != name:
                own, p = chances(others, other)
                yes = (own.human > 0).astype(float)
                found.append((p.mean(), yes.mean(), (yes - p).var(ddof=1) / len(p)))
        guess_other, truth_other, noise_other = np.array(found).T
        slope, left = stretched(guess_other, truth_other, noise_other, 0.5)
        own, p = chances(votes, name)
        yes = (own.human > 0).astype(float)
        far = 0.5 + slope * (p - 0.5)
        noise = yes.var(ddof=1) / run_head_start.TRUTH
        off: dict[str, list[float]] = {"judges alone, stretched": [], "head start, stretched": []}
        for _ in range(SPLITS):
            order = rng.permutation(len(yes))
            truth, pool = yes[order[:200]].mean(), order[200:]
            miss = yes[pool[:100]] - far[pool[:100]]
            trust = left / (left + miss.var(ddof=1) / 100)
            guess = far[pool].mean()
            off["judges alone, stretched"].append((guess - truth) ** 2 - noise)
            off["head start, stretched"].append((guess + trust * miss.mean() - truth) ** 2 - noise)
        errors.append({k: float(np.mean(v)) for k, v in off.items()})
        rows.append(
            {
                "chatbot": name,
                "pairs": len(yes),
                "people": yes.mean(),
                "judges' guess": p.mean(),
                "stretched guess": far.mean(),
                "stretch": slope,
                "usual mistake left": left**0.5,
                "one vote": yes.var(ddof=1),
            }
        )
    table, error = pd.DataFrame(rows), pd.DataFrame(errors)
    planned = pd.read_csv(SAVED / "by_chatbot.csv")
    planned = planned[planned["votes"] == 100].pivot(
        index="chatbot", columns="estimate", values="error"
    )
    weaker = planned.index != "gpt-4"
    one_vote = table["one vote"].to_numpy()
    result = {
        "stretch, learned without the graded chatbot": [
            round(float(table["stretch"].min()), 2),
            round(float(table["stretch"].max()), 2),
        ],
        "worth of 100 votes": {k: worth(one_vote, error[k].to_numpy(), rng) for k in error.columns},
        "worth of 100 votes without GPT-4": {
            k: worth(one_vote[weaker], planned[k].to_numpy()[weaker], rng)
            for k in ("committee", "head start")
        },
        "correlation of the judges' guess with the people": round(
            float(table["people"].corr(table["judges' guess"])), 3
        ),
    }
    return result, table


def agents(rng: np.random.Generator) -> tuple[dict[str, object], pd.DataFrame]:
    """The same for the 32 agents: 47 people and the judge read the same sessions.

    The truth is what people said in the sessions of the agent that we did not draw.
    """
    table, yes = run_agents.load()
    group = pd.factorize(table["model"], sort=True)[0]
    x = table[["both done", "both yes"]].to_numpy(dtype=float)
    x = np.column_stack([np.ones(len(x)), (x - x.mean(axis=0)) / x.std(axis=0)])
    known = pd.read_csv(ROOT / "results/agents/by_agent.csv").sort_values("agent")
    truth = known["yes in other sessions"].to_numpy()
    noise = known["noise of the other answers"].to_numpy()
    p = np.zeros(len(yes))
    for g in range(len(truth)):
        b = logistic(x[group != g], yes[group != g], np.ones((group != g).sum()))
        p[group == g] = expit(x[group == g] @ b)
    count = np.bincount(group)
    guess, people = np.bincount(group, p) / count, np.bincount(group, yes) / count
    spread = np.array([p[group == g].var(ddof=1) / count[g] for g in range(len(truth))])
    miss_noise = np.array([(yes - p)[group == g].var(ddof=1) / count[g] for g in range(len(truth))])
    own_noise = people * (1 - people) / (count - 1)
    rows = []
    for g in range(len(truth)):
        rest = np.arange(len(truth)) != g
        left = float(((truth - guess) ** 2 - noise - spread)[rest].mean())
        left = max(left, SMALLEST)
        trust = left / (left + miss_noise[g])
        middle = float(truth[rest].mean())
        apart = max(float(((people - truth.mean()) ** 2)[rest].mean() - own_noise[rest].mean()), 0)
        pull = apart / (apart + own_noise[g])
        slope, less = stretched(guess[rest], truth[rest], (noise + spread)[rest], middle)
        far = middle + slope * (guess[g] - middle)
        rows.append(
            {
                "agent": known["agent"].iloc[g],
                "people in other sessions": truth[g],
                "47 people": people[g],
                "judge alone": guess[g],
                "47 people, pulled to the average agent": middle + pull * (people[g] - middle),
                "head start": guess[g] + trust * (people[g] - guess[g]),
                "the average agent": middle,
                "judge alone, stretched": far,
                "usual mistake": left**0.5,
                "usual mistake, stretched": less**0.5,
            }
        )
    found = pd.DataFrame(rows)
    kinds = [
        "47 people",
        "judge alone",
        "head start",
        "the average agent",
        "judge alone, stretched",
    ]
    return {
        "mean squared distance from the truth": {
            k: round(float(((found[k].to_numpy() - truth) ** 2).mean()), 6) for k in kinds
        },
        "of this, noise of the truth": round(float(noise.mean()), 6),
        "agents for which this is closer than 47 people": {
            k: int((abs(found[k] - truth) < abs(people - truth)).sum()) for k in kinds[1:]
        },
    }, found


def main() -> None:
    rng = np.random.default_rng(SEED)
    first, guesses = chatbots(to_votes(load_preference_dissection()), rng)
    second, every = agents(rng)
    text = json.dumps({"chatbots": first, "agents": second}, indent=1, ensure_ascii=False)
    print(text)
    print(guesses.round(3).to_string())
    (SAVED / "exploratory.json").write_text(text + "\n")
    guesses.round(5).to_csv(SAVED / "guesses.csv", index=False)
    every.round(5).to_csv(SAVED / "agents.csv", index=False)


if __name__ == "__main__":
    main()
