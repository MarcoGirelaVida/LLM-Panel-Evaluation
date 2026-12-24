"""Runs one experiment: what is a committee worth, compared with a baseline?

For every graded chatbot the engine
    1. learns the committee and the baseline on the training pairs (by default the pairs of all
       *other* chatbots, so no human vote is used twice);
    2. scores the chatbot's own pairs;
    3. turns the scores into the saving factor τ = 1 / (1 - ρ²).
The result is the average over chatbots (geometric mean, because factors multiply).

It is fast because a voting rule only needs a few sums over the training pairs: for every two judges
the sum of vote_i · vote_j. We compute these sums once per chatbot. The sums over all *other*
chatbots are the total minus the chatbot's own ones. A bootstrap sample only changes how often each
pair counts in the sums, so hundreds of samples take about a second.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache
from typing import Any

import numpy as np
from numpy.typing import NDArray

from judgecommittee.estimators import Array
from judgecommittee.evaluate import bootstrap_weights
from judgecommittee.extras import Extra
from judgecommittee.judges import LENGTH, describe
from judgecommittee.rules import RULES, Index, Training
from judgecommittee.setup import Setup
from judgecommittee.votes import Votes

SEED = 20261224
Floats32 = NDArray[np.float32]


@dataclass(frozen=True)
class Dataset:
    """Everything the engine needs to know about the pairs."""

    votes: Votes
    question_type: NDArray[np.str_]
    longer: Array  # +1 if response 1 has more words, -1 if response 2 has, 0 if equal
    extras: dict[str, Extra] = field(default_factory=dict)  # see extras.py

    @property
    def voters(self) -> tuple[str, ...]:
        """All possible members: the LLM judges and the answer length."""
        return (*self.votes.judge_names, LENGTH)


@dataclass(frozen=True)
class Slice:
    """The pairs that one setup uses, sorted by chatbot."""

    pairs: int
    query: NDArray[np.int64]
    names: list[str]  # all chatbots in these pairs
    own: list[NDArray[np.int64]]  # for every chatbot, its pairs
    side: list[Array]  # for each of them, +1 if the chatbot gave response 1, else -1
    table: list[Floats32]  # their votes: one column per voter (then the extras), the human last
    counted: list[NDArray[np.bool_]]  # which of them are graded (all, unless a type is chosen)
    size: list[int]  # how many would be graded if the new judge had read all pairs

    def graded_votes(self, c: int) -> Floats32:
        """The votes on the graded pairs of chatbot c: +1 means that the voter prefers c."""
        return (self.table[c] * self.side[c][:, None].astype(np.float32))[self.counted[c]]

    @cached_property
    def products(self) -> list[Floats32]:
        """For every chatbot and pair: vote_i · vote_j for all i ≤ j (the 'packed' products)."""
        i, j = np.triu_indices(self.table[0].shape[1])
        return [t[:, i] * t[:, j] for t in self.table]


@dataclass(frozen=True)
class Outcome:
    """The result of one setup. Every array has one entry per graded chatbot."""

    setup: Setup
    chatbots: list[str]
    pairs: NDArray[np.int64]
    win_rate: Array
    tau: Array  # of the committee
    tau_baseline: Array
    weights: Array  # chatbots × (voters, then the columns of extra information)
    baseline_votes: Array  # the same shape
    draws_tau: Array | None = None  # bootstrap draws × chatbots
    draws_baseline: Array | None = None

    @staticmethod
    def average(values: Array, draws: Array | None) -> dict[str, float | None]:
        """Geometric mean over chatbots with its 95% interval.

        interval = estimate ± 1.96 · (spread of the bootstrap results), on the log scale. See
        `evaluate.with_interval` for why we don't take the middle 95% of the bootstrap results.
        """
        middle = np.log(values).mean()
        if draws is None or len(draws) < 2:
            return {"value": float(np.exp(middle)), "low": None, "high": None}
        spread = 1.96 * np.log(draws).mean(axis=1).std(ddof=1)
        return {
            "value": float(np.exp(middle)),
            "low": float(np.exp(middle - spread)),
            "high": float(np.exp(middle + spread)),
        }

    @property
    def committee(self) -> dict[str, float | None]:
        return self.average(self.tau, self.draws_tau)

    @property
    def baseline(self) -> dict[str, float | None]:
        return self.average(self.tau_baseline, self.draws_baseline)

    @property
    def gain(self) -> dict[str, float | None]:
        """How many times more a human vote is worth with the committee than the baseline."""
        draws = None
        if self.draws_tau is not None and self.draws_baseline is not None:
            draws = self.draws_tau / self.draws_baseline
        return self.average(self.tau / self.tau_baseline, draws)


@lru_cache(maxsize=16)
def _unpack(length: int) -> NDArray[np.int64]:
    """Where every cell of the square table of products stands in the packed list."""
    size = int((np.sqrt(8 * length + 1) - 1) / 2)
    places = np.empty((size, size), dtype=np.int64)
    i, j = np.triu_indices(size)
    places[i, j] = places[j, i] = np.arange(length)
    return places


class Engine:
    """Evaluates setups on one dataset."""

    def __init__(self, data: Dataset) -> None:
        self.data = data
        self.voters = data.voters
        self._judges = np.arange(len(data.votes.judge_names))
        self._families = np.array([describe(j).family for j in data.votes.judge_names])
        self.slice = lru_cache(maxsize=12)(self._slice)

    def used_extras(self, setup: Setup) -> tuple[str, ...]:
        """The extra information of a setup. Only rules that learn weights can use it."""
        return setup.extras if RULES[setup.voting].uses_penalty else ()

    def column_names(self, setup: Setup) -> list[str]:
        """What every weight belongs to: the voters, then the columns of extra information."""
        extras = [self.data.extras[e] for e in self.used_extras(setup)]
        return [*self.voters, *(name for extra in extras for name in extra.names)]

    def columns(self, extras: tuple[str, ...]) -> Array:
        """One row per pair: the votes of all voters, then the extra information."""
        more = [self.data.extras[e].values for e in extras]
        return np.column_stack([self.data.votes.judges, self.data.longer, *more])

    # --- Which pairs ------------------------------------------------------------------------

    def slice_of(self, setup: Setup) -> Slice:
        s = setup
        learn_everywhere = s.types_limit == "grading"
        return self.slice(
            s.question_types,
            learn_everywhere,
            s.new_judge_pairs,
            s.leave_out,
            s.share,
            s.noise,
            self.used_extras(s),
        )

    def _slice(
        self,
        question_types: tuple[str, ...],
        learn_everywhere: bool,
        new_judge_pairs: bool,
        leave_out: tuple[str, ...],
        share: int,
        noise: int,
        extras: tuple[str, ...],
    ) -> Slice:
        votes = self.data.votes
        keep = ~(np.isin(votes.model_1, leave_out) | np.isin(votes.model_2, leave_out))
        right_type = np.ones(len(votes), dtype=bool)
        if question_types:
            right_type = np.isin(self.data.question_type, question_types)
        if not learn_everywhere:
            keep &= right_type
        rng = np.random.default_rng(SEED)
        if share < 100:  # the same order of pairs for every share, so samples are nested
            order = rng.permutation(len(votes))
            keep &= np.argsort(order) < len(votes) * share / 100
        would_count = keep & right_type
        for extra in (self.data.extras[e] for e in extras):  # what is unknown can't be used
            if extra.known is not None:
                keep = keep & extra.known
        if new_judge_pairs:
            right_type = right_type & self._read_by_new_judge()
        table = np.column_stack([self.columns(extras), votes.human])[keep].astype(np.float32)
        if noise:
            flipped = rng.random(len(votes))[keep] < noise / 100
            table[flipped, -1] *= -1
        model_1, model_2 = votes.model_1[keep], votes.model_2[keep]
        names = [str(name) for name in np.unique(np.concatenate([model_1, model_2]))]
        own = [np.flatnonzero((model_1 == name) | (model_2 == name)) for name in names]
        side = [np.where(model_1[o] == n, 1.0, -1.0) for n, o in zip(names, own, strict=True)]
        return Slice(
            pairs=len(table),
            query=votes.query[keep],
            names=names,
            own=own,
            side=side,
            table=[table[o] for o in own],
            counted=[right_type[keep][o] for o in own],
            size=[
                int((would_count & ((votes.model_1 == n) | (votes.model_2 == n))).sum())
                for n in names
            ],
        )

    def _read_by_new_judge(self) -> NDArray[np.bool_]:
        known = [e.known for e in self.data.extras.values() if e.known is not None]
        if not known:
            raise ValueError("The new judge has read no pair of this dataset")
        return known[0]

    def graded(self, setup: Setup) -> list[int]:
        """The chatbots with enough pairs, as positions in `Slice.names`."""
        data = self.slice_of(setup)
        return [
            c
            for c, size in enumerate(data.size)
            if size >= setup.min_pairs and data.counted[c].any()
        ]

    # --- Who sits in the committee, and what replaces it ------------------------------------------

    def members(self, setup: Setup, train: Training) -> Index:
        order = np.argsort(-train.agreement[self._judges], kind="stable")
        if setup.members == "one per family":
            families = self._families[order]
            chosen = np.array([order[families == f][0] for f in np.unique(families)])
        elif setup.members == "random":
            rng = np.random.default_rng([SEED, setup.draw])
            chosen = rng.permutation(len(self._judges))[: setup.k]
        elif setup.members == "chosen":
            chosen = np.array([self.voters.index(j) for j in setup.chosen], dtype=np.int64)
        else:
            chosen = order[: setup.k]
        if setup.length and len(self._judges) not in chosen:
            chosen = np.append(chosen, len(self._judges))
        extras = np.arange(len(self.voters), len(train.human))
        return np.concatenate([np.sort(chosen), extras]).astype(np.int64)

    def committee(self, setup: Setup, train: Training) -> Array:
        members = self.members(setup, train)
        if not len(members):
            return np.zeros(len(train.human))
        return RULES[setup.voting].weights(train, members, setup.penalty)

    def baseline(self, setup: Setup, train: Training, graded: Training) -> Array:
        """All weight on one judge (or on nobody)."""
        weights = np.zeros(len(train.human))
        if setup.baseline == "best single":
            weights[np.argmax(train.human[self._judges])] = 1
        elif setup.baseline == "hindsight":
            weights[np.argmax(np.abs(graded.human[self._judges]))] = 1
        elif setup.baseline == "one judge":
            weights[self.voters.index(setup.baseline_judge)] = 1
        elif setup.baseline == "length":
            weights[len(self._judges)] = 1
        return weights

    # --- The experiment --------------------------------------------------------------------------

    def run(
        self, setup: Setup, draws: int = 0, stop: Callable[[], bool] = lambda: False
    ) -> Outcome:
        """Evaluate one setup. With `draws` > 1, bootstrap samples give the intervals."""
        if setup.learn_from == "same votes":
            from judgecommittee.same_votes import run_same_votes  # it needs the engine itself

            return run_same_votes(self, setup)
        data, graded = self.slice_of(setup), self.graded(setup)
        if not graded:
            raise ValueError("No chatbot has enough pairs. Lower “Pairs a chatbot needs”")
        once = np.ones((1, data.pairs), dtype=np.float32)
        tau, base, weights, baseline = self._taus(setup, data, graded, once)
        outcome = Outcome(
            setup=setup,
            chatbots=[data.names[c] for c in graded],
            pairs=np.array([data.counted[c].sum() for c in graded]),
            win_rate=np.array(
                [(1 + data.graded_votes(c)[:, -1].mean(dtype=np.float64)) / 2 for c in graded]
            ),
            tau=tau[0],
            tau_baseline=base[0],
            weights=weights[0],
            baseline_votes=baseline[0],
        )
        if draws < 2:
            return outcome
        counts = bootstrap_weights(data.query, draws, np.random.default_rng(SEED))
        parts = []
        for part in np.array_split(counts.astype(np.float32), -(-draws // 200)):
            if stop():
                raise InterruptedError
            parts.append(self._taus(setup, data, graded, part)[:2])
        return replace(
            outcome,
            draws_tau=np.concatenate([p[0] for p in parts]),
            draws_baseline=np.concatenate([p[1] for p in parts]),
        )

    def _taus(
        self, setup: Setup, data: Slice, graded: list[int], counts: Floats32
    ) -> tuple[Array, Array, Array, Array]:
        """τ of committee and baseline for every sample (row of `counts`) and graded chatbot.

        `counts` says how often every pair is in the sample.
        """
        own_counts = [counts[:, own] for own in data.own]
        sums = [c @ p for c, p in zip(own_counts, data.products, strict=True)]
        total = np.sum(sums, axis=0) / 2  # every pair belongs to two chatbots
        pairs = counts.sum(axis=1)

        shape = (len(counts), len(graded), data.table[0].shape[1] - 1)
        committee, baseline = np.empty(shape), np.empty(shape)
        tau, tau_baseline = np.empty(shape[:2]), np.empty(shape[:2])
        for m, c in enumerate(graded):
            counted = data.counted[c]
            graded_counts, graded_sums = own_counts[c], sums[c]
            if not counted.all():
                graded_counts = graded_counts[:, counted]
                graded_sums = graded_counts @ data.products[c][counted]
            for d in range(len(counts)):
                n_own = float(own_counts[c][d].sum())
                own = self._training(float(graded_counts[d].sum()), graded_sums[d])
                other = self._training(float(pairs[d]) - n_own, total[d] - sums[c][d])
                train = own if setup.learn_from == "cheating" else other
                committee[d, m] = self.committee(setup, train)
                baseline[d, m] = self.baseline(setup, train, own)
            sign = RULES[setup.voting].sign
            tau[:, m] = self._saving(data, c, committee[:, m], graded_counts, sign)
            tau_baseline[:, m] = self._saving(data, c, baseline[:, m], graded_counts, False)
        return tau, tau_baseline, committee, baseline

    def _training(self, pairs: float, packed: Floats32) -> Training:
        square = packed[_unpack(len(packed))].astype(np.float64)
        return Training(pairs, square[:-1, :-1], square[:-1, -1])

    @staticmethod
    def _saving(data: Slice, c: int, weights: Array, counts: NDArray[Any], sign: bool) -> Array:
        """τ = 1 / (1 - ρ²) on the pairs of chatbot c, for every sample."""
        votes, counts = data.graded_votes(c).astype(np.float64), counts.astype(np.float64)
        score, human = votes[:, :-1] @ weights.T, votes[:, -1:]  # score: pairs × samples
        if sign:
            score = np.sign(np.round(score, 9))
        share = (counts / counts.sum(axis=1, keepdims=True)).T
        mean_s, mean_h = (share * score).sum(axis=0), (share * human).sum(axis=0)
        covariance = (share * score * human).sum(axis=0) - mean_s * mean_h
        variances = ((share * score**2).sum(axis=0) - mean_s**2) * (1 - mean_h**2)
        explained = np.divide(
            covariance**2, variances, out=np.zeros_like(covariance), where=variances > 1e-12
        )
        # n pairs can't show that the judges explain more than 1 - 1/n. This only matters for tiny
        # samples, where a judge may agree with every single vote by luck.
        return np.asarray(1 / np.maximum(1 - explained, 1 / len(votes)))
