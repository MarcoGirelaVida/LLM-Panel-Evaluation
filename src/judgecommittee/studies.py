"""Exploratory studies: why does the committee stop where it stops, and what could go further?

None of them is preregistered. They appear on the panel's Experiments page.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from judgecommittee import blocks
from judgecommittee.blocks import Block
from judgecommittee.data import RAW, mtbench_table
from judgecommittee.engine import Outcome
from judgecommittee.estimators import Array, saving_factor
from judgecommittee.experiments import Run, experiment, interval
from judgecommittee.theory import AGREEMENT_FOR_TWICE, second_person

BEST = "gpt-4-1106-preview"
WORTH = "what 100 human votes are worth"
TWICE = (200.0, "twice the data")
EVERYTHING = ("checklist", "layout", "opponent")


def paired(a: Outcome, b: Outcome) -> dict[str, float | None]:
    """How many times more votes `a` saves than `b`, with its interval.

    Both must grade the same chatbots on the same pairs. Then they also share the bootstrap samples,
    so the interval is about the difference and not about the luck of the questions.
    """
    if a.chatbots != b.chatbots:
        raise ValueError("The two setups don't grade the same chatbots")
    draws = None
    if a.draws_tau is not None and b.draws_tau is not None:
        draws = a.draws_tau / b.draws_tau
    return Outcome.average(a.tau / b.tau, draws)


def in_words(gain: dict[str, float | None]) -> str:
    def percent(x: float | None) -> str:
        return f"{100 * ((x or 1) - 1):+.1f}%"

    if gain["low"] is None:
        return percent(gain["value"])
    return (
        f"{percent(gain['value'])}, 95% interval {percent(gain['low'])} to {percent(gain['high'])}"
    )


@experiment("What else could a judge tell us?", uses_setup=False, minutes=0.3)
def extra_information(run: Run, draws: int = 400) -> list[Block]:
    """A vote only says which answer is better. Does it help to ask more, or to use what is known
    anyway? Compares 32 votes with one GPT-4 vote plus its 22-point checklist, the layout of the
    answers and the opponent. All weights are learned with ridge on the other chatbots' pairs."""
    everybody = replace(run.setup, members="best", k=32, voting="ridge", length=False)
    alone = replace(everybody, members="chosen", chosen=(BEST,))
    setups = [
        ("GPT-4: its vote", alone, ()),
        ("GPT-4: vote and checklist", alone, ("checklist",)),
        ("GPT-4: all extra information", alone, EVERYTHING),
        ("32 judges: their votes", everybody, ()),
        ("32 judges and the opponent", everybody, ("opponent",)),
        ("32 judges and the layout", everybody, ("layout",)),
        ("32 judges and the checklist", everybody, ("checklist",)),
        ("32 judges: all extra information", everybody, EVERYTHING),
    ]
    found: dict[str, Outcome] = {}
    for i, (name, setup, extras) in enumerate(setups):
        found[name] = run.engine.run(replace(setup, extras=extras), draws, run.stop)
        run.progress(i + 1, len(setups), name)
    rows = [
        {
            "label": name,
            "role": "baseline" if name.startswith("GPT-4") else "committee",
            **interval(o.committee, 100),
        }
        for name, o in found.items()
    ]
    votes = found["32 judges: their votes"]
    one, best = found["GPT-4: vote and checklist"], found["32 judges: all extra information"]
    return [
        blocks.text(
            "One good judge with a checklist against 32 judges with one vote each: "
            f"{in_words(paired(one, votes))}. All extra information on top of the 32 votes: "
            f"{in_words(paired(best, votes))}."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, TWICE),
        blocks.table(
            "Compared with the votes of all 32 judges",
            ["information", "gain", "low", "high"],
            [[name, *paired(o, votes).values()] for name, o in found.items() if o is not votes],
        ),
    ]


# How often each of two experts agrees with the crowd, in two samples of about 160 Chatbot Arena
# pairs each: table "agreement-rate" in Chiang et al. (2024), arXiv 2403.04132.
EXPERTS = (0.728, 0.738, 0.778, 0.831)


