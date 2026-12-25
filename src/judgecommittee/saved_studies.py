"""Studies 2 to 7 on the panel's Experiments page. They only show results that scripts have saved.

Each study had a written plan before its first comparison (docs/AI/pilot/plan-2.md to plan-7.md).
"""

from __future__ import annotations

import json
from typing import Any

from judgecommittee import blocks
from judgecommittee.blocks import Block
from judgecommittee.data import RAW
from judgecommittee.experiments import Run, experiment, interval
from judgecommittee.studies import TWICE, WORTH, in_words

RESULTS = RAW.parents[1] / "results"


def _saved(name: str) -> Any:
    """A result that a script has written. Nothing is computed again here."""
    path = RESULTS / name
    if not path.exists():
        raise ValueError(f"{path.name} is missing. The scripts in scripts/ write it")
    return json.loads(path.read_text())


def _worth(rows: dict[str, Any], names: dict[str, tuple[str, str]]) -> list[dict[str, Any]]:
    """Bars for some saved values of τ. names: saved name -> (label, role)."""
    return [
        {
            "label": label,
            "role": role,
            **interval({k: rows[name][k] for k in ("value", "low", "high")}, 100),
        }
        for name, (label, role) in names.items()
    ]


def _comparisons(title: str, rows: dict[str, Any], note: str) -> Block:
    return blocks.table(
        title,
        ["comparison", "ratio", "low", "high"],
        [[name, r["value"], r["low"], r["high"]] for name, r in rows.items()],
        note,
    )


@experiment("Saved: more questions, or more judges?", uses_setup=False, minutes=0.01)
def second_study(run: Run) -> list[Block]:
    """The second study, on other data (MultiPref, 599 pairs with four human votes each). Is it
    better to ask one judge a checklist of seven questions, or to ask more judges one question?
    Shows the saved result of scripts/run_more_questions.py. The plan is docs/AI/pilot/plan-2.md."""
    result, more = _saved("more_questions/result.json"), _saved("more_questions/exploratory.json")
    main = result["main"]
    tau = result["description"]
    rows = _worth(
        tau,
        {
            "τ gpt-4-turbo, one question": ("GPT-4 Turbo, one question", "plain"),
            "τ haiku, one question": ("Haiku, one question", "plain"),
            "τ haiku, checklist": ("Haiku, checklist", "committee"),
            "τ sonnet, one question": ("Sonnet, one question", "plain"),
            "τ sonnet, checklist": ("Sonnet, checklist", "committee"),
            "τ opus, one question": ("Opus, one question", "plain"),
            "τ opus, checklist": ("Opus, checklist", "committee"),
            "τ all judges, one question": ("all four judges, one question", "baseline"),
            "τ everything": ("all judges, all answers", "baseline"),
        },
    )
    limit = 100 * tau["τ limit"]["value"]
    return [
        blocks.text(
            f"A checklist makes a judge better: {in_words_97(main['checklist gain'])} per human "
            "vote, as planned. One judge with a checklist against four judges with one question: "
            f"{in_words_97(main['best judge with checklist against all judges'])}, so no clear "
            "difference, but it takes one reading instead of four."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, (limit, "a perfect judge")),
        _comparisons(
            "Why does the checklist help? (looked up afterwards, not planned)",
            more["second dataset"]["comparisons"],
            "“Full” is the question which answer gives more of what the person needs. “Length” "
            "is the free word count.",
        ),
    ]


@experiment("Saved: one judge of today against 32 old ones", uses_setup=False, minutes=0.01)
def third_study(run: Run) -> list[Block]:
    """The third study, on 1,500 pairs of our dataset. Claude Opus 5.6 answers two questions: which
    answer is better, and which gives more of what the person needs? Shows the saved result of
    scripts/run_modern_judge.py. The plan is docs/AI/pilot/plan-3.md. To try it yourself, choose
    "Claude Opus 5.6" under "Extra information" in the Lab."""
    result, more = _saved("modern_judge/result.json"), _saved("modern_judge/exploratory.json")
    old, second = result["main"].values()
    rows = _worth(
        result["τ"],
        {
            "words alone": ("word count alone", "plain"),
            "GPT-4 Turbo": ("GPT-4 Turbo (2023), one vote", "plain"),
            "32 old judges": ("32 old judges (2023)", "baseline"),
            "Opus, one vote": ("Opus, one vote", "committee"),
            "Opus, vote and words": ("Opus, vote and word count", "committee"),
            "Opus, two questions": ("Opus, two questions", "committee"),
            "32 old judges and Opus with two questions": ("Opus and the 32 together", "committee"),
        },
    )
    leak = more["could Opus know the votes?"]
    there = leak["agrees with the person there"]
    return [
        blocks.text(
            f"Opus with two questions against the ridge committee: {in_words_97(old)} per human "
            f"vote, better for {old['better for']} of {result['chatbots']} chatbots. The second "
            f"question on top of the vote and the word count: {in_words_97(second)}."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, TWICE),
        blocks.text(
            "A warning. The human votes of this dataset have been public since 2023, so Opus may "
            "have seen some of them in its training. On the "
            f"{leak['pairs where at least 27 of the 31 other old judges vote against the person']} "
            "pairs where nearly all old judges vote against the person, Opus sides with the person "
            f"in {there['Opus']:.0%}, GPT-4 Turbo in {there['GPT-4 Turbo']:.0%}. A judge that "
            "reads better would do that too, so this doesn't prove a leak, and nothing here can "
            "exclude one."
        ),
        _comparisons(
            "How solid is it? (looked up afterwards, not planned)",
            more["comparisons"],
            "“Without the steps”: only which answer, not whether clearly or slightly.",
        ),
    ]


