"""Exploratory studies: why does the committee stop where it stops, and what could go further?

None of them is preregistered. They appear on the panel's Experiments page.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from judgecommittee import blocks
from judgecommittee.blocks import Block
from judgecommittee.data import RAW, mtbench_table
from judgecommittee.engine import Outcome
from judgecommittee.estimators import Array
from judgecommittee.experiments import Run, experiment, interval
from judgecommittee.theory import AGREEMENT_FOR_TWICE, saving_from_agreement

BEST = "gpt-4-1106-preview"
WORTH = "what 100 human votes are worth"
TWICE = (200.0, "twice the data")
EVERYTHING = ("checklist", "layout", "opponent")


def paired(a: Outcome, b: Outcome) -> dict[str, float | None]:
    """How many times more a human vote is worth with `a` than with `b`, with its interval.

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
            "GPT-4's vote and checklist, compared with the votes of 32 judges: "
            f"{in_words(paired(one, votes))}. That is one of seven comparisons in the table, so "
            "read an interval that ends close to zero as “about as good”. All extra information on "
            f"top of the 32 votes: {in_words(paired(best, votes))}. The checklist also costs more: "
            "it takes several more questions to GPT-4 for every pair."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, TWICE),
        blocks.table(
            "Compared with the votes of all 32 judges",
            ["information", "gain", "low", "high"],
            [[name, *paired(o, votes).values()] for name, o in found.items() if o is not votes],
        ),
    ]