@experiment("Why not twice the data?", uses_setup=False, minutes=0.2)
def why_not_twice(run: Run) -> list[Block]:
    """Splits one human vote into what the judges predict and what they miss. For twice the data
    they must predict half of it. Part of the rest is noise: another person may vote differently."""
    everybody = replace(run.setup, members="best", k=32, voting="ridge", length=False, extras=())
    votes = run.engine.run(everybody)
    run.progress(1, 2, "32 judges")
    more = run.engine.run(replace(everybody, extras=EVERYTHING))
    run.progress(2, 2, "extra information")

    def share(value: float | None) -> float:
        """The share of a human vote that is predicted: R² = 1 - 1/τ."""
        return 100 * (1 - 1 / (value or 1))

    best, committee, extras = (
        share(x)
        for x in (votes.baseline["value"], votes.committee["value"], more.committee["value"])
    )
    noise = [
        (
            f"If two people agree on {100 * a:.0f}%",
            f"{100 / (2 - 2 * a):.0f}",
            f"is the most that anybody can reach. {200 - 200 * a:.0f}% of a vote is noise",
        )
        for a in (0.70, 0.75, 0.80, 0.85)
    ]
    people: list[dict[str, Any]] = [
        {
            "label": f"an expert who agrees on {100 * a:.0f}%",
            "role": "plain",
            "value": 100 * (second_person(a) or 1),
        }
        for a in EXPERTS
    ]
    machines = [
        {"label": name, "role": role, "value": 100 / (1 - r2 / 100)}
        for name, role, r2 in (
            ("best single judge", "baseline", best),
            ("32 judges", "committee", committee),
            ("32 judges and extra information", "committee", extras),
        )
    ]
    data = run.engine.data.votes
    agreement = max(float((v == data.human).mean()) for v in data.judges.T)
    return [
        blocks.text(
            f"All 32 judges together predict {committee:.0f}% of the variation of a human vote. "
            f"Twice the data needs 50%. The best judge alone gives {best:.0f}%, and with all extra "
            f"information it is {extras:.0f}%."
        ),
        blocks.split(
            "What one human vote is made of",
            [
                ("best single judge", best),
                ("the other 31 judges", committee - best),
                ("extra information", extras - committee),
                ("not predicted: missed, or noise of one person", 100 - extras),
            ],
            "Shares of the variance of the human vote on the pairs of one chatbot.",
            (50, "needed for twice the data"),
        ),
        blocks.text(
            "How much of the last part is noise? Our data has one vote per pair, so it can't tell. "
            "In a published check of Chatbot Arena votes, experts agreed with the crowd on 73 to "
            "83% of the pairs (Chiang et al. 2024). This is what different values would mean, if "
            "half of the answers win."
        ),
        blocks.numbers(noise),
        blocks.text(
            "Is doubling a fair demand? A yes/no judge must agree with people on at least "
            f"{100 * AGREEMENT_FOR_TWICE:.0f}% of the pairs to double the data. Our best judge "
            f"agrees on {100 * agreement:.0f}%. Even a second person as the judge would hardly do "
            "it:"
        ),
        blocks.bars(
            "What 100 human votes are worth, by who judges",
            people + machines,
            WORTH,
            100,
            TWICE,
            "Experts: from their agreement with the crowd in Chiang et al. (2024), if half of the "
            "answers win. Judges: measured on our data.",
        ),
    ]


@experiment("Strong and weak chatbots", minutes=0.1)
def strong_and_weak(run: Run, draws: int = 400) -> list[Block]:
    """Dorner et al. (2025) prove that a judge can't save more than twice the data if it is no
    better than the graded model. So do strong chatbots save less? Uses the setup of the Lab."""
    outcome = run.engine.run(run.setup, draws, run.stop)
    points = [
        {"label": name, "x": float(100 * w), "y": float(100 * t)}
        for name, w, t in zip(outcome.chatbots, outcome.win_rate, outcome.tau, strict=True)
    ]
    correlation = _rank_correlation(outcome.win_rate, outcome.tau)
    covered = 0
    for name, win_rate in zip(outcome.chatbots, outcome.win_rate, strict=True):
        own = run.engine.data.votes.seen_from(name)
        covered += max((v == own.human).mean() for v in own.judges.T) <= win_rate
    order = np.argsort(outcome.win_rate)
    half = len(order) // 2
    rows = []
    for name, chosen in (("the weaker half", order[:half]), ("the stronger half", order[half:])):
        some = None if outcome.draws_tau is None else outcome.draws_tau[:, chosen]
        average = Outcome.average(outcome.tau[chosen], some)
        rows.append({"label": name, "role": "committee", **interval(average, 100)})
    return [
        blocks.text(
            f"Rank correlation between win rate and saving over {len(points)} chatbots: "
            f"{correlation:+.2f}. Close to -1 would mean that strong chatbots save less, and 0 "
            "that there is no relation. The proof only covers chatbots that win at least as often "
            f"as the judge agrees with people. With the best judge for each chatbot, that is "
            f"{covered} of {len(points)}. No proof keeps the others below twice the data."
        ),
        blocks.bars("Weak against strong chatbots", rows, WORTH, 100, TWICE),
        blocks.dots(
            "Every chatbot", points, "how often the chatbot wins (%)", WORTH, "Points: committee."
        ),
    ]


