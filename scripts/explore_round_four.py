"""Fourth and fifth study, after the result: try to break it, and look for reasons.

    python scripts/explore_round_four.py

Reads   the data and the saved answers of both studies
Writes  results/agents/exploratory.json, by_agent.csv; results/choosing/exploratory.json

None of this was planned. The numbers are ideas for later, not findings.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.special import expit

import run_agents
import run_choosing
import run_modern_judge
from judgecommittee.agents import predictions, saving
from judgecommittee.choosing import limit, logistic, rate
from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights

ROOT = Path(__file__).parents[1]
SEED, DRAWS = 20261228, 1000
READINGS = {name: run_agents.SETUPS[name] for name in list(run_agents.SETUPS)[:4]}
ARENA = ROOT / "data" / "raw" / "agent_arena"


def right_order(score: Array, yes: Array, group: NDArray[np.int64], weights: Array) -> float:
    """Take a happy and an unhappy person with the same agent. How often is the happy one higher?"""
    won, total = 0.0, 0.0
    for g in np.unique(group):
        up, down = (group == g) & (yes == 1), (group == g) & (yes == 0)
        both = weights[up][:, None] * weights[down][None, :]
        gap = score[up][:, None] - score[down][None, :]
        won += float((both * ((gap > 0) + 0.5 * (gap == 0))).sum())
        total += float(both.sum())
    return won / total


def order_of_agents(rows: pd.DataFrame, rng: np.random.Generator) -> dict[str, object]:
    """Who sorts the 32 agents better, 47 people or the judge that read the same 47 sessions?

    Both are compared with what people said in the sessions that we did not draw. The intervals
    come from drawing the 32 agents again.
    """
    truth = rows["yes in other sessions"].to_numpy()
    witnesses = {
        "47 people": rows["yes in the sample"].to_numpy(),
        "judge, person": rows["judge, person"].to_numpy(),
        "judge, agent": rows["judge, agent"].to_numpy(),
        "judge, both": rows["judge, both"].to_numpy(),
    }

    def look(i: NDArray[np.int64]) -> list[float]:
        found = [float(np.corrcoef(w[i], truth[i])[0, 1]) for w in witnesses.values()]
        return [*found, found[-1] - found[0]]

    value = look(np.arange(len(rows)))
    draws = np.array([look(rng.integers(0, len(rows), len(rows))) for _ in range(5000)])
    names = [*witnesses, "judge, both, minus 47 people"]
    return {
        name: [round(v, 3), *middle(draws[:, i])]
        for i, (name, v) in enumerate(zip(names, value, strict=True))
    }


def middle(draws: Array) -> list[float]:
    return [round(float(v), 4) for v in np.quantile(draws, (0.025, 0.975), axis=0)]


def agents() -> tuple[dict[str, object], pd.DataFrame]:
    table, yes = run_agents.load()
    group = pd.factorize(table["model"], sort=True)[0].astype(np.int64)
    people = pd.factorize(table["user_pseudonym"])[0].astype(np.int64)
    rng = np.random.default_rng(SEED)
    counts = bootstrap_weights(people, DRAWS, rng).astype(float)
    ones = np.ones(len(yes))
    columns = {n: table[parts].to_numpy(dtype=float) for n, parts in READINGS.items()}

    parts = [
        pd.read_parquet(f, columns=["session_id", "languages"])
        for f in sorted((ARENA / "sessions").glob("*.parquet"))
    ]
    spoken = pd.concat(parts).set_index("session_id").loc[table["session_id"], "languages"]
    english = np.array([len(x) > 0 and x[0] == "en" for x in spoken])
    clicked_at_once = (table["click"] == table["node_id"]).to_numpy()
    messages = np.expm1(table["messages"].to_numpy()).round().astype(int)
    slices: dict[str, NDArray[np.bool_]] = {
        "all": messages > 0,
        "1 message": messages == 1,
        "2 to 5 messages": (messages > 1) & (messages < 6),
        "6 messages or more": messages > 5,
        "English": english,
        "other languages": ~english,
        "text not changed by the repair": clicked_at_once,
        "text cut at an earlier click": ~clicked_at_once,
    }

    def look(w: Array) -> dict[tuple[str, str, str], float]:
        found = {}
        for name, x in columns.items():
            score = predictions(x, yes, group, w)
            for part, keep in slices.items():
                a, b, c, d = score[keep], yes[keep], group[keep], w[keep]
                found[part, name, "τ"] = saving(a, b, c, d)
                found[part, name, "right order"] = right_order(a, b, c, d)
        return found

    value = look(ones)
    draws = pd.DataFrame([look(w) for w in counts])
    by_slice: dict[str, object] = {}
    for part, keep in slices.items():
        by_slice[part] = {
            "sessions": int(keep.sum()),
            "share of yes": round(float(yes[keep].mean()), 4),
            **{
                f"{name}, {what}": [
                    round(value[part, name, what], 4),
                    *middle(draws[part, name, what].to_numpy()),
                ]
                for name in columns
                for what in ("τ", "right order")
            },
            "person instead of agent, τ ratio": [
                round(value[part, "only the person", "τ"] / value[part, "only the agent", "τ"], 4),
                *middle(
                    (
                        draws[part, "only the person", "τ"] / draws[part, "only the agent", "τ"]
                    ).to_numpy()
                ),
            ],
        }

    everyone = pd.read_parquet(ARENA / "outcomes" / "train-00000.parquet")
    everyone = everyone[everyone["signal"] == "task_outcome_explicit"]
    models = pd.concat(
        pd.read_parquet(f, columns=["session_id", "model"])
        for f in sorted((ARENA / "sessions").glob("*.parquet"))
    )
    drawn = pd.read_csv(ROOT / "results/agents/sessions.csv")["session_id"]
    others = everyone[~everyone["session_id"].isin(drawn)].merge(models, on="session_id")
    others["mean"] = others.groupby("model")["score"].transform("mean")
    others["off"] = others["score"] - others["mean"]
    share = others.groupby("model")["score"].agg(["mean", "size"])
    # The answers within one session are alike, so the noise is counted per session.
    per_session = others.groupby(["model", "session_id"])["off"].sum() ** 2
    noise = per_session.groupby("model").sum() / share["size"] ** 2
    judged = table.assign(yes=yes).groupby("model")
    rows = pd.DataFrame(
        {
            "company": judged["model_organization"].first(),
            "yes in the sample": judged["yes"].mean(),
            "sessions read": judged["yes"].size(),
            "yes in other sessions": share["mean"],
            "other answers": share["size"],
            "noise of the other answers": noise,
            **{f"judge, {h}": judged[f"{h} yes"].mean() / 100 for h in ("person", "agent", "both")},
        }
    )
    own = table["model_organization"].to_numpy() == "Anthropic"

    def favour(w: Array) -> list[float]:
        gap = table["both yes"].to_numpy(dtype=float) / 100 - yes
        judge = table["both yes"].to_numpy(dtype=float) / 100
        return [
            float(np.average(x[own], weights=w[own]) - np.average(x[~own], weights=w[~own]))
            for x in (judge, yes, gap)
        ]

    favours = np.array([favour(w) for w in counts])
    names = ("judge", "people", "judge more than people")
    result: dict[str, object] = {
        "slices": by_slice,
        "order of the 32 agents, correlation with sessions not drawn": order_of_agents(rows, rng),
        "agents of Anthropic minus others": {
            name: [round(v, 4), *middle(favours[:, i])]
            for i, (name, v) in enumerate(zip(names, favour(ones), strict=True))
        },
        "average": {
            "people": round(float(yes.mean()), 4),
            **{
                f"judge, {h}": round(float(table[f"{h} yes"].mean()), 2) for h in ("person", "both")
            },
        },
    }
    return result, rows.round(6)


def choosing() -> dict[str, object]:
    data = run_choosing.load()
    each = pd.read_csv(ROOT / "results/choosing/by_chatbot.csv")
    sure = np.concatenate(
        [
            run_choosing.grade_chatbot(data.votes, c, np.ones(len(data.votes))).chance
            for c in data.chatbots
        ]
    )
    sure = np.maximum(sure, 1 - sure)

    def average(values: pd.Series) -> float:
        return round(float(np.exp(np.log(values).mean())), 4)

    reading, _ = run_modern_judge.load()
    votes, sample = reading.votes, reading.sample
    x = np.column_stack([reading.columns["vote"], reading.columns["full"]])
    logs = []
    for chatbot in data.chatbots:
        side = (votes.model_1 == chatbot).astype(float) - (votes.model_2 == chatbot)
        learn, mine = sample & (side == 0), sample & (side != 0)
        yes = (votes.human > 0).astype(float)
        b = logistic(x[learn], yes[learn], np.ones(learn.sum()), penalty=1.0)
        p = expit(x[learn] @ b)
        own = side[mine] * (x[mine] @ b)
        g = run_choosing.Graded(
            (votes.human[mine] * side[mine] > 0).astype(float),
            own,
            expit(own),
            rate(expit(own), float(np.sqrt(p * (1 - p)).mean())),
            np.ones(mine.sum()),
        )
        logs.append(run_choosing.both_ways(g))
    opus = np.exp(np.mean(logs, axis=0))
    return {
        "best judge, by chance": average(each["best judge"]),
        "committee, by chance": average(each["by chance"]),
        "committee, chosen": average(each["chosen"]),
        "promised by the judges": average(each["promised"]),
        "limit τ² / (4b(1 - b))": average(
            pd.Series(
                [limit(t, b) for t, b in zip(each["by chance"], each["win rate"], strict=True)]
            )
        ),
        "hidden votes: error by chance / chosen": average(
            each["error by chance"] / each["error chosen"]
        ),
        "hidden votes: 95% intervals that contain the truth": {
            "by chance": round(float(each["interval by chance"].mean()), 4),
            "chosen": round(float(each["interval chosen"].mean()), 4),
        },
        "share of pairs, by how sure the committee is": {
            f"{low:.0%} to {high:.0%}": round(float(((sure >= low) & (sure < high)).mean()), 3)
            for low, high in ((0.5, 0.6), (0.6, 0.7), (0.7, 0.8), (0.8, 0.9), (0.9, 1.01))
        },
        "Opus with two questions on 1,500 pairs": {
            "by chance": round(float(opus[0]), 4),
            "chosen": round(float(opus[1]), 4),
        },
    }


def main() -> None:
    found, rows = agents()
    for folder, result in (("agents", found), ("choosing", choosing())):
        text = json.dumps(result, indent=1, ensure_ascii=False)
        print(text)
        (ROOT / "results" / folder / "exploratory.json").write_text(text + "\n")
    print(rows.sort_values("yes in other sessions").head(3).to_string())
    rows.to_csv(ROOT / "results/agents/by_agent.csv", index_label="agent")


if __name__ == "__main__":
    main()
