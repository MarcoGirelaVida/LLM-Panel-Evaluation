"""The preregistered analysis (README of the group's repository), one function per planned step."""

from __future__ import annotations

from collections.abc import Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict

import numpy as np
import pandas as pd
from numpy.typing import NDArray

from judgecommittee.committees import (
    Rule,
    average_vote,
    best_of_each,
    best_single,
    fixed,
    majority_vote,
    ridge,
    top,
)
from judgecommittee.estimators import Array, resampled_saving_factor
from judgecommittee.evaluate import (
    MainComparison,
    bootstrap_weights,
    saving_factors,
    scores_without_cheating,
    with_interval,
)
from judgecommittee.votes import Votes

# Judges from the same maker or fine-tuned under the same name.
FAMILIES = ("gpt", "llama", "mistral", "qwen", "tulu", "vicuna", "wizardLM", "yi", "zephyr")
VOTING = {"majority": majority_vote, "average": average_vote, "ridge": ridge}
PRIMARY, BASELINE = "ridge, top 32", "best single"


def family(judge: str) -> int:
    return next(i for i, name in enumerate(FAMILIES) if judge.startswith(name))


def committees(judge_names: Sequence[str]) -> dict[str, Rule]:
    """Every preregistered way of voting with every preregistered choice of members."""
    members = {f"top {k}": top(k) for k in (3, 5, 16, 32)}
    members["one per family"] = best_of_each(np.array([family(j) for j in judge_names]))
    rules: dict[str, Rule] = {BASELINE: best_single}
    for voting, build in VOTING.items():
        rules |= {f"{voting}, {name}": build(chosen) for name, chosen in members.items()}
    return rules


def geometric_mean(factors: pd.DataFrame) -> pd.Series:
    """Average saving factor over chatbots. Factors multiply, so we average their logarithms."""
    return pd.Series(np.exp(np.log(factors.to_numpy()).mean(axis=0)), index=factors.columns)


# --- The main comparison ---------------------------------------------------------------------


def main_result(votes: Votes, models: Sequence[str], draws: int, seed: int) -> dict[str, float]:
    """Gain of the ridge committee over the best single judge, with its 95% interval."""
    comparison = MainComparison(votes, models)
    weights = bootstrap_weights(votes.query, draws, np.random.default_rng(seed))
    gains = np.array([comparison.gain(w) for w in weights])
    result = with_interval(comparison.gain(), gains)
    return {**asdict(result), "committee_is_better": result.committee_is_better}


# --- All committees --------------------------------------------------------------------------


def _bootstrap_part(task: tuple[Votes, Sequence[str], NDArray[np.int64]]) -> Array:
    votes, models, weights = task
    rules = committees(votes.judge_names)
    tables = [
        saving_factors(votes.rows(np.repeat(np.arange(len(votes)), w)), models, rules)
        for w in weights
    ]
    return np.log(np.stack([table.to_numpy() for table in tables]))


