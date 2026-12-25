"""The exploratory studies, on made-up votes."""

import json
from dataclasses import replace

import numpy as np
import pytest

from judgecommittee import saved_studies
from judgecommittee.engine import Engine
from judgecommittee.estimators import saving_factor
from judgecommittee.experiments import EXPERIMENTS, Run
from judgecommittee.panel.server import dataset_from, demo_table
from judgecommittee.setup import PREREGISTERED
from judgecommittee.simulate import JUDGE_NAMES
from judgecommittee.studies import in_words, mtbench_variants, paired


@pytest.fixture(scope="module")
def engine() -> Engine:
    return Engine(dataset_from(demo_table(JUDGE_NAMES)))


def test_paired_comparison(engine):
    a = engine.run(PREREGISTERED, 60)
    b = engine.run(replace(PREREGISTERED, k=3), 60)
    same = paired(a, a)
    assert same == {"value": 1, "low": 1, "high": 1}
    gain, back = paired(a, b), paired(b, a)
    assert gain["value"] == pytest.approx(1 / back["value"])
    assert gain["low"] == pytest.approx(1 / back["high"])
    # Compared pair by pair, the luck of the questions cancels out.
    separate = (a.committee["high"] / a.committee["low"]) * (
        b.committee["high"] / b.committee["low"]
    )
    assert gain["high"] / gain["low"] < separate
    assert in_words(same) == "+0.0%, 95% interval +0.0% to +0.0%"


def test_paired_comparison_needs_the_same_chatbots(engine):
    other = engine.run(replace(PREREGISTERED, min_pairs=700))
    with pytest.raises(ValueError, match="same chatbots"):
        paired(engine.run(PREREGISTERED), other)


def test_mtbench_variants_on_made_up_experts():
    """Dropping hard pairs, and taking a majority of experts, both make a judge look better."""
    rng = np.random.default_rng(2)
    clear = rng.normal(size=4000)  # how much better answer A is
    side = rng.choice([-1.0, 1.0], 4000)

    def vote(noise: float) -> np.ndarray:
        seen = clear + rng.normal(0, noise, 4000)
        return np.where(np.abs(seen) < 0.4, 0.0, np.sign(seen))

    experts = np.column_stack([vote(1.0) for _ in range(3)])
    judge = vote(0.5)
    found = mtbench_variants(experts.tolist(), judge, side)
    names = list(found)
    assert found[names[0]] > found[names[1]] > found[names[3]]
    assert found[names[0]] > found[names[2]] > found[names[3]]
    majority = np.sign(experts.sum(axis=1))
    both = (majority != 0) & (judge != 0)
    by_hand = saving_factor((majority * side)[both], (judge * side)[both])
    assert found[names[0]] == pytest.approx(by_hand)


def test_one_expert_is_the_average_over_the_experts():
    """The weights give the same as drawing a random expert for every pair, many times."""
    rng = np.random.default_rng(5)
    judge = rng.choice([-1.0, 1.0], 3000)
    votes = [np.where(rng.random(1 + i % 3) < 0.8, j, -j).tolist() for i, j in enumerate(judge)]
    side = rng.choice([-1.0, 1.0], 3000)
    drawn = [
        saving_factor(np.array([v[rng.integers(len(v))] for v in votes]) * side, judge * side)
        for _ in range(100)
    ]
    exact = mtbench_variants(votes, judge, side)["one expert, all pairs kept"]
    assert exact == pytest.approx(np.mean(drawn), rel=0.01)


@pytest.mark.parametrize("name", [n for n in EXPERIMENTS if n.startswith("Saved")])
def test_saved_studies_can_be_shown(engine, name):
    """The result files in results/ still hold everything that the panel shows."""
    chosen = EXPERIMENTS[name]
    assert chosen.function.__module__ == saved_studies.__name__
    found = chosen.function(Run(engine, PREREGISTERED))
    assert {"text", "bars"} <= {b["type"] for b in found}
    json.dumps(found, allow_nan=False)
    values = [r["value"] for b in found if b["type"] == "bars" for r in b["rows"]]
    assert all(0 <= v < 400 for v in values)
