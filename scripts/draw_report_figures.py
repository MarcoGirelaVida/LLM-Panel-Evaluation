"""The two figures of the draft report, drawn from saved results.

    python scripts/draw_report_figures.py

Reads results/runs/ (which holds no dataset rows) and writes report/pilot/figures/.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
from matplotlib.axes import Axes
from matplotlib.figure import Figure

ROOT = Path(__file__).parents[1]
RUNS = ROOT / "results" / "runs"
OUT = ROOT / "report" / "pilot" / "figures"

PREREGISTERED = "20261224-140704-preregistered-result"
NUMBER_OF_JUDGES = "20261224-140732-number-of-judges-for-each-voting-rule"
MORE_INFORMATION = "20261224-144513-what-else-could-a-judge-tell-us"

WIDTH = 5.5  # text width of the course template, in inches
COMMITTEE = "#00805f"
BEST_JUDGE = "#d9540f"
GREY = "#6b6b6b"
LIGHT = "#d9dedb"

STYLE = {
    "font.family": "DejaVu Sans",
    "font.size": 8,
    "axes.labelsize": 8,
    "axes.titlesize": 8,
    "xtick.labelsize": 7,
    "ytick.labelsize": 7,
    "legend.fontsize": 7,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.linewidth": 0.7,
    "xtick.major.width": 0.7,
    "ytick.major.width": 0.7,
    "legend.frameon": False,
    "savefig.dpi": 400,
}


def load_run(name: str) -> dict[str, Any]:
    run: dict[str, Any] = json.loads((RUNS / f"{name}.json").read_text())
    return run


def point(ax: Axes, y: float, value: float, low: float, high: float, who: str, size: float) -> None:
    """One estimate with its 95% interval, on a horizontal axis of "100 votes are worth"."""
    color = COMMITTEE if who == "committee" else BEST_JUDGE
    ax.plot([low, high], [y, y], color=color, linewidth=1.1, solid_capstyle="butt", zorder=2)
    if who == "committee":
        ax.plot(value, y, "o", color=color, markersize=size, zorder=3)
    else:
        ax.plot(value, y, "D", mfc="white", mec=color, mew=1.1, markersize=size - 0.6, zorder=3)


def twice_the_data(ax: Axes) -> None:
    ax.axvline(200, color=GREY, linewidth=0.9, linestyle=(0, (4, 3)), zorder=1)
    ax.annotate(
        "twice the data",
        (200, 1.0),
        xycoords=("data", "axes fraction"),
        xytext=(0, 3),
        textcoords="offset points",
        ha="right",
        fontsize=7,
        color=GREY,
    )


def draw_chatbots() -> Figure:
    """Figure 1: what 100 human votes are worth for every chatbot, committee against best judge."""
    result = load_run(PREREGISTERED)["result"]
    chatbots = sorted(result["chatbots"], key=lambda chatbot: chatbot["committee"])

    fig, ax = plt.subplots(figsize=(WIDTH - 0.12, 3.1), layout="constrained")
    for y, chatbot in enumerate(chatbots):
        for who, shift in (("committee", 0.15), ("baseline", -0.15)):
            low, high = chatbot[f"{who}_range"]
            point(ax, y + shift, 100 * chatbot[who], 100 * low, 100 * high, who, 4.0)

    top = len(chatbots) + 0.6
    ax.axhspan(top - 0.62, top + 0.62, color=LIGHT, alpha=0.55, linewidth=0, zorder=0)
    for who, shift in (("committee", 0.22), ("baseline", -0.22)):
        value = result[who]
        point(
            ax, top + shift, 100 * value["value"], 100 * value["low"], 100 * value["high"], who, 5.4
        )

    ax.set_yticks([*range(len(chatbots)), top], [*(c["name"] for c in chatbots), "all 16 chatbots"])
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.set_ylim(-0.8, top + 0.75)
    ax.set_xlim(99, 203)
    ax.set_xticks([100, 120, 140, 160, 180, 200])
    ax.grid(axis="x", color=LIGHT, linewidth=0.6)
    ax.set_axisbelow(True)
    ax.set_xlabel("What 100 human votes are worth together with the judges")
    twice_the_data(ax)

    committee = ax.plot([], [], "o-", color=COMMITTEE, markersize=4.6, label="committee of 32")[0]
    best = ax.plot(
        [], [], "D-", color=BEST_JUDGE, mfc="white", markersize=4, label="best single judge"
    )[0]
    ax.legend(handles=[committee, best], loc="center right", bbox_to_anchor=(0.955, 0.30))
    return fig


def draw_reasons() -> Figure:
    """Figure 2: more judges stop helping early, and other information helps more."""
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(WIDTH - 0.12, 2.35), layout="constrained", width_ratios=[1, 1.02]
    )

    rows = load_run(NUMBER_OF_JUDGES)["rows"]
    rules = [
        ("ridge", "learned\nweights", COMMITTEE, "o", "-"),
        ("average", "average", "#3b6fb5", "s", "--"),
        ("majority", "majority", "#8a5a9e", "^", ":"),
    ]
    for group, name, color, marker, dash in rules:
        points = [row for row in rows if row["group"] == group]
        judges = [row["x"] for row in points]
        worth = [100 * row["committee"]["value"] for row in points]
        if group == "ridge":
            low = [100 * row["committee"]["low"] for row in points]
            high = [100 * row["committee"]["high"] for row in points]
            left.fill_between(judges, low, high, color=color, alpha=0.13, linewidth=0)
        left.plot(judges, worth, dash, color=color, linewidth=1.3, marker=marker, markersize=2.8)
        left.annotate(
            name,
            (judges[-1], worth[-1]),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
            color=color,
        )
    left.set_xlim(0, 43)
    left.set_ylim(112, 147)
    left.set_xticks([1, 8, 16, 24, 32])
    left.set_yticks([115, 120, 125, 130, 135, 140, 145])
    left.set_xlabel("Number of judges, best first")
    left.set_ylabel("What 100 votes are worth")
    left.set_title("a", loc="left", fontweight="bold", fontsize=9, x=-0.21)

    bars = load_run(MORE_INFORMATION)["blocks"][1]["rows"]
    worth_of = {row["label"]: row for row in bars}
    shown = [
        ("GPT-4: its vote", "GPT-4's vote"),
        ("GPT-4: vote and checklist", "GPT-4's vote\n+ checklist"),
        ("32 judges: their votes", "32 votes"),
        ("32 judges and the checklist", "32 votes\n+ checklist"),
        ("32 judges: all extra information", "32 votes + all\nextra information"),
    ]
    for y, (label, _) in enumerate(reversed(shown)):
        row = worth_of[label]
        point(right, y, row["value"], row["low"], row["high"], row["role"], 5.0)
    right.set_yticks(range(len(shown)), [name for _, name in reversed(shown)])
    right.tick_params(axis="y", length=0)
    right.spines["left"].set_visible(False)
    right.set_ylim(-0.6, len(shown) - 0.4)
    right.set_xlim(98, 204)
    right.set_xticks([100, 125, 150, 175, 200])
    right.grid(axis="x", color=LIGHT, linewidth=0.6)
    right.set_axisbelow(True)
    right.set_xlabel("What 100 votes are worth")
    twice_the_data(right)
    right.set_title("b", loc="left", fontweight="bold", fontsize=9, x=-0.62)
    return fig


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    with plt.rc_context(STYLE):
        for name, draw in (("chatbots", draw_chatbots), ("reasons", draw_reasons)):
            fig = draw()
            fig.savefig(OUT / f"{name}.png", bbox_inches="tight", pad_inches=0.06)
            plt.close(fig)


if __name__ == "__main__":
    main()
