"""Seventh study: does a committee still beat its best judge on newer chatbots, with newer judges?

The judges' scores come from Kargi & Salinas, "Conformal Elo" (arXiv 2606.13221), published under
CC BY 4.0 as `kbora/SoftElo` on Hugging Face. Two sets of duels from LMArena, 2024 and 2025, with
the vote of the person who asked. New for us:

    ties        a person can call a duel a tie. The vote is +1, 0 or -1 instead of +1 or -1, and
                a tie counts as half a win.
    scores      a judge gives every answer six marks from 1 to 10 instead of one vote. We subtract
                the marks of the two answers, so a positive gap speaks for the first answer.

Two ways to use what a judge said:

    one number  the average gap, bent into a belief between -1 and +1: tanh(b · gap / 2). A gap of 6
                then counts not much more than a gap of 4. The paper calls this "Soft-Elo".
    everything  all six gaps and the verdict, with learned weights. This makes a single judge as
                strong as we can, so it is the harder test for the committee.

Everything (b, the weights, and which judge is the best one) is learned on duels in which the graded
chatbot does not take part.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from scipy.stats import norm

from judgecommittee.choosing import logistic
from judgecommittee.committees import PENALTY
from judgecommittee.data import RAW
from judgecommittee.estimators import Array
from judgecommittee.same_votes import PARTS, REPEATS, ppi_in_parts
from judgecommittee.votes import Labels

CRITERIA = ("adherence", "clarity", "completeness", "factuality", "fluency", "helpfulness")
RULES = ("committee", "best judge", "plain average")
SHARED = {"lmarena100k": 18_158, "lmarena140k": 18_927}  # duels that every judge scored


@dataclass(frozen=True)
class Duels:
    """Two answers per row. +1 speaks for the first chatbot, -1 for the second."""

    model_1: Labels
    model_2: Labels
    human: Array  # +1, 0 (tie) or -1
    answers: Array  # duels × judges × 7: the gap in each of the six marks, and the verdict
    judge_names: tuple[str, ...]
    log_length: Array  # log(length of the first answer / length of the second). Needs no judge

    def __len__(self) -> int:
        return len(self.human)

    def rows(self, keep: NDArray[Any]) -> Duels:
        """Some of the duels: by a mask, or by their numbers (which can repeat)."""
        return Duels(
            self.model_1[keep],
            self.model_2[keep],
            self.human[keep],
            self.answers[keep],
            self.judge_names,
            self.log_length[keep],
        )

    def of_judges(self, names: Collection[str]) -> Duels:
        """The same duels, seen by fewer judges."""
        chosen = [i for i, name in enumerate(self.judge_names) if name in names]
        kept = tuple(self.judge_names[i] for i in chosen)
        return replace(self, answers=self.answers[:, chosen], judge_names=kept)

    @property
    def gaps(self) -> Array:
        """Average gap over the six marks: duels × judges."""
        return np.asarray(self.answers[:, :, : len(CRITERIA)].mean(axis=2))

    def models(self, min_duels: int = 1) -> list[str]:
        names, counts = np.unique(np.concatenate([self.model_1, self.model_2]), return_counts=True)
        return [str(n) for n, c in zip(names, counts, strict=True) if c >= min_duels]

    def side(self, chatbot: str) -> Array:
        """+1 where the chatbot is the first one, -1 where it is the second, 0 where it is not."""
        first, second = self.model_1 == chatbot, self.model_2 == chatbot
        return np.asarray(first.astype(float) - second.astype(float))


# --- The files -------------------------------------------------------------------------------


def load_duels(name: str, folder: Path = RAW / "softelo", leave_out: Collection[str] = ()) -> Duels:
    """All duels of one set that every judge scored without a mistake ("shared" in the paper)."""
    tables = [pd.read_parquet(path) for path in sorted(folder.glob(f"{name}__*.parquet"))]
    if not tables:
        raise FileNotFoundError(f"no files of {name} in {folder}: run scripts/download_data.py")
    duels = to_duels([t for t in tables if t["judge"].iloc[0] not in leave_out])
    if not leave_out and len(duels) != SHARED[name]:
        raise ValueError(f"expected {SHARED[name]} duels in {name}, found {len(duels)}")
    return duels


def to_duels(tables: Sequence[pd.DataFrame]) -> Duels:
    """One table per judge -> the duels that all of them scored."""
    human, answers, lengths, judges = [], [], [], []
    for table in tables:
        t = table.set_index("battle_id").sort_index()
        marks = [
            np.array([[json.loads(row)[c] for c in CRITERIA] for row in t[side]], dtype=float)
            for side in ("scores_a", "scores_b")
        ]
        good = np.logical_and.reduce([((m >= 1) & (m <= 10)).all(axis=1) for m in marks])
        good &= ~t["parse_error"].to_numpy(dtype=bool) & t["judge_pref"].notna().to_numpy()
        # In the file, 0 means that the first answer wins and 1 that the second one does.
        verdict = 1 - 2 * t["judge_pref"].to_numpy(dtype=float)
        said = np.column_stack([marks[0] - marks[1], verdict])
        answers.append(pd.DataFrame(said, index=t.index)[good])
        human.append(t.loc[good, ["model_a", "model_b", "human_pref"]])
        lengths.append(t.loc[good, ["len_a", "len_b"]])
        judges.append(str(t["judge"].iloc[0]))
    shared = human[0].index
    for h in human[1:]:
        shared = shared.intersection(h.index)
    first = human[0].loc[shared]
    if any(not h.loc[shared].equals(first) for h in human):
        raise ValueError("the judges' files disagree about the chatbots or the human vote")
    size = pd.concat(lengths).groupby(level=0).first().loc[shared]  # two files lack the lengths
    return Duels(
        first["model_a"].to_numpy(dtype=np.str_),
        first["model_b"].to_numpy(dtype=np.str_),
        1 - 2 * first["human_pref"].to_numpy(dtype=np.float64),
        np.stack([a.loc[shared].to_numpy() for a in answers], axis=1),
        tuple(judges),
        np.asarray(np.log((size["len_a"] + 1) / (size["len_b"] + 1)), dtype=np.float64),
    )


# --- What a judge says, as columns of numbers --------------------------------------------------


def bend(gaps: Array, human: Array) -> Array:
    """For every judge the slope b that makes tanh(b · gap / 2) fit the votes best.

    This is logistic regression without a constant, where a tie counts as half a win.
    """
    ones = np.ones(len(human))
    fits = [logistic(gaps[:, [j]], (human + 1) / 2, ones)[0] for j in range(gaps.shape[1])]
    return np.array(fits)


def one_number(duels: Duels, train: NDArray[np.bool_]) -> Array:
    gaps = duels.gaps
    return np.tanh(gaps * bend(gaps[train], duels.human[train]) / 2)


def everything(duels: Duels, train: NDArray[np.bool_]) -> Array:
    """Six gaps and the verdict of every judge, side by side. Nothing to learn here."""
    return duels.answers.reshape(len(duels), -1)


Columns = Callable[[Duels, NDArray[np.bool_]], Array]


# --- Sums, for many bootstrap samples at once --------------------------------------------------


@dataclass(frozen=True)
class Sums:
    """All that ridge regression and τ need. One entry per bootstrap sample. Last column: human."""

    products: Array  # samples × columns × columns: Σ column_i · column_j
    totals: Array  # samples × columns: Σ column, seen from the graded chatbot
    count: Array  # samples: number of duels


def add_up(table: Array, side: Array, times: Array) -> Sums:
    """`times` (samples × duels) says how often every duel is in every sample."""
    size = table.shape[1]
    i, j = np.triu_indices(size)
    upper = times @ (table[:, i] * table[:, j])
    products = np.empty((len(times), size, size))
    products[:, i, j] = upper
    products[:, j, i] = upper
    return Sums(products, times @ (table * side[:, None]), times.sum(axis=1))


def learn(train: Sums, columns: NDArray[np.int64]) -> tuple[Array, Array]:
    """Ridge weights for some of the columns, and how much of the training votes they explain.

    Every column is first brought to the same size. Then the penalty means what it meant in the
    first study: as if there were 100 more duels in which every judge is useless.
    """
    a = train.products[:, columns[:, None], columns]
    b = train.products[:, columns, -1]
    size = np.sqrt(np.einsum("sii->si", a) / train.count[:, None])
    scaled = a / (size[:, :, None] * size[:, None, :]) + PENALTY * np.eye(len(columns))
    w = np.linalg.solve(scaled, (b / size)[:, :, None])[:, :, 0] / size
    return w, 2 * np.einsum("si,si->s", w, b) - np.einsum("si,sij,sj->s", w, a, w)


def log_worth(own: Sums, weights: Array) -> Array:
    """log τ of a score, with τ = 1 / (1 - ρ²) and ρ taken over the duels of the graded chatbot.

    The human vote can be 0 here, so its variance is not simply 1 - mean².
    """
    n = own.count
    mean = np.einsum("sj,sj->s", weights, own.totals[:, :-1]) / n
    mean_human = own.totals[:, -1] / n
    spread = np.einsum("si,sij,sj->s", weights, own.products[:, :-1, :-1], weights) / n - mean**2
    spread_human = own.products[:, -1, -1] / n - mean_human**2
    together = np.einsum("sj,sj->s", weights, own.products[:, :-1, -1]) / n - mean * mean_human
    return np.asarray(-np.log(1 - together**2 / (spread * spread_human)))


# --- The comparison ----------------------------------------------------------------------------


def samples(duels: Duels, draws: int, rng: np.random.Generator) -> Array:
    """First row: every duel once. Then `draws` bootstrap samples: duels drawn with replacement."""
    n = len(duels)
    again = rng.multinomial(n, np.full(n, 1 / n), size=draws)
    return np.vstack([np.ones((1, n)), again]).astype(float)


def compare(duels: Duels, chatbots: Sequence[str], columns: Columns, times: Array) -> Array:
    """log τ for every sample, chatbot and rule (see RULES).

    The slopes b are learned once per chatbot and stay the same in all bootstrap samples. They rest
    on more than 14,000 duels and hardly move. The weights and the choice of the best judge are
    learned again in every sample.
    """
    judges = len(duels.judge_names)
    found = np.empty((len(times), len(chatbots), len(RULES)))
    for c, chatbot in enumerate(chatbots):
        side = duels.side(chatbot)
        train = side == 0
        table = np.column_stack([columns(duels, train), duels.human])
        others = add_up(table[train], side[train], times[:, train])
        own = add_up(table[~train], side[~train], times[:, ~train])
        width = (table.shape[1] - 1) // judges  # columns per judge
        each = [learn(others, np.arange(j * width, (j + 1) * width)) for j in range(judges)]
        best = np.argmax(np.stack([fit for _, fit in each]), axis=0)
        alone = np.zeros((len(times), judges, width, judges))
        for j, (w, _) in enumerate(each):
            alone[:, j, :, j] = w
        only_best = np.eye(judges)[best]
        committee, _ = learn(others, np.arange(judges * width))
        equal = np.ones((len(times), judges))
        for r, weights in enumerate(
            (
                committee,
                np.einsum("sjkl,sl->sjk", alone, only_best).reshape(len(times), -1),
                # Every judge alone predicts the vote. The plain average gives each the same say.
                np.einsum("sjkl,sl->sjk", alone, equal).reshape(len(times), -1),
            )
        ):
            found[:, c, r] = log_worth(own, weights)
    return found


def interval(logs: Array, level: float) -> dict[str, float]:
    """exp of the first value, ± z · spread of the others on the log scale."""
    reach = float(norm.ppf(0.5 + level / 2)) * float(logs[1:].std(ddof=1))
    low, value, high = np.exp([logs[0] - reach, logs[0], logs[0] + reach])
    return {"value": float(value), "low": float(low), "high": float(high)}


def gain(logs: Array, rule: str, baseline: str) -> Array:
    """Per sample: average over chatbots of log(τ of the rule / τ of the baseline)."""
    return np.asarray((logs[:, :, RULES.index(rule)] - logs[:, :, RULES.index(baseline)]).mean(1))


# --- Further looks -----------------------------------------------------------------------------


def growing(duels: Duels, chatbots: Sequence[str]) -> pd.DataFrame:
    """Every judge alone, and committees of the best 1, 2, 3 … judges. One number per judge."""
    judges = len(duels.judge_names)
    once = np.ones((1, len(duels)))
    single = np.empty((len(chatbots), judges))
    size = np.empty((len(chatbots), judges))
    for c, chatbot in enumerate(chatbots):
        side = duels.side(chatbot)
        train = side == 0
        table = np.column_stack([one_number(duels, train), duels.human])
        others = add_up(table[train], side[train], once[:, train])
        own = add_up(table[~train], side[~train], once[:, ~train])
        fits = [float(learn(others, np.array([j]))[1][0]) for j in range(judges)]
        order = np.argsort(-np.array(fits), kind="stable")
        for k in range(judges):
            single[c, k] = log_worth(own, np.eye(judges)[[k]])[0]
            members = order[: k + 1]
            weights = np.zeros((1, judges))
            weights[:, members] = learn(others, members)[0]
            size[c, k] = log_worth(own, weights)[0]
    rows = [
        {"kind": "one judge", "name": name, "tau": t}
        for name, t in zip(duels.judge_names, np.exp(single.mean(axis=0)), strict=True)
    ]
    rows += [
        {"kind": "best judges together", "name": str(k + 1), "tau": t}
        for k, t in enumerate(np.exp(size.mean(axis=0)))
    ]
    return pd.DataFrame(rows)


def with_old_weights(old: Duels, new: Duels, chatbots: Sequence[str], times: Array) -> Array:
    """log τ on the new duels when everything was learned on the old ones.

    The result has the shape samples × chatbots × rules, like that of `compare`. Duels of a chatbot
    that is in both sets are left out of the old ones.
    """
    both = set(old.models()) & set(new.models())
    old = old.rows(~np.isin(old.model_1, list(both)) & ~np.isin(old.model_2, list(both)))
    slopes = bend(old.gaps, old.human)
    table = np.column_stack([np.tanh(old.gaps * slopes / 2), old.human])
    learned = add_up(table, np.zeros(len(old)), np.ones((1, len(old))))
    judges = len(old.judge_names)
    each = [learn(learned, np.array([j])) for j in range(judges)]
    best = int(np.argmax([fit[0] for _, fit in each]))
    alone = np.array([w[0, 0] for w, _ in each])
    rules = (learn(learned, np.arange(judges))[0][0], np.eye(judges)[best], alone)
    table = np.column_stack([np.tanh(new.gaps * slopes / 2), new.human])
    found = np.empty((len(times), len(chatbots), len(RULES)))
    for c, chatbot in enumerate(chatbots):
        side = new.side(chatbot)
        mine = side != 0
        own = add_up(table[mine], side[mine], times[:, mine])
        for r, w in enumerate(rules):
            found[:, c, r] = log_worth(own, np.tile(w, (len(times), 1)))
    return found


def few_votes(
    duels: Duels, chatbot: str, seed: Sequence[int], n: int = 100, repeats: int = REPEATS
) -> Array:
    """log τ of every rule when nothing is known but n votes about the graded chatbot itself.

    The n votes are split into 5 parts, and what is used on one part is learned on the other 4. The
    slope b would need votes too, so here a judge's number is its gap divided by the usual size of
    its gaps. The plain average then learns nothing at all.
    """
    rng = np.random.default_rng(seed)
    side = duels.side(chatbot)
    mine = side != 0
    human = duels.human[mine] * side[mine]
    said = duels.gaps[mine] * side[mine, None]
    said /= np.sqrt((said**2).mean(axis=0))
    judges = said.shape[1]
    part = np.arange(n, dtype=np.int64) % PARTS
    guesses = np.empty((len(RULES) + 1, repeats))
    for r in range(repeats):
        drawn = rng.permutation(len(human))[:n]
        hidden = np.ones(len(human), dtype=bool)
        hidden[drawn] = False
        weights = np.ones((len(RULES), PARTS, judges))
        for p in range(PARTS):
            x, y = said[drawn[part != p]], human[drawn[part != p]]
            learned = add_up(np.column_stack([x, y]), np.zeros(len(y)), np.ones((1, len(y))))
            weights[0, p] = learn(learned, np.arange(judges))[0][0]
            fits = [float(learn(learned, np.array([j]))[1][0]) for j in range(judges)]
            weights[1, p] = np.eye(judges)[int(np.argmax(fits))]
        y = human[drawn]
        guesses[-1, r] = y.mean()
        for i in range(len(RULES)):
            guesses[i, r] = ppi_in_parts(y, said[drawn], said[hidden], part, weights[i])
    errors = ((guesses - human.mean()) ** 2).mean(axis=1)
    return np.asarray(np.log(errors[-1] / errors[:-1]))


# --- Made-up votes -----------------------------------------------------------------------------


def made_up(duels: Duels, say: Array, strength: float, rng: np.random.Generator) -> Duels:
    """The real scores of the judges, but invented people who follow them with known weights `say`.

    A third of the duels are ties. In the others the first answer wins with the chance that the
    weighted judges give it.
    """
    gaps = duels.gaps
    belief = strength * (gaps / gaps.std(axis=0)) @ say
    wins = rng.random(len(duels)) < 1 / (1 + np.exp(-belief))
    human = np.where(rng.random(len(duels)) < 1 / 3, 0.0, np.where(wins, 1.0, -1.0))
    return replace(duels, human=human)
