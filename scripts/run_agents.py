"""Fifth study: whom should a judge listen to, the person or the AI agent?

    python scripts/run_agents.py               the comparison
    python scripts/run_agents.py --rehearsal   made-up human answers instead of the real ones: how
                                               large a difference could we see?
    python scripts/run_agents.py --shuffled    the human answers are mixed up, so τ must be 1.00

Reads   data/raw/agent_arena/outcomes/                 (python scripts/make_agent_tasks.py)
        results/agents/sessions.csv, answers.csv       the sessions and what the judge said
Writes  results/agents/result.json, draws.csv          (only without an option)

The two main comparisons are in docs/AI/pilot/plan-5.md. Everything else is only a description.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from judgecommittee.agents import Groups, savings
from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights

ROOT = Path(__file__).parents[1]
SAVED = ROOT / "results" / "agents"
SEED, DRAWS, WORKERS = 20261226, 2000, 4

FREE = ["messages", "first message", "all messages", "report", "tools"]
PERSON, AGENT, BOTH = (
    [f"{hears} {question}" for question in ("done", "yes")] for hears in ("person", "agent", "both")
)
SETUPS = {
    "free numbers": FREE,
    "only the person": PERSON,
    "only the agent": AGENT,
    "person and agent": BOTH,
    "only the person, with free numbers": PERSON + FREE,
    "only the agent, with free numbers": AGENT + FREE,
    "person and agent, with free numbers": BOTH + FREE,
    "person and agent, one question: done": ["both done"],
    "person and agent, one question: yes": ["both yes"],
    "all three readings": PERSON + AGENT + BOTH,
}
MAIN = {
    "1. the judge on top of the free numbers": (
        "person and agent, with free numbers",
        "free numbers",
    ),
    "2. listen to the person instead of the agent": ("only the person", "only the agent"),
}
DESCRIPTION = {
    "the agent's report on top of the person's words": ("person and agent", "only the person"),
    "the person's words on top of the agent's report": ("person and agent", "only the agent"),
    "person instead of agent, both with free numbers": (
        "only the person, with free numbers",
        "only the agent, with free numbers",
    ),
    "ask 'will they say yes' instead of 'is it done'": (
        "person and agent, one question: yes",
        "person and agent, one question: done",
    ),
    "three readings instead of one": ("all three readings", "person and agent"),
}


def load() -> tuple[pd.DataFrame, Array]:
    """One row per session, and the person's answer (1 = yes, the task was completed)."""
    table = pd.read_csv(SAVED / "sessions.csv")
    table = table[~table["left_out"]].reset_index(drop=True)
    said = pd.read_csv(SAVED / "answers.csv").set_index("item").loc[table["item"]]
    table = table.join(said.fillna(said.mean()).reset_index(drop=True))
    outcomes = pd.read_parquet(ROOT / "data/raw/agent_arena/outcomes/train-00000.parquet")
    outcomes = outcomes[outcomes["signal"] == "task_outcome_explicit"]
    keys = ["session_id", "node_id"]
    answers = table[keys].merge(outcomes[[*keys, "score"]], on=keys, how="left", validate="1:1")
    human = answers["score"].to_numpy(dtype=float)
    if not np.isin(human, (0, 1)).all():
        raise SystemExit("some session has no yes or no")
    return table, human


def made_up(table: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Invented judge scores that see through the invented answers a little."""
    truth = rng.normal(size=len(table))
    for name, noise in (("person", 2.0), ("agent", 3.0), ("both", 1.8)):
        shared = truth + noise * rng.normal(size=len(table))
        for question in ("done", "yes"):
            table[f"{name} {question}"] = shared + 0.5 * rng.normal(size=len(table))
    table["truth"] = truth
    return table


def some_draws(
    table: pd.DataFrame, human: Array, group: Groups, task: tuple[int, int]
) -> list[dict[str, float]]:
    """Bootstrap samples of whole people. Everything is learned again in each sample."""
    rng = np.random.default_rng([SEED, task[0]])
    people = pd.factorize(table["user_pseudonym"])[0].astype(np.int64)
    columns = {c: table[c].to_numpy(dtype=float) for parts in SETUPS.values() for c in parts}
    counts = bootstrap_weights(people, task[1], rng).astype(float)
    return [savings(columns, SETUPS, human, group, w) for w in counts]


def row(value: float, draws: pd.Series, level: float) -> dict[str, float]:
    reach = float(norm.ppf(0.5 + level / 2)) * float(draws.std(ddof=1))
    low, middle, high = np.exp([value - reach, value, value + reach]).round(4).tolist()
    return {"value": middle, "low": low, "high": high}


def main(option: str) -> None:
    if option == "--rehearsal":
        rng = np.random.default_rng(0)
        table = made_up(pd.read_csv(SAVED / "sessions.csv"), rng)
        human = np.asarray(table["truth"] + rng.normal(size=len(table)) > -1.35, dtype=np.float64)
    else:
        table, human = load()
    if option == "--shuffled":
        human = np.random.default_rng(0).permutation(human)
    group = pd.factorize(table["model"], sort=True)[0].astype(np.int64)
    columns = {c: table[c].to_numpy(dtype=float) for parts in SETUPS.values() for c in parts}
    log = savings(columns, SETUPS, human, group, np.ones(len(human)))
    parts = 40
    with ProcessPoolExecutor(WORKERS) as pool:
        waiting = [
            pool.submit(some_draws, table, human, group, (i, DRAWS // parts)) for i in range(parts)
        ]
        draws = pd.DataFrame([one for w in waiting for one in w.result()])

    def against(pairs: dict[str, tuple[str, str]], level: float) -> dict[str, dict[str, float]]:
        return {
            name: row(log[a] - log[b], draws[a] - draws[b], level) for name, (a, b) in pairs.items()
        }

    result = {
        "sessions": len(table),
        "people": int(table["user_pseudonym"].nunique()),
        "agents": int(table["model"].nunique()),
        "share of yes": round(float(human.mean()), 4),
        "main": against(MAIN, 0.975),
        "description": against(DESCRIPTION, 0.95),
        "τ": {name: row(log[name], draws[name], 0.95) for name in log},
    }
    print(json.dumps(result, indent=1, ensure_ascii=False))
    if option:
        return
    text = json.dumps(result, indent=2, ensure_ascii=False)
    (SAVED / "result.json").write_text(text + "\n")
    draws.round(5).to_csv(SAVED / "draws.csv", index=False)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
