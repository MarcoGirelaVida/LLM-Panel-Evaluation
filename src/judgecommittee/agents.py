"""Fifth study: can a judge tell whether a person was happy with the work of an AI agent?

The data are sessions of Agent Arena. A person gives an agent a task, they talk for a while, and at
the end the person says yes or no: was the task completed? The share of "yes" is the completion rate
of the agent. As in the other studies, a judge gives its opinion on every session, and we ask what
one human answer is worth with its help.

Everything is compared within one agent. We take away the agent's average from the human answers and
from the judge's score, so that a judge earns nothing by knowing which agents are good.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array
from judgecommittee.modern_judge import weighted_ridge

Groups = NDArray[np.int64]  # the number of the agent of every session, from 0

PENALTY = 20.0  # as in the second and the third study
FIRST, OTHERS, KEPT, REPORT = (500, 200), (300, 100), 5, (800, 800)  # characters, see `person_said`


@dataclass(frozen=True)
class Session:
    """What had been said before the person answered yes or no."""

    person: list[str]  # all messages of the person
    report: str  # the last words of the agent
    tools: int  # how many tools the agent had used

    def numbers(self) -> dict[str, float]:
        """What we know for free, without any judge."""
        return {
            "messages": float(np.log1p(len(self.person))),
            "first message": float(np.log1p(len(self.person[0]))),
            "all messages": float(np.log1p(sum(map(len, self.person)))),
            "report": float(np.log1p(len(self.report))),
            "tools": float(np.log1p(self.tools)),
        }


def clicked(turns: Sequence[Mapping[str, Any]], node: str) -> str | None:
    """The turn at which the person really clicked yes or no.

    The dataset gives every answer to the last turn of its task. The person may have clicked earlier
    and gone on talking. The answer is the last click of the task, so we look for that one.
    """
    place = next(i for i, turn in enumerate(turns) if turn["node_id"] == node)
    clicks = [
        str(turn["node_id"])
        for turn in turns[: place + 1]
        if turn["task_index"] == turns[place]["task_index"]
        and turn["on_active_path"]
        and turn["feedback_value"] in ("approve", "disapprove")
    ]
    return clicks[-1] if clicks else None


def until(messages: Iterable[Mapping[str, Any]], node: str) -> Session | None:
    """The session up to the turn of the agent after which the person answered."""
    person: list[str] = []
    report, tools, there = "", 0, False
    for message in messages:
        if there and message["node_id"] != node:
            break
        content = (message["content"] or "").strip()
        if message["role"] == "user":
            person.append(content)
        elif message["role"] == "assistant":
            calls = message["tool_calls"]
            tools += 0 if calls is None else len(calls)
            if message["node_id"] == node:
                there = True
                report = content or report
    return Session(person, report, tools) if there and person and report else None


def shorten(text: str, size: tuple[int, int]) -> str:
    """The beginning and the end of a long text."""
    start, end = size
    if len(text) <= start + end:
        return text
    return f"{text[:start]} [... cut ...] {text[-end:]}"


def person_said(session: Session) -> str:
    """The first message of the person and the last few others."""
    first, others = session.person[0], session.person[1:]
    lines = [f"Message 1: {shorten(first, FIRST)}"]
    skipped = max(0, len(others) - KEPT)
    if skipped:
        lines.append(f"[{skipped} messages left out]")
    for i, text in enumerate(others[skipped:], start=skipped + 2):
        lines.append(f"Message {i}: {shorten(text, OTHERS)}")
    return "\n\n".join(lines)


def item(session: Session, hears: str) -> str:
    """What a judge gets to read. `hears` is "person", "agent" or "both"."""
    report = f"=== THE LAST MESSAGE OF THE AGENT ===\n{shorten(session.report, REPORT)}"
    if hears == "agent":
        task = shorten(session.person[0], FIRST)
        return f"=== THE FIRST MESSAGE OF THE PERSON ===\n{task}\n\n{report}"
    said = f"=== WHAT THE PERSON WROTE TO THE AGENT ===\n{person_said(session)}"
    return said if hears == "person" else f"{said}\n\n{report}"


def within(values: Array, group: Groups, weights: Array) -> Array:
    """Take away the (weighted) average of each group."""
    total = np.bincount(group, weights)
    mean = np.bincount(group, weights * values) / np.where(total > 0, total, 1)
    return np.asarray(values - mean[group])


def predictions(columns: Array, human: Array, group: Groups, weights: Array) -> Array:
    """A score for every session, with weights learned from the sessions of the other agents.

    The score and the human answers have average 0 within each agent.
    """
    x = np.column_stack([within(c, group, weights) for c in columns.T])
    size = np.sqrt((weights[:, None] * x**2).sum(axis=0) / weights.sum())
    x = x / np.where(size > 0, size, 1)
    y = within(human, group, weights)
    score = np.zeros(len(y))
    for g in np.unique(group):
        mine = group == g
        score[mine] = x[mine] @ weighted_ridge(x[~mine], y[~mine], weights[~mine], PENALTY)
    return score


def saving(score: Array, human: Array, group: Groups, weights: Array) -> float:
    """τ = 1 / (1 - ρ²), where ρ is the correlation within the agents."""
    s, y = within(score, group, weights), within(human, group, weights)
    spread = (weights @ s**2) * (weights @ y**2)
    return float(1 / (1 - (weights @ (s * y)) ** 2 / spread)) if spread > 0 else 1.0


def savings(
    table: Mapping[str, Array],
    setups: Mapping[str, Sequence[str]],
    human: Array,
    group: Groups,
    weights: Array,
) -> dict[str, float]:
    """log τ for every setup (a list of columns of the table)."""
    return {
        name: float(
            np.log(
                saving(
                    predictions(np.column_stack([table[p] for p in parts]), human, group, weights),
                    human,
                    group,
                    weights,
                )
            )
        )
        for name, parts in setups.items()
    }
