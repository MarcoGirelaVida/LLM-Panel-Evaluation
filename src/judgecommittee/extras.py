"""Extra information about a pair, besides the judges' votes.

A vote only says which answer is better. Other things are known for free or can be asked too:
    checklist   GPT-4 Turbo rated both answers on 20 points, such as relevance, and listed errors.
                The authors of Preference Dissection collected this without the human votes.
    layout      Length, lines, lists, code and refusals, counted from the text.
    opponent    Which other chatbot played. Weak opponents are beaten more often.
    new judge   What Claude Opus 5.6 said in the third study. It read only 1,500 of the pairs, so a
                setup that uses it is limited to them.

Every column is the difference between response 1 and response 2, so turning a pair around flips its
sign, as for a vote. Every column is scaled so that its average square is 1, also as for a vote. The
ridge rule can then give weights to these columns just as it does to judges.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.estimators import Array

SEVERITY = {"minor": 1.0, "moderate": 2.0, "severe": 3.0}
REFUSAL = re.compile(r"\b(i'm sorry|i cannot|i can't|as an ai)", re.IGNORECASE)
LIST_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)", re.MULTILINE)


@dataclass(frozen=True)
class Extra:
    """Some columns of extra information, one row per pair."""

    names: tuple[str, ...]
    values: Array
    known: NDArray[np.bool_] | None = None  # the pairs it is known for; None means all of them


def _scaled(names: list[str], difference: Array) -> Extra:
    size = np.sqrt((difference**2).mean(axis=0))
    useful = size > 0
    return Extra(
        tuple(n for n, keep in zip(names, useful, strict=True) if keep),
        difference[:, useful] / size[useful],
    )


def _checklist(ratings: Mapping[str, Any], errors: Mapping[str, Any], points: list[str]) -> Array:
    """The ratings of one answer, then the number and the total severity of its errors."""
    found = errors.get("errors")
    severities = [SEVERITY.get(str(e["severity"]), 1.0) for e in (() if found is None else found)]
    rated = [float(ratings[p]) if ratings.get(p) is not None else np.nan for p in points]
    return np.array([*rated, float(len(severities)), sum(severities)])


def _layout(answer: Mapping[str, Any]) -> Array:
    text = str(answer["content"])
    return np.array(
        [
            np.log1p(float(answer["num_words"])),
            np.log1p(text.count("\n")),
            np.log1p(len(LIST_ITEM.findall(text))),
            float("```" in text),
            float(REFUSAL.search(text[:300]) is not None),
            float("?" in text),
        ]
    )


NEW_JUDGE = {
    "opus vote": ("Opus: better overall", "new_vote"),
    "opus full": ("Opus: gives more", "new_full"),
}


def _new_judge(table: pd.DataFrame) -> dict[str, Extra]:
    """The two answers of the new judge, from -2 to 2, scaled on the pairs that it read."""
    found = {}
    for key, (name, column) in NEW_JUDGE.items():
        said = table[column].to_numpy(dtype=float)
        known = ~np.isnan(said)
        size = np.sqrt((said[known] ** 2).mean())
        found[key] = Extra((name,), np.nan_to_num(said)[:, None] / size, known)
    return found


LAYOUT_NAMES = ["words", "lines", "list items", "code", "refusal", "asks a question"]


def extra_information(table: pd.DataFrame) -> dict[str, Extra]:
    """All extra columns of a table in the format of Preference Dissection."""
    found: dict[str, Extra] = {}
    if "basic_response_1" in table:
        points = sorted(table["basic_response_1"].iloc[0])
        first, second = (
            np.array(
                [
                    _checklist(ratings, errors, points)
                    for ratings, errors in zip(
                        table[f"basic_response_{i}"], table[f"errors_response_{i}"], strict=True
                    )
                ]
            )
            for i in (1, 2)
        )
        # A missing rating says nothing, so it counts as "no difference".
        short = [p.split(" without ")[0].split(",")[0] for p in points]
        names = [*short, "number of errors", "severity of errors"]
        found["checklist"] = _scaled(names, np.nan_to_num(first - second))
    layout = [np.array([_layout(a) for a in table[f"response_{i}"]]) for i in (1, 2)]
    found["layout"] = _scaled(LAYOUT_NAMES, layout[0] - layout[1])
    models = [table[f"response_{i}"].map(lambda a: a["model"]).to_numpy() for i in (1, 2)]
    chatbots = sorted(set(models[0]) | set(models[1]))
    plays = [(models[0] == c).astype(float) - (models[1] == c) for c in chatbots]
    found["opponent"] = _scaled([f"chatbot {c}" for c in chatbots], np.column_stack(plays))
    if "new_vote" in table:
        found |= _new_judge(table)
    return found
