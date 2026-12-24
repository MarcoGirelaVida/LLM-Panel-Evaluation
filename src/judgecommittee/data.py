"""Load the two datasets and check that they are what their papers describe."""

from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.votes import Votes

RAW = Path(__file__).parents[2] / "data" / "raw"
NEW_JUDGE = Path(__file__).parents[2] / "results" / "modern_judge"
PAIRS, JUDGES = 5240, 32


def question_key(question: str) -> str:
    """The question without differences in capitals and spaces, so copies of it match."""
    return re.sub(r"\s+", " ", question).strip().lower()


def check_table(table: pd.DataFrame, pairs: int = PAIRS, judges: int = JUDGES) -> None:
    """Stop with a clear message if the main dataset is not what the paper describes."""
    if len(table) != pairs:
        raise ValueError(f"expected {pairs} pairs, found {len(table)}")
    labels = table["preference_labels"]
    names = set(labels.iloc[0])
    if "human" not in names or len(names) != judges + 1:
        raise ValueError(f"expected one human and {judges} judges, found {sorted(names)}")
    allowed = {"response_1", "response_2"}
    for row, votes in enumerate(labels):
        if set(votes) != names or not set(votes.values()) <= allowed:
            raise ValueError(f"pair {row} has a missing or unknown vote")
    same = sum(
        a["model"] == b["model"]
        for a, b in zip(table["response_1"], table["response_2"], strict=True)
    )
    if same:
        raise ValueError(f"{same} pairs show the same chatbot twice")


def to_votes(table: pd.DataFrame) -> Votes:
    """Turn the rows of Preference Dissection into a table of +1 / -1 votes."""
    labels: list[Mapping[str, str]] = list(table["preference_labels"])
    judges = tuple(sorted(set(labels[0]) - {"human"}))

    def votes_of(name: str) -> NDArray[np.float64]:
        return np.array([1.0 if row[name] == "response_1" else -1.0 for row in labels])

    _, question = np.unique([question_key(q) for q in table["query"]], return_inverse=True)
    return Votes(
        np.array([r["model"] for r in table["response_1"]]),
        np.array([r["model"] for r in table["response_2"]]),
        votes_of("human"),
        np.column_stack([votes_of(judge) for judge in judges]),
        judges,
        question.astype(np.int64),
    )


def load_preference_dissection(path: Path = RAW / "preference_dissection.parquet") -> pd.DataFrame:
    """All pairs of Preference Dissection, checked."""
    table = pd.read_parquet(path)
    check_table(table)
    return table


def with_new_judge(table: pd.DataFrame, folder: Path = NEW_JUDGE) -> pd.DataFrame:
    """Add what Claude Opus 5.6 said about 1,500 of the pairs in the third study (else empty)."""
    if len(table) != PAIRS or not (folder / "votes.csv").exists():
        return table
    said = pd.read_csv(folder / "votes.csv").set_index("row")[["vote", "full"]]
    return table.join(said.rename(columns={"vote": "new_vote", "full": "new_full"}))


SIDE = {"model_a": 1.0, "model_b": -1.0}  # everything else means undecided


def mtbench_table(
    human_path: Path = RAW / "mtbench_human.parquet",
    gpt4_path: Path = RAW / "mtbench_gpt4_pair.parquet",
) -> pd.DataFrame:
    """Every MT-Bench pair with all votes of the experts and the vote of GPT-4.

    Votes are +1 for model_a, -1 for model_b and 0 for undecided. We use the first answer of every
    conversation. The human votes come from 58 experts and from 7 authors of the benchmark. Only the
    experts count: with the authors' votes, the published values can't be reproduced.
    """
    key = ["question_id", "model_a", "model_b"]
    human, gpt4 = (pd.read_parquet(path).query("turn == 1") for path in (human_path, gpt4_path))
    human = human[human["judge"].str.startswith("expert")].copy()

    # The same two models can be listed as a-b in one row and b-a in another: sort them by name.
    for table in (human, gpt4):
        turned = table["model_a"] > table["model_b"]
        table["vote"] = table["winner"].map(SIDE).fillna(0.0) * np.where(turned, -1, 1)
        table.loc[turned, ["model_a", "model_b"]] = table.loc[
            turned, ["model_b", "model_a"]
        ].to_numpy()

    experts = human.groupby(key)["vote"].agg(list).rename("experts")
    judge = gpt4.groupby(key)["vote"].sum().map(np.sign).rename("gpt4")
    return pd.concat([experts, judge], axis=1, join="inner").reset_index()


def load_mtbench(
    human_path: Path = RAW / "mtbench_human.parquet",
    gpt4_path: Path = RAW / "mtbench_gpt4_pair.parquet",
) -> Votes:
    """MT-Bench with GPT-4 as the only judge, prepared like in Dorner et al. (2025), Appendix B.

    We take the majority of the experts for each pair, and drop pairs on which the experts or GPT-4
    are undecided. An expert who is undecided counts for neither side.
    """
    pairs = mtbench_table(human_path, gpt4_path)
    pairs["expert"] = np.sign(pairs["experts"].map(sum))
    decided = pairs[(pairs["expert"] != 0) & (pairs["gpt4"] != 0)]
    return Votes(
        decided["model_a"].to_numpy(dtype=np.str_),
        decided["model_b"].to_numpy(dtype=np.str_),
        decided["expert"].to_numpy(dtype=np.float64),
        decided[["gpt4"]].to_numpy(dtype=np.float64),
        ("gpt-4",),
        decided["question_id"].to_numpy(dtype=np.int64),
    )