def compare_committees(
    votes: Votes, models: Sequence[str], draws: int, seed: int
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """For every committee: its average τ and its gain over the best single judge, with intervals.

    The second table has τ for every chatbot, with the lower end of its interval. We need it for
    the question whether any committee reaches τ = 2.
    """
    factors = saving_factors(votes, models, committees(votes.judge_names))
    weights = bootstrap_weights(votes.query, draws, np.random.default_rng(seed))
    with ProcessPoolExecutor(4) as pool:
        parts = pool.map(_bootstrap_part, [(votes, models, w) for w in np.array_split(weights, 16)])
        logs = np.concatenate(list(parts))  # draws × chatbots × rules

    average = np.log(geometric_mean(factors))
    spread = logs.mean(axis=1).std(axis=0, ddof=1)
    baseline = list(factors).index(BASELINE)
    gain = average - average[BASELINE]
    gain_spread = (logs - logs[:, :, [baseline]]).mean(axis=1).std(axis=0, ddof=1)
    summary = pd.DataFrame(
        {
            "tau": np.exp(average),
            "tau_low": np.exp(average - 1.96 * spread),
            "tau_high": np.exp(average + 1.96 * spread),
            "gain": np.exp(gain),
            "gain_low": np.exp(gain - 1.96 * gain_spread),
            "gain_high": np.exp(gain + 1.96 * gain_spread),
        }
    )
    low = np.exp(np.log(factors.to_numpy()) - 1.96 * logs.std(axis=0, ddof=1))
    by_chatbot = factors.rename_axis("chatbot").melt(
        ignore_index=False, var_name="rule", value_name="tau"
    )
    by_chatbot["tau_low"] = low.T.ravel()  # one rule after the other, like melt does
    return summary.rename_axis("rule"), by_chatbot


def random_committees(votes: Votes, models: Sequence[str], repeats: int, seed: int) -> pd.DataFrame:
    """The reference: committees whose members are drawn at random, averaged over many draws."""
    rng = np.random.default_rng(seed)
    judges = len(votes.judge_names)
    rows = []
    for k in (3, 5, 16):
        drawn = [fixed(rng.choice(judges, size=k, replace=False)) for _ in range(repeats)]
        for voting, build in VOTING.items():
            rules = {str(i): build(members) for i, members in enumerate(drawn)}
            tau = geometric_mean(saving_factors(votes, models, rules))
            rows.append({"rule": f"{voting}, random {k}", "tau": tau.mean(), "sd": tau.std()})
    return pd.DataFrame(rows).set_index("rule")


# --- Single judges, resampling, correlated errors --------------------------------------------


def single_judges(votes: Votes, models: Sequence[str]) -> pd.DataFrame:
    """τ of each judge alone (average over chatbots) and how often it agrees with the human."""
    rules = {name: average_vote(fixed(np.array([j]))) for j, name in enumerate(votes.judge_names)}
    table = pd.DataFrame({"tau": geometric_mean(saving_factors(votes, models, rules))})
    table["agreement"] = (votes.judges == votes.human[:, None]).mean(axis=0)
    return table.rename_axis("judge").sort_values("tau", ascending=False)


def resampled(
    votes: Votes, models: Sequence[str], sizes: Sequence[int], repeats: int, seed: int
) -> pd.DataFrame:
    """τ measured by hiding all votes but n, next to the formula 1/(1 - ρ²).

    A chatbot is used for a given n only if n is at most half of its pairs.
    """
    rng = np.random.default_rng(seed)
    rules = {BASELINE: best_single, PRIMARY: ridge()}
    rows = []
    for model in models:
        y, scores = scores_without_cheating(votes, model, rules)
        formula = 1 / (1 - np.array([np.corrcoef(y, s)[0, 1] for s in scores.T]) ** 2)
        for n in sizes:
            if 2 * n > len(y):
                continue
            measured = resampled_saving_factor(y, scores, n, repeats, rng)
            for rule, m, f in zip(rules, measured, formula, strict=True):
                rows.append({"chatbot": model, "n": n, "rule": rule, "measured": m, "formula": f})
    return pd.DataFrame(rows)


def error_correlations(votes: Votes) -> pd.DataFrame:
    """Correlation between the mistakes of every two judges (a mistake = not the human's vote)."""
    mistakes = (votes.judges != votes.human[:, None]).astype(float)
    names = list(votes.judge_names)
    return pd.DataFrame(np.corrcoef(mistakes.T), index=names, columns=names)


def effective_judges(correlations: pd.DataFrame) -> float:
    """How many independent judges the committee is worth: k / (1 + (k - 1) · r)."""
    k = len(correlations)
    r = (correlations.to_numpy().sum() - k) / (k * (k - 1))
    return float(k / (1 + (k - 1) * r))


def growth(votes: Votes, models: Sequence[str], orders: int, seed: int) -> pd.DataFrame:
    """Share of the human votes explained (R² = 1 - 1/τ) as judges join the ridge committee.

    Once in the order of quality on the training pairs, and once in random order (average).
    """
    rng = np.random.default_rng(seed)
    judges = len(votes.judge_names)
    shuffled = [rng.permutation(judges) for _ in range(orders)]
    rows = []
    for k in range(1, judges + 1):
        rules = {"best": ridge(top(k))}
        rules |= {str(i): ridge(fixed(order[:k])) for i, order in enumerate(shuffled)}
        explained = 1 - 1 / geometric_mean(saving_factors(votes, models, rules))
        rows.append({"judges": k, "best_first": explained["best"], "random": explained[1:].mean()})
    return pd.DataFrame(rows).set_index("judges")
