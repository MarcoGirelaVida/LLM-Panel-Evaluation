"""The library of experiments that the control panel can run.

To add your own, write a function and put `@experiment(...)` above it. Its arguments become
controls: an `int` or `float` a number field, a `bool` a switch, a tuple of numbers a list. The
panel shows the function's docstring as the explanation.

    @experiment("My idea")
    def my_idea(run: Run, repeats: int = 100) -> list[Block]:
        '''What this experiment does, in one or two sentences.'''
        outcome = run.engine.run(run.setup, draws=400)
        return [numbers([("Gain", f"{outcome.gain['value']:.2f}×", "over the best judge")])]
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field, fields, replace
from typing import Any

import numpy as np

from judgecommittee import blocks
from judgecommittee.blocks import Block
from judgecommittee.engine import Engine, Outcome
from judgecommittee.setup import Setup


@dataclass
class Run:
    """What an experiment gets: the engine, the setup from the Lab, and a way to report progress."""

    engine: Engine
    setup: Setup
    report: Callable[[float, str], None] = lambda done, what: None
    stop: Callable[[], bool] = lambda: False
    show: Callable[[Any], None] = lambda partial: None  # what the panel can draw already

    def progress(self, done: int, total: int, what: str = "") -> None:
        """Tell the panel how far we are. Raises InterruptedError if the person pressed Stop."""
        if self.stop():
            raise InterruptedError
        self.report(done / total, what)


@dataclass(frozen=True)
class Experiment:
    name: str
    help: str
    function: Callable[..., list[Block]]
    uses_setup: bool
    minutes: float
    arguments: list[dict[str, Any]] = field(default_factory=list)


EXPERIMENTS: dict[str, Experiment] = {}


def experiment(name: str, uses_setup: bool = True, minutes: float = 0.1) -> Callable[..., Any]:
    """Register a function as an experiment. `minutes` is a rough running time for the panel."""

    def register(function: Callable[..., list[Block]]) -> Callable[..., list[Block]]:
        arguments = [
            {"name": p.name, "label": p.name.replace("_", " ").capitalize(), "default": p.default}
            for p in list(inspect.signature(function).parameters.values())[1:]
        ]
        help = inspect.cleandoc(function.__doc__ or "")
        EXPERIMENTS[name] = Experiment(name, help, function, uses_setup, minutes, arguments)
        return function

    return register


def interval(value: dict[str, float | None], factor: float = 1.0) -> dict[str, float | None]:
    return {k: None if v is None else v * factor for k, v in value.items()}


# --- Sweep: vary one setting ----------------------------------------------------------------------


def sweep(
    run: Run,
    name: str,
    values: Sequence[Any],
    split_by: str | None = None,
    split_values: Sequence[Any] = (),
    draws: int = 200,
) -> list[dict[str, Any]]:
    """Run the setup once for every value of one setting, and optionally once per value of another.

    Returns one row per run, also while it is still going (through `run.report`).
    """
    rows: list[dict[str, Any]] = []
    groups = list(split_values) if split_by else [None]
    total = len(groups) * len(values)
    for group in groups:
        for value in values:
            changes = {name: value} | ({split_by: group} if split_by else {})
            row: dict[str, Any] = {"x": value, "group": group}
            try:
                setup = Setup.read(_plain(run.setup) | changes)
                outcome = run.engine.run(setup, draws, run.stop)
                row |= {
                    "committee": outcome.committee,
                    "baseline": outcome.baseline,
                    "gain": outcome.gain,
                    "chatbots": len(outcome.chatbots),
                }
            except ValueError as problem:  # for example: no chatbot has enough pairs
                row["problem"] = str(problem)
            rows.append(row)
            run.show(list(rows))
            run.progress(len(rows), total, f"{len(rows)} of {total}")
    return rows


def _plain(setup: Setup) -> dict[str, Any]:
    return {f.name: getattr(setup, f.name) for f in fields(setup)}


# --- How the committee grows, and what each member adds -------------------------------------------


def growth(engine: Engine, setup: Setup, draws: int = 8) -> dict[str, list[dict[str, float]]]:
    """τ for committees of 1 to 32 judges: best judges first, and in random order (average)."""
    best = [
        {
            "x": k,
            "y": float(engine.run(replace(setup, members="best", k=k)).committee["value"] or 1),
        }
        for k in range(1, 33)
    ]
    random = []
    for k in (1, 2, 3, 4, 6, 8, 12, 16, 24, 32):
        taus = [
            engine.run(replace(setup, members="random", k=k, draw=d)).committee["value"] or 1
            for d in range(1, draws + 1)
        ]
        random.append({"x": k, "y": float(np.exp(np.mean(np.log(taus))))})
    return {"best": best, "random": random}


def typical_members(engine: Engine, outcome: Outcome) -> tuple[str, ...]:
    """The judges that sit in the committee for at least half of the chatbots."""
    present = (outcome.weights != 0).mean(axis=0)[: len(engine.voters)] >= 0.5
    return tuple(v for v, here in zip(engine.voters, present, strict=True) if here)


def without_one(engine: Engine, setup: Setup) -> list[dict[str, Any]]:
    """What happens to τ when one member leaves (or, for outsiders, joins)."""
    base = engine.run(setup)
    members = typical_members(engine, base)
    fixed = replace(setup, members="chosen", length=False)
    full = engine.run(replace(fixed, chosen=members)).committee["value"] or 1
    rows = []
    for judge in engine.voters:
        inside = judge in members
        others = tuple(j for j in members if j != judge) if inside else (*members, judge)
        if not others:
            continue
        tau = engine.run(replace(fixed, chosen=others)).committee["value"] or 1
        rows.append({"judge": judge, "member": inside, "change": tau - full, "tau": tau})
    return rows


# --- Experiments with their own page -------------------------------------------------------------


@experiment("Every committee side by side", minutes=0.4)
def all_committees(run: Run, draws: int = 400) -> list[Block]:
    """Every voting rule with every preregistered choice of members, on the data and baseline of the
    setup in the Lab. This is the main table of the preregistration."""
    from judgecommittee.rules import RULES

    choices: list[tuple[str, dict[str, Any]]] = [
        (f"best {k}", {"members": "best", "k": k}) for k in (3, 5, 16, 32)
    ]
    choices.append(("one per family", {"members": "one per family"}))
    rows, bar_rows = [], []
    total = len(RULES) * len(choices)
    for voting in RULES:
        for name, change in choices:
            outcome = run.engine.run(replace(run.setup, voting=voting, **change), draws, run.stop)
            gain, tau = outcome.gain, outcome.committee
            verdict = (
                "better"
                if (gain["low"] or 0) > 1
                else "worse"
                if (gain["high"] or 9) < 1
                else "no clear difference"
            )
            rows.append(
                [
                    f"{voting}, {name}",
                    tau["value"],
                    tau["low"],
                    tau["high"],
                    gain["value"],
                    gain["low"],
                    gain["high"],
                    verdict,
                ]
            )
            bar_rows.append({"label": f"{voting}, {name}", "role": "committee", **interval(gain)})
            run.progress(len(rows), total, f"{voting}, {name}")
    bar_rows.sort(key=lambda r: -float(r["value"] or 0))
    better = sum(r[-1] == "better" for r in rows)
    return [
        blocks.text(
            f"{better} of {len(rows)} committees beat the baseline: "
            "their whole 95% interval lies above 1."
        ),
        blocks.bars(
            "Gain over the baseline",
            bar_rows,
            "worth of a vote compared with the baseline",
            0.85,
            (1.0, "same as the baseline"),
        ),
        blocks.table(
            "All numbers", ["committee", "τ", "low", "high", "gain", "low", "high", "verdict"], rows
        ),
    ]


@experiment("How many judges are worth it?", minutes=0.1)
def how_many(run: Run) -> list[Block]:
    """Adds judges one after the other: the best first, and in random order. Uses the voting rule
    and the data of the setup in the Lab."""
    curves = growth(run.engine, run.setup)
    best = curves["best"]
    top = max(best, key=lambda p: p["y"])
    enough = next(p for p in best if p["y"] - 1 >= 0.95 * (top["y"] - 1))
    return [
        blocks.text(
            f"{enough['x']} judges already reach 95% of what the best committee size reaches "
            f"(τ = {enough['y']:.2f} against {top['y']:.2f})."
        ),
        blocks.lines(
            "Saving factor as judges join",
            [
                {"name": "Best judges first", "role": "committee", "points": best},
                {"name": "Random order", "role": "baseline", "points": curves["random"]},
            ],
            "number of judges",
            "saving factor τ",
            (2.0, "twice the data"),
        ),
    ]


@experiment("Learning from few votes", minutes=1.5)
def few_votes(run: Run, sizes: tuple[int, ...] = (50, 100, 200)) -> list[Block]:
    """The hard case: no votes on other chatbots exist, so the weights must come from the same n
    votes that grade the chatbot. How many votes are needed until a learned committee pays off?"""
    rules: list[tuple[str, dict[str, Any]]] = [
        ("Ridge, 32 judges", {"voting": "ridge", "members": "best", "k": 32}),
        ("Average, best 3", {"voting": "average", "members": "best", "k": 3}),
    ]
    series: list[dict[str, Any]] = []
    done = 0
    for name, change in rules:
        points, base_points = [], []
        for n in sizes:
            setup = replace(run.setup, learn_from="same votes", n=n, **change)
            outcome = run.engine.run(setup)
            points.append({"x": n, "y": outcome.committee["value"]})
            base_points.append({"x": n, "y": outcome.baseline["value"]})
            done += 1
            run.progress(done, len(rules) * len(sizes), f"{name}, n = {n}")
        series.append(
            {"name": name, "role": "committee" if not series else "other", "points": points}
        )
    series.append({"name": "Best single judge", "role": "baseline", "points": base_points})
    return [
        blocks.lines(
            "Saving factor when everything is learned from the same n votes",
            series,
            "human votes per chatbot (n)",
            "saving factor τ",
            (2.0, "twice the data"),
            note="Average over the chatbots with at least 2n pairs, 300 repeats each.",
        ),
    ]