@experiment("Saved: judges choose the pairs", uses_setup=False, minutes=0.01)
def fourth_study(run: Run) -> list[Block]:
    """The fourth study. The judges say where they are unsure, and people vote on these pairs more
    often. Does that help? Shows the saved result of scripts/run_choosing.py. The plan is
    docs/AI/pilot/plan-4.md."""
    result, more = _saved("choosing/result.json"), _saved("choosing/exploratory.json")
    committee, agents = result["main"].values()
    rows = _worth(
        result["τ"],
        {
            "committee, by chance": ("32 judges, pairs drawn by chance", "baseline"),
            "committee, chosen": ("32 judges choose the pairs", "committee"),
            "agents, by chance": ("AI agents: sessions drawn by chance", "baseline"),
            "agents, chosen": ("AI agents: the judge chooses", "committee"),
        },
    )
    sure = more["share of pairs, by how sure the committee is"]
    return [
        blocks.text(
            f"Yes, but only a little: {in_words_97(committee)} per human vote for the committee, "
            f"and {in_words_97(agents)} on the sessions of AI agents (fifth study)."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 100, TWICE),
        blocks.text(
            "Why so little? Choosing helps if the judges are very sure on some pairs and clueless "
            "on others. But ours are almost always “fairly sure”:"
        ),
        blocks.bars(
            "How sure is the committee?",
            [
                {"label": f"{name.replace('101%', '100%')} sure", "value": 100 * v, "role": "plain"}
                for name, v in sure.items()
            ],
            "share of the pairs (%)",
        ),
        blocks.text(
            "The method is known (active statistical inference). For plain averages others also "
            "found small gains: 2% and 8% in Gligorić et al. (2024)."
        ),
    ]


@experiment("Saved: listen to the person or to the AI agent?", uses_setup=False, minutes=0.01)
def fifth_study(run: Run) -> list[Block]:
    """The fifth study, on other data: 1,494 sessions of people with 32 AI agents (Agent Arena).
    A judge guesses if the person will say that the task is done. Should it read what the person
    wrote, or the agent's own report? Shows the saved result of scripts/run_agents.py. The plan is
    docs/AI/pilot/plan-5.md."""
    result, more = _saved("agents/result.json"), _saved("agents/exploratory.json")
    old = _saved("agents/first_cut/result.json")["main"]
    judge, person = result["main"].values()
    rows = _worth(
        result["τ"],
        {
            "free numbers": ("free numbers, such as the length", "plain"),
            "only the agent": ("judge reads the agent's report", "baseline"),
            "only the person": ("judge reads the person's words", "committee"),
            "person and agent": ("judge reads both", "committee"),
            "all three readings": ("all three together", "committee"),
        },
    )
    order = more["order of the 32 agents, correlation with sessions not drawn"]
    names = {"47 people": "47 people per agent", "judge, both": "the judge, on the same sessions"}
    return [
        blocks.text(
            f"The judge helps a little: {in_words_97(judge)} per human answer. Whether it should "
            f"listen to the person instead of the agent stays open: {in_words_97(person)}."
        ),
        blocks.bars("What 100 human answers are worth", rows, WORTH, 100),
        blocks.text(
            "A mistake that we found and repaired. At first the judge had read too far: in 609 "
            "sessions it saw text that was written after the person had clicked yes or no. With "
            "this mistake the second comparison looked clear "
            f"({in_words_97(list(old.values())[1])}). With the texts cut at the click it isn't. "
            "The first result stays in results/agents/first_cut."
        ),
        blocks.bars(
            "Which agents are good? Agreement with other sessions of the same agents",
            [
                {
                    "label": label,
                    "role": "plain" if name == "47 people" else "committee",
                    **dict(zip(("value", "low", "high"), order[name], strict=True)),
                }
                for name, label in names.items()
            ],
            "correlation (1 = the same order)",
            note="Looked up afterwards, not planned. The judge sorts the 32 agents better than 47 "
            "answers of people do, but its level is off: it is 13 points stricter than people.",
        ),
    ]


