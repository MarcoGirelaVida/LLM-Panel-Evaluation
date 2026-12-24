"""Reading the answer pairs behind the numbers: filters, search and the committee's opinion."""

from __future__ import annotations

from dataclasses import replace
from typing import Any

import numpy as np
import pandas as pd

from judgecommittee.engine import Engine
from judgecommittee.estimators import Array
from judgecommittee.rules import RULES
from judgecommittee.setup import Setup

SHOW = {
    "all": "All pairs",
    "wrong": "Committee and people disagree",
    "surely wrong": "Committee is very sure, but people disagree",
    "rescued": "Best judge is wrong, committee is right",
    "spoiled": "Best judge is right, committee is wrong",
    "split": "Judges are split",
    "everyone wrong": "Every judge disagrees with the person",
}


class PairReader:
    def __init__(self, engine: Engine, rows: pd.DataFrame) -> None:
        self.engine = engine
        self.rows = rows
        self.text = [
            f"{q}\n{a['content']}\n{b['content']}".lower()
            for q, a, b in zip(rows["query"], rows["response_1"], rows["response_2"], strict=True)
        ]
        self._scores: dict[Setup, tuple[Array, Array]] = {}

    def scores(self, setup: Setup) -> tuple[Array, Array]:
        """Score of the committee and vote of the baseline for every pair, from -1 to +1.

        The weights come from pairs without the chatbot, like everywhere else. A pair has two
        chatbots, so it gets the average of two scores.
        """
        if setup not in self._scores:
            votes = self.engine.data.votes
            open_setup = replace(
                setup,
                min_pairs=100,
                learn_from="other chatbots",
                share=100,
                noise=0,
                question_types=(),
                leave_out=(),
            )
            outcome = self.engine.run(open_setup)
            table = np.column_stack([votes.judges, self.engine.data.longer])
            committee, baseline, seen = np.zeros((3, len(votes)))
            for name, w, b in zip(
                outcome.chatbots, outcome.weights, outcome.baseline_votes, strict=True
            ):
                own = (votes.model_1 == name) | (votes.model_2 == name)
                score = table[own] @ w
                score /= max(np.abs(w).sum(), 1e-9) if setup.voting != "ridge" else 1.0
                if RULES[setup.voting].sign:
                    score = np.sign(np.round(score, 9))
                committee[own] += score
                baseline[own] += table[own] @ b
                seen[own] += 1
            seen = np.maximum(seen, 1)
            if len(self._scores) > 20:
                self._scores.clear()
            self._scores[setup] = (np.clip(committee / seen, -1, 1), baseline / seen)
        return self._scores[setup]

    def find(
        self, setup: Setup, show: str, question_type: str, chatbot: str, search: str
    ) -> np.ndarray[Any, np.dtype[np.int64]]:
        """Positions of the matching pairs, the most striking ones first."""
        votes, human = self.engine.data.votes, self.engine.data.votes.human
        score, best = self.scores(setup)
        right = votes.judges == human[:, None]
        share_right = right.mean(axis=1)
        keep = {
            "all": np.ones(len(votes), dtype=bool),
            "wrong": score * human < 0,
            "surely wrong": score * human < -0.6,
            "rescued": (best * human < 0) & (score * human > 0),
            "spoiled": (best * human > 0) & (score * human < 0),
            "split": np.abs(share_right - 0.5) < 0.1,
            "everyone wrong": share_right == 0,
        }[show]
        if question_type:
            keep = keep & (self.engine.data.question_type == question_type)
        if chatbot:
            keep = keep & ((votes.model_1 == chatbot) | (votes.model_2 == chatbot))
        if search:
            words = search.lower()
            keep = keep & np.array([words in t for t in self.text])
        found = np.flatnonzero(keep)
        if show == "all":
            return found
        return found[np.argsort(-np.abs(score[found]), kind="stable")]

    def short(self, i: int, setup: Setup) -> dict[str, Any]:
        votes = self.engine.data.votes
        score, best = self.scores(setup)
        return {
            "id": int(i),
            "question": str(self.rows["query"].iloc[i])[:240],
            "type": str(self.engine.data.question_type[i]),
            "chatbots": [str(votes.model_1[i]), str(votes.model_2[i])],
            "human": int(votes.human[i]),
            "score": float(score[i]),
            "best": int(np.sign(best[i])),
            "judges_for_1": int((votes.judges[i] > 0).sum()),
            "judges": len(votes.judge_names),
        }

    def full(self, i: int, setup: Setup) -> dict[str, Any]:
        row, votes = self.rows.iloc[i], self.engine.data.votes
        return self.short(i, setup) | {
            "question": str(row["query"]),
            "answers": [str(row[r]["content"]) for r in ("response_1", "response_2")],
            "words": [int(float(row[r]["num_words"])) for r in ("response_1", "response_2")],
            "votes": {n: int(v) for n, v in zip(votes.judge_names, votes.judges[i], strict=True)},
        }
