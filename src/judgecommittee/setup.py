"""One experiment is described by one `Setup`. Its default values are the preregistered analysis.

Every field also says how the control panel shows it (label, help, control). A new setting only has
to be added here and used in `engine.py`. A setting with a `simple` label, in everyday words, is also
part of the panel's simple view, and `simple_options` renames its choices there.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, field, fields
from typing import Any

from judgecommittee.rules import RULES

GROUPS = {
    "committee": "Committee",
    "baseline": "Compared with",
    "learning": "Learning the weights",
    "data": "Data",
}


def setting(default: Any, group: str, label: str, help: str, control: str, **more: Any) -> Any:
    """A field of `Setup` together with everything the panel needs to draw its control."""
    return field(
        default=default,
        metadata={"group": group, "label": label, "help": help, "control": control, **more},
    )


@dataclass(frozen=True)
class Setup:
    members: str = setting(
        "best",
        "committee",
        "Members",
        "Who sits in the committee.",
        "options",
        options={
            "best": [
                "Best judges",
                "The judges that agree most often with people on the pairs they learn from.",
            ],
            "one per family": [
                "One per family",
                "The best judge of each family, such as Qwen or Llama 2.",
            ],
            "random": [
                "Random",
                "Judges drawn at random. A reference: does choosing help at all?",
            ],
            "chosen": ["My choice", "Click the seats of the committee to add or remove judges."],
        },
        simple="Who is in the team?",
        simple_options={"best": "The best ones", "random": "Drawn by lot"},
    )
    k: int = setting(
        32,
        "committee",
        "Number of members",
        "How many judges sit in the committee.",
        "slider",
        min=1,
        max=32,
        step=1,
        shown_if={"members": ["best", "random"]},
        sweep=[1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 28, 32],
        simple="How many judges?",
    )
    draw: int = setting(
        1,
        "committee",
        "Random draw",
        "Another number draws another random committee.",
        "slider",
        min=1,
        max=50,
        step=1,
        shown_if={"members": ["random"]},
        simple="Draw again",
        sweep=list(range(1, 21)),
    )
    chosen: tuple[str, ...] = setting(
        (),
        "committee",
        "Chosen judges",
        "The judges you picked.",
        "judges",
        shown_if={"members": ["chosen"]},
        simple="Your judges",
    )
    voting: str = setting(
        "ridge",
        "committee",
        "Voting rule",
        "How the votes of the members become one score.",
        "options",
        options={name: [name.capitalize(), rule.help] for name, rule in RULES.items()},
        simple="How do they vote?",
        simple_options={
            "majority": "The majority wins",
            "average": "Clear wins count more",
            "log-odds": "Better judges count more",
            "ridge": "Better ones more, copycats less",
        },
    )
    penalty: float = setting(
        100.0,
        "committee",
        "Ridge penalty",
        "Pulls the weights towards zero. High values protect against learning from noise.",
        "slider",
        min=0.1,
        max=100000,
        scale="log",
        shown_if={"voting": [n for n, r in RULES.items() if r.uses_penalty]},
        sweep=[0.1, 1, 10, 30, 100, 300, 1000, 3000, 10000, 30000, 100000],
    )
    length: bool = setting(
        False,
        "committee",
        "Answer length joins as a judge",
        "Adds a member that is no LLM: it always votes for the longer answer.",
        "toggle",
    )
    extras: tuple[str, ...] = setting(
        (),
        "committee",
        "Extra information",
        "Things the ridge rule may use besides the votes. Each gets its own weights.",
        "several",
        options={
            "checklist": [
                "GPT-4 checklist",
                "GPT-4 Turbo also rated both answers on 20 points and listed their errors.",
            ],
            "layout": [
                "Length and layout",
                "Words, lists, code and refusals, counted by a script.",
            ],
            "opponent": [
                "Opponent",
                "Which chatbot gave the other answer. Weak opponents are beaten more often.",
            ],
            "opus vote": [
                "Claude Opus 5.6: vote",
                "Which answer is better? It read 1,500 pairs. Only these are used then.",
            ],
            "opus full": [
                "Claude Opus 5.6: gives more",
                "Which answer gives more of what the person needs? Also on 1,500 pairs only.",
            ],
        },
        shown_if={"voting": [n for n, r in RULES.items() if r.uses_penalty]},
    )
    baseline: str = setting(
        "best single",
        "baseline",
        "Baseline",
        "What the committee has to beat.",
        "options",
        options={
            "best single": ["Best single judge", "The judge that does best on the training pairs."],
            "hindsight": [
                "Best in hindsight",
                "The judge that turns out best on the graded pairs. Nobody can know it in advance.",
            ],
            "one judge": ["A judge I pick", "Always the same judge."],
            "length": ["Answer length", "Always votes for the longer answer."],
            "nobody": ["People only", "No judge at all."],
        },
        simple="Compare the team with",
        simple_options={"best single": "The best judge alone", "nobody": "No judges at all"},
    )
    baseline_judge: str = setting(
        "gpt-4-1106-preview",
        "baseline",
        "Judge",
        "The judge to compare with.",
        "judge",
        shown_if={"baseline": ["one judge"]},
        simple="Which judge?",
    )
    learn_from: str = setting(
        "other chatbots",
        "learning",
        "Learn from",
        "Which human votes may be used to choose judges and weights.",
        "options",
        options={
            "other chatbots": [
                "Other chatbots",
                "Votes on pairs without the graded chatbot. No vote is used twice.",
            ],
            "same votes": [
                "The same few votes",
                "The n votes that also grade the chatbot, split so that no vote is used twice.",
            ],
            "cheating": [
                "Cheating",
                "The graded pairs themselves. Shows how much cheating would fake.",
            ],
        },
        simple="Where do the judges practise?",
        simple_options={
            "other chatbots": "On other chatbots",
            "same votes": "On the same few votes",
            "cheating": "On the exam itself",
        },
    )
    n: int = setting(
        100,
        "learning",
        "Human votes per chatbot (n)",
        "How many human votes we pay for.",
        "slider",
        min=20,
        max=300,
        step=10,
        shown_if={"learn_from": ["same votes"]},
        sweep=[25, 50, 75, 100, 150, 200, 300],
        simple="How many people vote per chatbot?",
    )
    min_pairs: int = setting(
        400,
        "data",
        "Pairs a chatbot needs",
        "Chatbots with fewer pairs are not graded. With few pairs the saving looks a bit too high.",
        "slider",
        min=20,
        max=800,
        step=10,
        sweep=[100, 200, 300, 400, 500, 600, 700],
    )
    question_types: tuple[str, ...] = setting(
        (),
        "data",
        "Question types",
        "Only use questions of these types. None selected means all.",
        "chips",
        source="question_types",
    )
    types_limit: str = setting(
        "grading",
        "data",
        "The question types limit",
        "Whether the weights are still learned from all question types.",
        "options",
        options={
            "grading": ["Grading", "The weights are still learned from all question types."],
            "both": [
                "Learning too",
                "The weights are learned from these types only, so from far fewer votes.",
            ],
        },
        needs="question_types",
    )
    new_judge_pairs: bool = setting(
        False,
        "data",
        "Grade on the pairs that Claude Opus 5.6 read",
        "Compare old committees with the new judge on the same 1,500 pairs. The weights of the old "
        "judges are still learned from all pairs.",
        "toggle",
    )
    leave_out: tuple[str, ...] = setting(
        (),
        "data",
        "Leave out chatbots",
        "Remove all pairs with these chatbots, for example the strongest ones.",
        "chips",
        source="chatbots",
    )
    share: int = setting(
        100,
        "data",
        "Share of the pairs used",
        "What if the dataset were smaller?",
        "slider",
        min=10,
        max=100,
        step=5,
        unit="%",
        sweep=[20, 30, 40, 50, 60, 70, 80, 90, 100],
    )
    noise: int = setting(
        0,
        "data",
        "Human votes flipped at random",
        "What if people voted more carelessly?",
        "slider",
        min=0,
        max=40,
        step=1,
        unit="%",
        sweep=[0, 5, 10, 15, 20, 25, 30, 40],
        simple="Careless people",
    )

    @classmethod
    def read(cls, values: Mapping[str, Any]) -> Setup:
        """A setup from values in a file or from the panel. Missing values stay at the default."""
        known = {f.name: f for f in fields(cls)}
        unknown = set(values) - set(known)
        if unknown:
            raise ValueError(f"unknown settings: {sorted(unknown)}")
        clean: dict[str, Any] = {}
        for name, value in values.items():
            default: Any = known[name].default
            info = known[name].metadata
            if isinstance(default, tuple):
                value = tuple(sorted(str(v) for v in value))
            else:
                value = type(default)(value)
            chosen = value if isinstance(value, tuple) else (value,)
            if "options" in info and not set(chosen) <= set(info["options"]):
                raise ValueError(f"{name} can't be {value!r}")
            if "min" in info and not info["min"] <= value <= info["max"]:
                raise ValueError(f"{name} must be between {info['min']} and {info['max']}")
            clean[name] = value
        return cls(**clean)

    def shown(self) -> dict[str, Any]:
        """Only the settings that matter here, for example no penalty for a majority vote."""
        values = asdict(self)
        return {
            f.name: values[f.name]
            for f in fields(self)
            if all(values[k] in allowed for k, allowed in f.metadata.get("shown_if", {}).items())
            and ("needs" not in f.metadata or values[f.metadata["needs"]])
        }

    def in_words(self, name: str) -> str:
        """The value of one setting as the panel shows it."""
        info = {f.name: f.metadata for f in fields(self)}[name]
        value = getattr(self, name)
        if "options" in info and isinstance(value, tuple):
            return ", ".join(info["options"][v][0] for v in value) or "none"
        if "options" in info:
            return str(info["options"][value][0])
        if isinstance(value, bool):
            return "yes" if value else "no"
        if isinstance(value, tuple):
            return ", ".join(value) if value else "all" if name == "question_types" else "none"
        return f"{value:g}{info.get('unit', '')}" if isinstance(value, (int, float)) else str(value)

    def changes(self, other: Setup | None = None) -> list[dict[str, str]]:
        """What differs from another setup, by default from the preregistered one."""
        other = other or PREREGISTERED
        mine, theirs = self.shown(), other.shown()
        if mine == theirs:
            return []
        labels = {f.name: f.metadata["label"] for f in fields(self)}
        return [
            {"name": n, "label": labels[n], "here": self.in_words(n), "there": other.in_words(n)}
            for n in mine
            if mine[n] != getattr(other, n)
        ]


PREREGISTERED = Setup()


def controls() -> Sequence[dict[str, Any]]:
    """The description of every setting, for the panel."""
    return [{"name": f.name, "default": f.default, **f.metadata} for f in fields(Setup)]
