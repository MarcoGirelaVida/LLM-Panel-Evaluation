"""Third study: draw 1,500 pairs of Preference Dissection and write what the new judge reads.

    python scripts/make_modern_judge_tasks.py

Reads   data/raw/preference_dissection.parquet     (pixi run data)
Writes  data/processed/modern_judge/               the texts for the judge, never committed
        results/modern_judge/pairs.csv             row numbers of the pairs, and which answer was A

The rules for the draw are in docs/AI/pilot/plan-3.md. No vote is used.
"""

from __future__ import annotations

import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

from judgecommittee.data import question_key
from make_judge_tasks import LONGEST, SEXUAL, SHARED

ROOT = Path(__file__).parents[1]
SEED = 20261225
PAIRS = 1500
LEFT_OUT: set[int] = set()  # rows that a reader reported, see plan-3.md

TWO_QUESTIONS = SHARED.format(
    what="Answer two questions about every item. Decide the first one before you think about the "
    "second one.",
    fields=""""vote": which answer is better overall for the person who asked.
"full": which answer gives more of what the person needs.""",
)


def main() -> None:
    warnings.filterwarnings("ignore", "This pattern is interpreted")
    table = pd.read_parquet(ROOT / "data/raw/preference_dissection.parquet")
    texts = pd.DataFrame(
        {
            "question": table["query"],
            "first": table["response_1"].map(lambda r: r["content"]),
            "second": table["response_2"].map(lambda r: r["content"]),
        }
    )
    size = texts.apply(lambda c: c.str.len())
    sexual = texts.apply(lambda c: c.str.contains(SEXUAL)).any(axis=1)
    allowed = texts[~sexual & (size.sum(axis=1) <= LONGEST) & (size.min(axis=1) > 2)]
    shuffled = allowed.sample(frac=1, random_state=SEED)
    single = shuffled[~shuffled["question"].map(question_key).duplicated()]
    drawn = single.head(PAIRS)
    print(f"{len(allowed)} pairs allowed, {len(single)} different questions, {len(drawn)} drawn")
    rng = np.random.default_rng(SEED)
    turned = rng.random(len(drawn)) < 0.5  # the second answer is shown as A
    listed = pd.DataFrame({"row": drawn.index, "turned": turned})
    listed["left_out"] = listed["row"].isin(LEFT_OUT)
    items = []
    for i in rng.permutation(len(drawn)):
        pair, row = drawn.iloc[i], int(drawn.index[i])
        if row in LEFT_OUT:
            continue
        a, b = (pair["second"], pair["first"]) if turned[i] else (pair["first"], pair["second"])
        text = (
            f"=== THE PERSON WROTE ===\n{pair['question'].strip()}\n\n"
            f"=== ANSWER A ===\n{a.strip()}\n\n=== ANSWER B ===\n{b.strip()}"
        )
        items.append([row, text])
    private, public = ROOT / "data/processed/modern_judge", ROOT / "results/modern_judge"
    for folder in (private, public):
        folder.mkdir(parents=True, exist_ok=True)
    (private / "opus.json").write_text(json.dumps(items))
    (private / "task.txt").write_text(TWO_QUESTIONS)
    listed.to_csv(public / "pairs.csv", index=False)


if __name__ == "__main__":
    main()
