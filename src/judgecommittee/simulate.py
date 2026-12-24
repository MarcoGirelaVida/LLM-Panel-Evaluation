"""Made-up votes with a known structure, to test the method before any real vote is used.

How a pair is made up
    1. Two chatbots meet. The real dataset has 20 chatbots, and we use their real numbers of pairs.
    2. The crowd leans towards one answer. The lean depends on how strong the two chatbots are and
       on the pair itself.
    3. One person votes. They follow the crowd's lean, but personal taste adds noise.
    4. Every judge votes. It sees the lean with some skill. Its mistakes have three sources: one
       that all judges share, one that similar judges share, and one of its own.
All hidden quantities are normal with variance 1, so the numbers below are shares of variance.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.estimators import Array
from judgecommittee.votes import Votes

# Number of pairs of each chatbot in Preference Dissection, from the dataset's metadata.
# fmt: off
PAIRS_PER_CHATBOT = np.array([
    928, 881, 775, 775, 772, 695, 656, 560, 544, 475,
    468, 441, 434, 429, 429, 420, 335, 169, 160, 134,
])
# fmt: on


def default_skill() -> Array:
    """32 judges, from weak to good."""
    return np.linspace(0.25, 0.85, 32)


def default_groups() -> NDArray[np.int64]:
    """Four groups of eight judges that resemble each other."""
    return np.repeat(np.arange(4), 8)


# The judges of the real dataset, for made-up tables in the same format.
JUDGE_NAMES: tuple[str, ...] = tuple(
    """
    gpt-3.5-turbo-1106 gpt-4-1106-preview llama-2-13b llama-2-13b-chat llama-2-70b
    llama-2-70b-chat llama-2-7b llama-2-7b-chat mistral-7b mistral-7b-instruct-v0.1
    mistral-7b-instruct-v0.2 mistral-8x7b mistral-8x7b-instruct-v0.1 qwen-14b qwen-14b-chat
    qwen-72b qwen-72b-chat qwen-7b qwen-7b-chat tulu-2-dpo-13b tulu-2-dpo-70b tulu-2-dpo-7b
    vicuna-13b-v1.5 vicuna-7b-v1.5 wizardLM-13b-v1.2 wizardLM-70b-v1.0 yi-34b yi-34b-chat
    yi-6b yi-6b-chat zephyr-7b-alpha zephyr-7b-beta
    """.split()  # noqa: SIM905 - one long list literal would be harder to read
)


@dataclass(frozen=True)
class World:
    """The knobs of a made-up world.

    The defaults roughly match what was published about Preference Dissection: judges agree with
    the human vote on 57 to 79% of the pairs, two judges of similar size give the same vote on
    about 85% of the pairs, and two judges of different size on about 74%.
    """

    human_signal: float = 0.80  # share of a person's vote that follows the crowd's lean
    chatbot_share: float = 0.35  # share of the lean that comes from the chatbots' strengths
    skill: Array = field(default_factory=default_skill)  # correlation of judge opinion and lean
    group: NDArray[np.int64] = field(default_factory=default_groups)
    shared_mistakes: float = 0.60  # share of a judge's mistakes that all judges make together
    group_mistakes: float = 0.25  # share of a judge's mistakes that its group makes together


def _meetings(pairs: int, rng: np.random.Generator) -> tuple[NDArray[np.int64], NDArray[np.int64]]:
    """Draw which two different chatbots meet in every pair."""
    share = PAIRS_PER_CHATBOT / PAIRS_PER_CHATBOT.sum()
    first = rng.choice(len(share), size=pairs, p=share)
    second = rng.choice(len(share), size=pairs, p=share)
    while (same := first == second).any():
        second[same] = rng.choice(len(share), size=int(same.sum()), p=share)
    return first, second


def _names(chatbots: NDArray[np.int64]) -> NDArray[np.str_]:
    return np.array([f"bot{c:02d}" for c in range(len(PAIRS_PER_CHATBOT))])[chatbots]


def make_votes(world: World, pairs: int, rng: np.random.Generator) -> Votes:
    """Draw a table of made-up votes."""
    first, second = _meetings(pairs, rng)
    strength = rng.permutation(np.linspace(-1, 1, len(PAIRS_PER_CHATBOT)))
    gap = strength[first] - strength[second]
    gap = gap / gap.std()
    lean = world.chatbot_share**0.5 * gap + (1 - world.chatbot_share) ** 0.5 * rng.normal(
        size=pairs
    )

    taste = rng.normal(size=pairs)
    human = np.sign(world.human_signal**0.5 * lean + (1 - world.human_signal) ** 0.5 * taste)

    judges = len(world.skill)
    everyone = rng.normal(size=(pairs, 1))
    groups = rng.normal(size=(pairs, int(world.group.max()) + 1))[:, world.group]
    own = rng.normal(size=(pairs, judges))
    own_share = 1 - world.shared_mistakes - world.group_mistakes
    mistakes = (
        world.shared_mistakes**0.5 * everyone
        + world.group_mistakes**0.5 * groups
        + own_share**0.5 * own
    )
    opinion = world.skill * lean[:, None] + (1 - world.skill**2) ** 0.5 * mistakes
    return _table(first, second, human, np.sign(opinion))


def make_copycats(
    pairs: int, accuracy: float, copy_errors: Array, outsider: float, rng: np.random.Generator
) -> Votes:
    """A world in which we decide how much a committee can gain, down to nothing.

    Judge 0 agrees with the human vote with probability `accuracy`. The next judges copy the vote
    of judge 0 and sometimes flip it by accident, so they know nothing that judge 0 doesn't know.
    The last judge, the outsider, makes its own mistakes and agrees with the human vote with
    probability `outsider`. With `outsider` = 0.5 it only flips coins, and then no committee can
    beat judge 0. The larger `outsider`, the more a committee can gain.
    """
    first, second = _meetings(pairs, rng)
    strength = np.linspace(-1, 1, len(PAIRS_PER_CHATBOT))
    wins = 1 / (1 + np.exp(-1.5 * (strength[first] - strength[second])))
    human = np.where(rng.random(pairs) < wins, 1.0, -1.0)
    good = np.where(rng.random(pairs) < accuracy, human, -human)
    flips = np.where(rng.random((pairs, len(copy_errors))) < copy_errors, -1.0, 1.0)
    other = np.where(rng.random(pairs) < outsider, human, -human)
    return _table(
        first, second, human, np.column_stack([good, good[:, None] * flips, other[:, None]])
    )


def _table(
    first: NDArray[np.int64], second: NDArray[np.int64], human: Array, judges: Array
) -> Votes:
    names = tuple(f"judge{j:02d}" for j in range(judges.shape[1]))
    return Votes(_names(first), _names(second), human, judges, names, np.arange(len(human)))


def as_file_table(votes: Votes) -> pd.DataFrame:
    """The made-up votes in the file format of Preference Dissection, for tests and rehearsals."""

    def label(vote: float) -> str:
        return "response_1" if vote > 0 else "response_2"

    return pd.DataFrame(
        {
            "query": [f"Question {q}?" for q in votes.query],
            "response_1": [{"model": str(m)} for m in votes.model_1],
            "response_2": [{"model": str(m)} for m in votes.model_2],
            "preference_labels": [
                {"human": label(h), **dict(zip(votes.judge_names, map(label, j), strict=True))}
                for h, j in zip(votes.human, votes.judges, strict=True)
            ],
        }
    )
