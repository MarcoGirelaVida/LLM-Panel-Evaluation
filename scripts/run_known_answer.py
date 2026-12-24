"""Step 3 of the plan: reproduce a published result before looking at our own question.

Dorner, Nastl & Hardt (ICLR 2025, arXiv 2410.13341) report in Figure 3 what GPT-4 is worth as a
judge on MT-Bench, for six chatbots. The paper prints no numbers, so we measured the bars in the
PDF, where they are stored as exact coordinates (y = 336.79 is τ = 1, y = 251.76 is τ = 3).

Writes results/known_answer.json.
"""

from __future__ import annotations

import json
from pathlib import Path

from judgecommittee.data import load_mtbench
from judgecommittee.estimators import saving_factor

OUT = Path(__file__).parents[1] / "results" / "known_answer.json"
TOP_OF_BAR = {
    "gpt-4": 332.72,
    "claude-v1": 300.05,
    "gpt-3.5-turbo": 314.23,
    "vicuna-13b-v1.2": 302.76,
    "alpaca-13b": 297.38,
    "llama-13b": 324.03,
}
PUBLISHED = {m: 1 + (336.79 - y) / (336.79 - 251.76) * 2 for m, y in TOP_OF_BAR.items()}
TOLERANCE = 0.05  # set before the MT-Bench votes were opened


def main() -> None:
    votes = load_mtbench()
    rows = {}
    for model, published in PUBLISHED.items():
        own = votes.seen_from(model)
        ours = saving_factor((own.human + 1) / 2, own.judges[:, 0])
        rows[model] = {"pairs": len(own), "published": published, "ours": ours}
        verdict = "ok" if abs(ours - published) <= TOLERANCE else "DIFFERENT"
        print(
            f"{model:16s} {len(own):4d} pairs  published {published:.2f}  ours {ours:.2f} {verdict}"
        )
    largest = max(abs(r["ours"] - r["published"]) for r in rows.values())
    print(f"largest difference {largest:.3f}, allowed {TOLERANCE}")
    result = {"rows": rows, "largest_difference": largest, "passed": largest <= TOLERANCE}
    OUT.write_text(json.dumps(result, indent=1) + "\n")


if __name__ == "__main__":
    main()