# A check in which experts voted again on Chatbot Arena pairs: Chiang et al. (2024), arXiv
# 2403.04132, tables "agreement-rate" and "gpt-4-turbo-win-rate". 160 pairs per opponent.
# opponent: (win rate of GPT-4-Turbo by the crowd, {judge: (its win rate by the judge, agreement)})
ARENA_CHECK = {
    "GPT-3.5": (
        0.763,
        {"expert 1": (0.825, 0.738), "expert 2": (0.894, 0.831), "GPT-4": (0.794, 0.756)},
    ),
    "Llama-2-13b": (
        0.812,
        {"expert 1": (0.894, 0.728), "expert 2": (0.869, 0.778), "GPT-4": (0.788, 0.756)},
    ),
}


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
    check: list[dict[str, Any]] = [
        {
            "label": f"{judge}, pairs against {opponent}",
            "role": "baseline" if judge == "GPT-4" else "plain",
            "value": 100 * saving_from_agreement(agreement, win_rate, judge_win_rate),
        }
        for opponent, (win_rate, judges) in ARENA_CHECK.items()
        for judge, (judge_win_rate, agreement) in judges.items()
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
            "This is what different values would mean, if half of the answers win."
        ),
        blocks.numbers(noise),
        blocks.text(
            "Is doubling a fair demand? A yes/no judge must agree with people on at least "
            f"{100 * AGREEMENT_FOR_TWICE:.0f}% of the pairs to double the data, and on more if one "
            f"side wins most of the time. Our best judge agrees on {100 * agreement:.0f}%. In a "
            "published check where experts voted again on Arena pairs, the experts would not have "
            "doubled the data either:"
        ),
        blocks.bars(
            "What 100 votes of the crowd are worth, with an expert or GPT-4 as the judge",
            check,
            WORTH,
            100,
            TWICE,
            "From two tables in Chiang et al. (2024). 160 pairs per opponent, so every value is "
            "uncertain. All pairs grade GPT-4-Turbo, which wins about 80% of them.",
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
            f"{covered} of {len(points)}. For the others, a committee could pass twice the data "
            "without contradicting the proof."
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

ONE_EXPERT_DECIDED = "one expert, only GPT-4's undecided pairs kept"  # the closest to our own data


def weighted_saving(human: Array, judge: Array, weight: Array) -> float:
    """τ = 1 / (1 - ρ²), where every row counts `weight` times."""
    w = weight / weight.sum()
    h, j = human - w @ human, judge - w @ judge
    spread = (w @ h**2) * (w @ j**2)
    return float(1 / (1 - (w @ (h * j)) ** 2 / spread)) if spread > 0 else 1.0


def mtbench_variants(
    votes: Sequence[Sequence[float]], gpt4: Array, side: Array, weight: Array | None = None
) -> dict[str, float]:
    """τ of GPT-4 for one chatbot, for different ways to treat undecided pairs and several votes.

    votes   for every pair the votes of all experts (+1, -1, or 0 for undecided)
    gpt4    GPT-4's vote
    side    +1 if the chatbot gave answer A, else -1
    weight  how often the pair counts (for the bootstrap)

    "One expert" is a random one of the pair's experts. Instead of drawing one many times, every
    expert's vote counts as a row with weight 1 / (number of experts), which gives the average.
    """
    weight = np.ones(len(gpt4)) if weight is None else weight
    experts = np.array([len(v) for v in votes])
    pair = np.repeat(np.arange(len(votes)), experts)
    judge, majority = gpt4 * side, np.array([np.sign(sum(v)) for v in votes]) * side
    one, share = np.concatenate([np.asarray(v) for v in votes]) * side[pair], weight / experts

    def by_majority(keep: Any) -> float:
        return weighted_saving(majority[keep], judge[keep], weight[keep])

    def by_one(keep: Any) -> float:
        return weighted_saving(one[keep], judge[pair][keep], share[pair][keep])

    return {
        "majority of experts, undecided pairs dropped": by_majority((majority != 0) & (judge != 0)),
        "one expert, undecided pairs dropped": by_one((one != 0) & (judge[pair] != 0)),
        "majority, only GPT-4's undecided pairs kept": by_majority(majority != 0),
        ONE_EXPERT_DECIDED: by_one(one != 0),
        "one expert, all pairs kept": by_one(slice(None)),
    }


@experiment("Why does MT-Bench look better?", uses_setup=False, minutes=0.1)
def mtbench(run: Run, draws: int = 400) -> list[Block]:
    """Dorner et al. (2025) report that GPT-4 nearly doubles the votes for some chatbots on
    MT-Bench. They take the majority of several experts and drop every pair on which the experts or
    GPT-4 are undecided. What remains if one of these choices changes?"""
    if not (RAW / "mtbench_human.parquet").exists():
        return [blocks.text("This study needs the MT-Bench files. Run `pixi run data` first.")]
    pairs = mtbench_table()
    questions, question = np.unique(pairs["question_id"], return_inverse=True)
    rng = np.random.default_rng(0)
    # Row 0: every question once. The others: whole questions drawn with replacement.
    counts = np.vstack(
        [
            np.ones(len(questions)),
            rng.multinomial(len(questions), [1 / len(questions)] * len(questions), draws),
        ]
    ).astype(np.float64)
    results: list[Array] = []  # chatbots × draws × variants
    for i, name in enumerate(MTBENCH_CHATBOTS):
        chosen = ((pairs["model_a"] == name) | (pairs["model_b"] == name)).to_numpy()
        own = pairs[chosen]
        side = np.where(own["model_a"] == name, 1.0, -1.0)
        experts, gpt4 = own["experts"].tolist(), own["gpt4"].to_numpy()
        found = [mtbench_variants(experts, gpt4, side, c[question[chosen]]) for c in counts]
        variants = list(found[0])
        results.append(np.array([list(f.values()) for f in found]))
        run.progress(i + 1, len(MTBENCH_CHATBOTS), name)
    taus = np.array(results)
    average = {v: Outcome.average(taus[:, 0, k], taus[:, 1:, k].T) for k, v in enumerate(variants)}
    arena = run.engine.run(replace(run.setup, voting="average", members="best", k=1), draws)
    bars: list[dict[str, Any]] = [
        {"label": v, "role": "committee", **interval(average[v], 100)} for v in variants
    ]
    bars.append(
        {
            "label": "best judge on our data",
            "role": "baseline",
            **interval(arena.baseline, 100),
        }
    )
    dropped = float((pairs["experts"].map(sum) * pairs["gpt4"] == 0).mean())
    first, last = average[variants[0]]["value"] or 1, average[variants[-1]]["value"] or 1
    return [
        blocks.text(
            f"{100 * dropped:.0f}% of the pairs are undecided and are dropped in the published "
            "numbers, which leaves the easier ones. With one expert per pair and no pair dropped, "
            f"the average falls from {100 * first:.0f} to {100 * last:.0f}."
        ),
        blocks.bars(
            "GPT-4 as a judge, average over six chatbots",
            bars,
            WORTH,
            100,
            TWICE,
            f"Our data has no undecided human votes, so compare it with “{ONE_EXPERT_DECIDED}”.",
        ),
        blocks.table(
            "Every chatbot (saving factor τ)",
            ["chatbot", *variants],
            [[n, *taus[i, 0].tolist()] for i, n in enumerate(MTBENCH_CHATBOTS)],
        ),
    ]


# --- The second and the third study: their saved results ------------------------------------------

RESULTS = RAW.parents[1] / "results"


def _saved(name: str) -> Any:
    """A result that a script has written. Nothing is computed again here."""
    path = RESULTS / name
    if not path.exists():
        raise ValueError(f"{path.name} is missing. The scripts in scripts/ write it")
    return json.loads(path.read_text())


def _worth(rows: dict[str, Any], names: dict[str, tuple[str, str]]) -> list[dict[str, Any]]:
    """Bars for some saved values of τ. names: saved name -> (label, role)."""
    return [
        {
            "label": label,
            "role": role,
            **interval({k: rows[name][k] for k in ("value", "low", "high")}, 100),
        }
        for name, (label, role) in names.items()
    ]


def _comparisons(title: str, rows: dict[str, Any], note: str) -> Block:
    return blocks.table(
        title,
        ["comparison", "ratio", "low", "high"],
        [[name, r["value"], r["low"], r["high"]] for name, r in rows.items()],
        note,
    )


@experiment("Saved: more questions, or more judges?", uses_setup=False, minutes=0.01)
def second_study(run: Run) -> list[Block]:
    """The second study, on other data (MultiPref, 599 pairs with four human votes each). Is it
    better to ask one judge a checklist of seven questions, or to ask more judges one question?
    Shows the saved result of scripts/run_more_questions.py. The plan is docs/AI/pilot/plan-2.md."""
    result, more = _saved("more_questions/result.json"), _saved("more_questions/exploratory.json")
    main = result["main"]
    tau = result["description"]
    rows = _worth(
        tau,
        {
            "τ gpt-4-turbo, one question": ("GPT-4 Turbo, one question", "plain"),
            "τ haiku, one question": ("Haiku, one question", "plain"),
            "τ haiku, checklist": ("Haiku, checklist", "committee"),
            "τ sonnet, one question": ("Sonnet, one question", "plain"),
            "τ sonnet, checklist": ("Sonnet, checklist", "committee"),
            "τ opus, one question": ("Opus, one question", "plain"),
            "τ opus, checklist": ("Opus, checklist", "committee"),
            "τ all judges, one question": ("all four judges, one question", "baseline"),
            "τ everything": ("all judges, all answers", "baseline"),
        },
    )
    limit = 100 * tau["τ limit"]["value"]
    return [
        blocks.text(
            f"A checklist makes a judge better: {in_words_97(main['checklist gain'])} per human "
            "vote, as planned. One judge with a checklist against four judges with one question: "
            f"{in_words_97(main['best judge with checklist against all judges'])}, so no clear "
            "difference, but it takes one reading instead of four."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, (limit, "a perfect judge")),
        _comparisons(
            "Why does the checklist help? (looked up afterwards, not planned)",
            more["second dataset"]["comparisons"],
            "“Full” is the question which answer gives more of what the person needs. “Length” "
            "is the free word count.",
        ),
    ]


@experiment("Saved: one judge of today against 32 old ones", uses_setup=False, minutes=0.01)
def third_study(run: Run) -> list[Block]:
    """The third study, on 1,500 pairs of our dataset. Claude Opus 5.6 answers two questions: which
    answer is better, and which gives more of what the person needs? Shows the saved result of
    scripts/run_modern_judge.py. The plan is docs/AI/pilot/plan-3.md. To try it yourself, choose
    "Claude Opus 5.6" under "Extra information" in the Lab."""
    result, more = _saved("modern_judge/result.json"), _saved("modern_judge/exploratory.json")
    old, second = result["main"].values()
    rows = _worth(
        result["τ"],
        {
            "words alone": ("word count alone", "plain"),
            "GPT-4 Turbo": ("GPT-4 Turbo (2023), one vote", "plain"),
            "32 old judges": ("32 old judges (2023)", "baseline"),
            "Opus, one vote": ("Opus, one vote", "committee"),
            "Opus, vote and words": ("Opus, vote and word count", "committee"),
            "Opus, two questions": ("Opus, two questions", "committee"),
            "32 old judges and Opus with two questions": ("Opus and the 32 together", "committee"),
        },
    )
    leak = more["could Opus know the votes?"]
    there = leak["agrees with the person there"]
    return [
        blocks.text(
            f"Opus with two questions against the ridge committee: {in_words_97(old)} per human "
            f"vote, better for {old['better for']} of {result['chatbots']} chatbots. The second "
            f"question on top of the vote and the word count: {in_words_97(second)}."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, TWICE),
        blocks.text(
            "A warning. The human votes of this dataset have been public since 2023, so Opus may "
            "have seen some of them in its training. On the "
            f"{leak['pairs where at least 27 of the 31 other old judges vote against the person']} "
            "pairs where nearly all old judges vote against the person, Opus sides with the person "
            f"in {there['Opus']:.0%}, GPT-4 Turbo in {there['GPT-4 Turbo']:.0%}. A judge that "
            "reads better would do that too, so this doesn't prove a leak, and nothing here can "
            "exclude one."
        ),
        _comparisons(
            "How solid is it? (looked up afterwards, not planned)",
            more["comparisons"],
            "“Without the steps”: only which answer, not whether clearly or slightly.",
        ),
    ]


def in_words_97(gain: dict[str, Any]) -> str:
    """A main comparison of the second or third study. Each has two, so each gets 97.5%."""
    return in_words(gain).replace("95%", "97.5%")
