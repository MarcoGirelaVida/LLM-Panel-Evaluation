"""The votes on pairs of chatbot answers: one human vote and many judge votes per pair.

Votes are stored as +1 (prefers response 1) and -1 (prefers response 2). With this coding, turning
a pair around only flips the signs. That matters because we look at every pair from the side of the
chatbot whose win rate we want: +1 then means "this chatbot wins".
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array

Labels = NDArray[np.str_]


@dataclass(frozen=True)
class Votes:
    """A table of pairs. Every field has one entry (or row) per pair."""

    model_1: Labels  # chatbot behind response 1
    model_2: Labels  # chatbot behind response 2
    human: Array  # +1 or -1
    judges: Array  # pairs × judges, +1 or -1
    judge_names: tuple[str, ...]
    query: NDArray[np.int64]  # number of the user question; pairs can share a question

    def __len__(self) -> int:
        return len(self.human)

    def rows(self, index: NDArray[np.int64] | NDArray[np.bool_]) -> Votes:
        """The same table with only the chosen rows (rows can repeat)."""
        return Votes(
            self.model_1[index],
            self.model_2[index],
            self.human[index],
            self.judges[index],
            self.judge_names,
            self.query[index],
        )

    def models(self, min_pairs: int = 1) -> list[str]:
        """Chatbots that appear in at least `min_pairs` pairs, in alphabetical order."""
        names, counts = np.unique(np.concatenate([self.model_1, self.model_2]), return_counts=True)
        return [str(name) for name, count in zip(names, counts, strict=True) if count >= min_pairs]

    def without(self, model: str) -> Votes:
        """All pairs in which `model` does not take part."""
        return self.rows((self.model_1 != model) & (self.model_2 != model))

    def seen_from(self, model: str) -> Votes:
        """All pairs of `model`, turned so that +1 means "`model` wins"."""
        own = self.rows((self.model_1 == model) | (self.model_2 == model))
        side = np.where(own.model_1 == model, 1.0, -1.0)
        opponent = np.where(own.model_1 == model, own.model_2, own.model_1)
        return Votes(
            np.full(len(own), model),
            opponent,
            own.human * side,
            own.judges * side[:, None],
            own.judge_names,
            own.query,
        )