def _rank_correlation(a: Array, b: Array) -> float:
    ranks_a, ranks_b = (np.argsort(np.argsort(v)) for v in (a, b))
    return float(np.corrcoef(ranks_a, ranks_b)[0, 1])


# --- MT-Bench: why is the published saving so much larger there? ----------------------------------

MTBENCH_CHATBOTS = (
    "gpt-4",
    "claude-v1",
    "gpt-3.5-turbo",
    "vicuna-13b-v1.2",
    "alpaca-13b",
    "llama-13b",
)


def mtbench_variants(
    votes: Sequence[Sequence[float]], gpt4: Array, side: Array
) -> dict[str, float]:
    """τ of GPT-4 for one chatbot, for different ways to treat undecided pairs and several votes.

    votes   for every pair the votes of all experts (+1, -1, or 0 for undecided)
    gpt4    GPT-4's vote
    side    +1 if the chatbot gave answer A, else -1
    """
    majority = np.array([np.sign(sum(v)) for v in votes]) * side
    judge = gpt4 * side
    decided, both = majority != 0, (majority != 0) & (judge != 0)
    rng = np.random.default_rng(0)
    single: dict[str, list[float]] = {"both": [], "human": [], "all": []}
    for _ in range(200):  # draw one of the experts for every pair, many times
        one = np.array([v[int(rng.integers(len(v)))] for v in votes]) * side
        single["both"].append(
            saving_factor(one[(one != 0) & (judge != 0)], judge[(one != 0) & (judge != 0)])
        )
        single["human"].append(saving_factor(one[one != 0], judge[one != 0]))
        single["all"].append(saving_factor(one, judge))
    return {
        "majority of experts, undecided pairs dropped": saving_factor(majority[both], judge[both]),
        "one expert, undecided pairs dropped": float(np.mean(single["both"])),
        "majority, only GPT-4's undecided pairs kept": saving_factor(
            majority[decided], judge[decided]
        ),
        "one expert, only GPT-4's undecided pairs kept": float(np.mean(single["human"])),
        "one expert, all pairs kept": float(np.mean(single["all"])),
    }


@experiment("Why does MT-Bench look better?", uses_setup=False, minutes=0.1)
def mtbench(run: Run) -> list[Block]:
    """Dorner et al. (2025) report that GPT-4 nearly doubles the votes for some chatbots on
    MT-Bench. They take the majority of several experts and drop every pair on which the experts or
    GPT-4 are undecided. What remains if one of these choices changes?"""
    if not (RAW / "mtbench_human.parquet").exists():
        return [blocks.text("This study needs the MT-Bench files. Run `pixi run data` first.")]
    pairs = mtbench_table()
    rows: dict[str, dict[str, float]] = {}
    for i, name in enumerate(MTBENCH_CHATBOTS):
        own = pairs[(pairs["model_a"] == name) | (pairs["model_b"] == name)]
        side = np.where(own["model_a"] == name, 1.0, -1.0)
        rows[name] = mtbench_variants(own["experts"].tolist(), own["gpt4"].to_numpy(), side)
        run.progress(i + 1, len(MTBENCH_CHATBOTS), name)
    variants = list(rows[MTBENCH_CHATBOTS[0]])
    average = {v: float(np.exp(np.mean([np.log(r[v]) for r in rows.values()]))) for v in variants}
    arena = run.engine.run(replace(run.setup, voting="average", members="best", k=1))
    bars: list[dict[str, Any]] = [
        {"label": v, "role": "committee", "value": 100 * average[v]} for v in variants
    ]
    bars.append(
        {
            "label": "best judge on our data",
            "role": "baseline",
            "value": 100 * (arena.baseline["value"] or 1),
        }
    )
    dropped = float((pairs["experts"].map(sum) * pairs["gpt4"] == 0).mean())
    return [
        blocks.text(
            f"{100 * dropped:.0f}% of the pairs are undecided and are dropped in the published "
            "numbers, which leaves the easier ones. With one expert per pair and no pair dropped, "
            f"the average falls from {100 * average[variants[0]]:.0f} to "
            f"{100 * average[variants[-1]]:.0f}."
        ),
        blocks.bars("GPT-4 as a judge, average over six chatbots", bars, WORTH, 100, TWICE),
        blocks.table(
            "Every chatbot (saving factor τ)",
            ["chatbot", *variants],
            [[name, *r.values()] for name, r in rows.items()],
        ),
    ]
