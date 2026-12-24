"""Writes every number of the draft report from the saved results, so that none is typed by hand.

    python scripts/write_report_numbers.py

Reads results/ and writes report/pilot/numbers.tex (one LaTeX command per number, for example
\\Committee for 139) and the two tables of its appendix, and followup-numbers.tex for the follow-up.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).parents[1]
RESULTS = ROOT / "results"
OUT = ROOT / "report" / "pilot"
PREREGISTERED = "20261224-140704-preregistered-result"
CARELESS = "20261224-140736-what-if-people-voted-more-carelessly"
MORE_INFORMATION = "20261224-144513-what-else-could-a-judge-tell-us"
NOT_TWICE = "20261224-144513-why-not-twice-the-data"
MTBENCH = "20261224-144516-why-does-mt-bench-look-better"
KNOWN = {5: "Five", 10: "Ten", 20: "Twenty", 30: "Thirty"}


def load(name: str) -> dict[str, Any]:
    loaded: dict[str, Any] = json.loads((RESULTS / f"{name}.json").read_text())
    return loaded


def worth(tau: float) -> str:
    """What 100 human votes are worth: 100 · τ."""
    return f"{100 * tau:.0f}"


def more(gain: float) -> str:
    """How much more a vote is worth, in per cent."""
    return f"{100 * (gain - 1):.1f}"


def bars(run: str) -> dict[str, dict[str, float]]:
    """The rows of a bar chart in a saved study. They hold 100 · τ already."""
    block = next(b for b in load(f"runs/{run}")["blocks"] if b["type"] == "bars")
    return {row["label"]: row for row in block["rows"]}


def numbers() -> dict[str, str]:
    values: dict[str, str] = {}

    main = load("preregistered/main")
    lab = load(f"runs/{PREREGISTERED}")["result"]
    for name, key in (("Committee", "committee"), ("Best", "baseline")):
        for end, part in (("", "value"), ("Low", "low"), ("High", "high")):
            values[name + end] = worth(lab[key][part])
        values[f"{name}Votes"] = f"{100 / lab[key]['value']:.1f}"
        values[f"{name}Saved"] = f"{100 - 100 / lab[key]['value']:.1f}"
    values |= {
        "Gain": more(main["main"]["value"]),
        "GainLow": more(main["main"]["low"]),
        "GainHigh": more(main["main"]["high"]),
        "Pairs": f"{main['pairs_used']:,}".replace(",", "{,}"),
        "Chatbots": str(len(main["chatbots"])),
        "Ahead": str(lab["ahead"]),
        "EffectiveJudges": f"{main['effective_judges']:.1f}",
    }
    per_chatbot = pd.DataFrame(lab["chatbots"])
    values["LowestChatbot"] = worth(per_chatbot["committee"].min())
    values["HighestChatbot"] = worth(per_chatbot["committee"].max())
    values["HighestLimit"] = worth(max(high for _, high in per_chatbot["committee_range"]))
    learned_from = main["pairs_used"] - per_chatbot["pairs"].mean()
    values["OtherVotes"] = f"{round(learned_from, -2):,.0f}".replace(",", "{,}")

    single = pd.read_csv(RESULTS / "preregistered" / "single_judges.csv")
    values["BestAgreement"] = f"{100 * single['agreement'].max():.1f}"
    values["LowestAgreement"] = f"{100 * single['agreement'].min():.1f}"
    values["LowestJudge"] = worth(single["tau"].min())
    values["SecondJudge"] = worth(single["tau"].sort_values().iloc[-2])

    correlations = pd.read_csv(RESULTS / "preregistered" / "error_correlations.csv", index_col=0)
    k = len(correlations)
    mean = (correlations.to_numpy().sum() - k) / (k * (k - 1))
    values["ErrorCorrelation"] = f"{mean:.2f}"

    rules = pd.read_csv(RESULTS / "preregistered" / "committees.csv", index_col="rule")
    for name, rule in (
        ("MajorityAll", "majority, top 32"),
        ("AverageAll", "average, top 32"),
        ("AverageThree", "average, top 3"),
        ("RidgeFive", "ridge, top 5"),
    ):
        values[name] = worth(rules.loc[rule, "tau"])
    values["MajorityAllLess"] = f"{100 * (1 - rules.loc['majority, top 32', 'gain']):.0f}"

    # τ measured by hiding all votes but n, averaged over the chatbots with enough pairs
    hidden = pd.read_csv(RESULTS / "preregistered" / "resampled.csv")
    measured = np.log(hidden.set_index(["n", "rule"])["measured"]).groupby(level=[0, 1]).mean()
    for n, word in ((50, "Fifty"), (100, "Hundred"), (200, "TwoHundred")):
        committee, best = (np.exp(measured[n, r]) for r in ("ridge, top 32", "best single"))
        values[f"Hidden{word}"] = more(committee / best)
        values[f"Hidden{word}Committee"] = worth(committee)
        values[f"Hidden{word}Best"] = worth(best)

    robust = pd.read_csv(RESULTS / "robustness.csv", index_col="variant")
    values["UsualLow"] = more(robust.loc["preregistered", "usual_low"])
    values["UsualHigh"] = more(robust.loc["preregistered", "usual_high"])
    values["SameCommittee"] = worth(robust.loc["only the same 100 votes", "committee"])
    values["SameBest"] = worth(robust.loc["only the same 100 votes", "compared_with"])
    values["NoGptCommittee"] = worth(robust.loc["committee without GPT-4", "committee"])
    values["NoGptGain"] = more(robust.loc["committee without GPT-4", "gain"])
    values["NoGptGainLow"] = more(robust.loc["committee without GPT-4", "gain_low"])
    values["NoGptGainHigh"] = more(robust.loc["committee without GPT-4", "gain_high"])

    information = bars(MORE_INFORMATION)
    for name, label in (
        ("GptChecklist", "GPT-4: vote and checklist"),
        ("AllChecklist", "32 judges and the checklist"),
        ("Everything", "32 judges: all extra information"),
    ):
        values[name] = f"{information[label]['value']:.0f}"
    values["HighestInformation"] = f"{max(row['high'] for row in information.values()):.0f}"
    table = next(b for b in load(f"runs/{MORE_INFORMATION}")["blocks"] if b["type"] == "table")
    gains = {label: (gain, low, high) for label, gain, low, high in table["rows"]}
    gain, low, high = gains["GPT-4: vote and checklist"]
    values |= {"GptChecklistGain": more(gain), "GptChecklistLow": more(low)}
    values["GptChecklistHigh"] = more(high)

    split = next(b for b in load(f"runs/{NOT_TWICE}")["blocks"] if b["type"] == "split")
    best, others, extras, rest = (part["value"] for part in split["parts"])
    values |= {
        "ShareBest": f"{best:.0f}",
        "ShareOthers": f"{others:.0f}",
        "ShareExtras": f"{extras:.0f}",
        "ShareRest": f"{rest:.0f}",
        "ShareCommittee": f"{best + others:.0f}",
    }

    made_up = pd.DataFrame(load("method_check")["comparison"])
    for name, column in (("Coverage", "coverage"), ("UsualCoverage", "coverage_middle_95_percent")):
        values[f"{name}Low"] = f"{100 * made_up[column].min():.0f}"
        values[f"{name}High"] = f"{100 * made_up[column].max():.0f}"

    careless = {row["x"]: row["committee"]["value"] for row in load(f"runs/{CARELESS}")["rows"]}
    values["Careless"] = worth(careless[10])

    mtbench = bars(MTBENCH)
    values["MtMajority"] = f"{mtbench['majority of experts, undecided pairs dropped']['value']:.0f}"
    values["MtOneAll"] = f"{mtbench['one expert, all pairs kept']['value']:.0f}"
    known = load("known_answer")
    published = [row["published"] for row in known["rows"].values()]
    values["MtLowest"], values["MtHighest"] = worth(min(published)), worth(max(published))
    return values


def with_interval(
    name: str, entry: dict[str, float], how: Callable[[float], str]
) -> dict[str, str]:
    """A number and the two ends of its interval: \\Gain, \\GainLow and \\GainHigh."""
    return {name + end: how(entry[end.lower() or "value"]) for end in ("", "Low", "High")}


def followup_numbers() -> dict[str, str]:
    """The numbers of the follow-up report, on more questions and on one judge of today."""
    questions, modern = load("more_questions/result"), load("modern_judge/result")
    looked, stressed = load("more_questions/exploratory"), load("modern_judge/exploratory")
    explained = questions["part of what a perfect judge could explain"]
    inside = looked["second dataset"]["comparisons"]
    leak = stressed["could Opus know the votes?"]
    values = {
        "PairsTwo": str(questions["pairs"]),
        "PairsThree": f"{modern['pairs']:,}".replace(",", "{,}"),
        "Chatbots": str(modern["chatbots"]),
    }

    for name, key, how in (
        ("Checklist", "checklist gain", more),
        ("Against", "best judge with checklist against all judges", more),
    ):
        values |= with_interval(name, questions["main"][key], how)
    for name, key in (
        ("HaikuOne", "haiku, one question"),
        ("HaikuList", "haiku, checklist"),
        ("SonnetOne", "sonnet, one question"),
        ("SonnetList", "sonnet, checklist"),
        ("OpusOne", "opus, one question"),
        ("OpusList", "opus, checklist"),
        ("FourOne", "all judges, one question"),
        ("Limit", "limit"),
    ):
        values |= with_interval(name, questions["description"][f"τ {key}"], worth)
    for name, key in (
        ("PartOpusOne", "opus, one question"),
        ("PartFourOne", "all judges, one question"),
        ("PartOpusList", "opus, checklist"),
    ):
        values[name] = f"{100 * explained[key]:.0f}"
    for name, key in (
        ("Full", "adding full to the vote, one reader"),
        ("ListOverFull", "checklist against vote and full, one reader"),
        ("Words", "adding length to the vote"),
        ("ListOverWords", "checklist against vote and length"),
        ("FullOverWords", "adding full to vote and length, one reader"),
    ):
        values |= with_interval(name, inside[key], more)

    old, second = modern["main"].values()
    values |= with_interval("New", old, more) | with_interval("Second", second, more)
    values |= {"NewAhead": str(old["better for"]), "SecondAhead": str(second["better for"])}
    for name, key in (
        ("Old", "32 old judges"),
        ("Gpt", "GPT-4 Turbo"),
        ("NewOne", "Opus, one vote"),
        ("NewTwo", "Opus, two questions"),
        ("NewOld", "32 old judges and Opus with two questions"),
    ):
        values |= with_interval(name, modern["τ"][key], worth)
    values |= with_interval("OldOnTop", modern["description"]["32 old judges on top of Opus"], more)
    for name, key in (
        ("Alone", "second question alone against both"),
        ("NoSteps", "both without the steps against 32 old judges"),
        ("NoStepsVote", "vote without the steps against 32 old judges"),
        ("Short", "short texts: both against 32 old judges"),
        ("Long", "long texts: both against 32 old judges"),
        ("Similar", "answers of similar length: both against 32 old judges"),
    ):
        values |= with_interval(name, stressed["comparisons"][key], more)

    known = leak["gain over the 32 old judges if part of the pairs were known by heart"]
    values |= {f"Known{word}": more(known[f"{part}%"]) for part, word in KNOWN.items()}
    values["United"] = str(leak["Opus votes against a united panel"])
    values["UnitedRight"] = f"{100 * leak['and the person agrees with Opus']:.0f}"
    values["Few"] = str(
        leak["pairs where at least 27 of the 31 other old judges vote against the person"]
    )
    for name, judge in (("Opus", "Opus"), ("Gpt", "GPT-4 Turbo")):
        values[f"{name}Agrees"] = f"{100 * leak['agrees with the person, all pairs'][judge]:.0f}"
        values[f"{name}AgreesFew"] = f"{100 * leak['agrees with the person there'][judge]:.0f}"
    return values


def committees_table() -> str:
    rules = pd.read_csv(RESULTS / "preregistered" / "committees.csv", index_col="rule")
    lines = []
    for members in ("top 3", "top 5", "top 16", "top 32", "one per family"):
        cells = []
        for voting in ("majority", "average", "ridge"):
            row = rules.loc[f"{voting}, {members}"]
            interval = f"{more(row['gain_low'])} to {more(row['gain_high'])}"
            cells.append(f"{worth(row['tau'])} & {more(row['gain'])} & {interval}")
        lines.append(f"{members.replace('top', 'best')} & {' & '.join(cells)} \\\\")
    return "\n".join(lines).replace("-", "$-$") + "\n"


def robustness_table() -> str:
    lines = []
    for row in pd.read_csv(RESULTS / "robustness.csv").itertuples():
        interval = "--"
        if not np.isnan(row.gain_low):
            interval = f"{more(row.gain_low)} to {more(row.gain_high)}"
        cells = [worth(row.committee), worth(row.compared_with), more(row.gain), interval]
        cells.append(f"{row.chatbots_ahead} of {row.chatbots}")
        lines.append(f"{str(row.variant).replace(',', '{,}')} & {' & '.join(cells)} \\\\")
    return "\n".join(lines) + "\n"


def main() -> None:
    note = "% Written by scripts/write_report_numbers.py from results/. Do not edit by hand.\n"
    for file, values in (("numbers", numbers()), ("followup-numbers", followup_numbers())):
        lines = [f"\\newcommand{{\\{name}}}{{{value}}}" for name, value in values.items()]
        text = "\n".join(lines).replace("{-", "{$-$")
        (OUT / f"{file}.tex").write_text(note + text + "\n")
    end = "\\bottomrule\n"  # LaTeX wants it in the same file as the last row
    (OUT / "table_committees.tex").write_text(note + committees_table() + end)
    (OUT / "table_robustness.tex").write_text(note + robustness_table() + end)


if __name__ == "__main__":
    main()