@experiment("Saved: a head start from the judges", uses_setup=False, minutes=0.01)
def sixth_study(run: Run) -> list[Block]:
    """The sixth study. Before anybody votes, the judges guess the win rate, and people's votes
    correct this guess step by step. That is stronger, but no longer safe for every chatbot. Shows
    the saved result of scripts/run_head_start.py. The plan is docs/AI/pilot/plan-6.md."""
    result = _saved("head_start/result.json")
    better, twice = result["main"].values()
    rows = _worth(
        {name: _hundredth(v) for name, v in result["worth, in human votes"].items()},
        {
            "100 votes, people alone": ("people alone", "plain"),
            "100 votes, committee": ("32 judges correct the poll", "baseline"),
            "100 votes, judges alone": ("the judges' guess alone, no vote", "plain"),
            "100 votes, head start": ("head start and 100 votes", "committee"),
        },
    )
    inside = result["95% intervals that contain the truth, average and worst chatbot"]
    average, worst = inside["head start"]
    return [
        blocks.text(
            f"The error is {better['value']:.2f} times smaller than without a head start (97.5% "
            f"interval {better['low']:.2f} to {better['high']:.2f}). Whether 100 votes are then "
            f"worth more than 200 is not clear ({twice['value']:.2f} times 200, {twice['low']:.2f} "
            f"to {twice['high']:.2f})."
        ),
        blocks.bars("What 100 human votes are worth", rows, WORTH, 0, TWICE),
        blocks.text(
            "The price: a head start is right on average, not for every chatbot. The 95% intervals "
            f"contain the truth in {average:.0%} of the polls, but for GPT-4 only in {worst:.0%}. "
            "With only 16 chatbots our own intervals are also too short, above all if one chatbot "
            "is as special as GPT-4."
        ),
        blocks.text(
            "Not new: PAS (2502.14166), Conformal Elo (2606.13221) and ANCHOR (2609.19599) do this "
            "better. The study only shows what their extra assumption buys and costs here."
        ),
    ]


@experiment("Saved: the first question again, with newer chatbots", uses_setup=False, minutes=0.01)
def seventh_study(run: Run) -> list[Block]:
    """The seventh study: committee against best judge once more, on 37,000 duels from 2024 and 2025
    with newer, open judges. Shows the saved results of scripts/run_new_chatbots.py. The
    plan is docs/AI/pilot/plan-7.md. The judges' marks come from Kargi and Salinas (2606.13221)."""
    result, more = _saved("new_chatbots/result.json"), _saved("new_chatbots/exploratory.json")
    one_mark = _saved("new_chatbots/one_mark.json")
    old, new = result["lmarena100k"], result["lmarena140k"]
    hard_old, hard_new = (r["strict: six marks and the verdict"]["gain"] for r in (old, new))
    shown = [
        blocks.text(
            "The committee still wins, but by very little. Duels of 2024: "
            f"{in_words_97(old['main'])} per human vote. Duels of 2025: "
            f"{in_words_97(new['main'])}. In the first study it was 8.9%. If every judge may use "
            f"all that it said, the gain is {in_words_97(hard_old)} and "
            f"{in_words_97(hard_new)}."
        )
    ]
    names = {
        "best judge, only who is better": ("best judge says only who is better", "baseline"),
        "committee, only who is better": ("committee, each says only who is better", "committee"),
        "committee, helpfulness": ("committee, each gives one mark for helpfulness", "committee"),
        "best judge, one number": ("best judge gives marks, we use the average", "baseline"),
        "committee, one number": ("committee gives marks, we use the averages", "committee"),
        "best judge, all marks": ("best judge gives marks, we use everything", "baseline"),
        "committee, all marks": ("committee gives marks, we use everything", "committee"),
    }
    for name, year in (("lmarena100k", "2024, 8 judges"), ("lmarena140k", "2025, 7 judges")):
        rows = _worth(more[name]["worth"] | one_mark[name]["worth"], names)
        shown.append(blocks.bars(f"What 100 human votes are worth ({year})", rows, WORTH, 100))
    return [
        *shown,
        blocks.text(
            "Looked up afterwards, not planned: a mark from 1 to 10 says more than a yes or no. "
            "One judge that gives six marks is about as good as the whole committee if each member "
            "gives only one mark. Best is a committee that gives all its marks, but it costs seven "
            "or eight times as much as one judge."
        ),
    ]


def _hundredth(row: dict[str, float]) -> dict[str, float]:
    return {k: v / 100 for k, v in row.items()}


def in_words_97(gain: dict[str, Any]) -> str:
    """A main comparison. Every study has two of them, so each gets 97.5%."""
    return in_words(gain).replace("95%", "97.5%")
