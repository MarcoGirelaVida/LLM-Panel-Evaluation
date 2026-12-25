"""Tests of the sixth study: a head start from the judges."""

import numpy as np
import pytest

from judgecommittee.headstart import SMALLEST, chances, four_guesses, usual_mistake
from judgecommittee.votes import Votes


def test_the_usual_mistake_is_found_without_the_noise_of_the_votes():
    rng = np.random.default_rng(1)
    misses = [rng.normal(rng.normal(0, 0.05), 0.4, size=600) for _ in range(4000)]
    assert usual_mistake(misses) ** 0.5 == pytest.approx(0.05, abs=0.002)


def test_judges_without_mistakes_still_get_the_smallest_mistake():
    assert usual_mistake([np.array([0.5, -0.5] * 100)] * 5) == SMALLEST


def test_the_head_start_lies_between_the_judges_and_the_committee():
    rng = np.random.default_rng(2)
    p = rng.uniform(0.2, 0.8, size=500)
    yes = (rng.random(500) < p + 0.15).astype(float)
    few = np.arange(50)
    start = {a: four_guesses(yes, p, few, a**2)["head start"].value for a in (1e-6, 0.05, 100.0)}
    found = four_guesses(yes, p, few, 0.05**2)
    assert start[1e-6] == pytest.approx(found["judges alone"].value)
    assert start[100.0] == pytest.approx(found["committee"].value)
    low, high = sorted([found["judges alone"].value, found["committee"].value])
    assert low < start[0.05] < high
    assert found["head start"].variance < found["committee"].variance


def test_a_head_start_is_worth_what_the_formula_says():
    """Many chatbots, judges that are wrong by 0.05 on average, 100 votes each."""
    rng = np.random.default_rng(3)
    errors = {"people alone": [], "committee": [], "head start": []}
    for _ in range(3000):
        p = np.where(rng.random(5000) < 0.5, 0.3, 0.7)
        p_true = p + rng.normal(0, 0.05)
        yes = (rng.random(5000) < p_true).astype(float)
        found = four_guesses(yes, p, np.arange(100), 0.05**2)
        for name, e in errors.items():
            e.append((found[name].value - (0.5 + (p_true - p)[0])) ** 2)
    worth = {name: 0.25 / np.mean(e) for name, e in errors.items()}
    assert worth["people alone"] == pytest.approx(100, rel=0.08)
    assert worth["committee"] == pytest.approx(100 * 0.25 / 0.21, rel=0.08)
    assert worth["head start"] == pytest.approx(100 * 0.25 / 0.21 + 0.25 / 0.05**2, rel=0.1)


def test_the_judges_never_learn_from_the_graded_chatbot():
    rng = np.random.default_rng(4)
    names = np.array(["a", "b", "c", "d"])
    first = rng.integers(0, 4, 400)
    second = (first + rng.integers(1, 4, 400)) % 4
    human = rng.choice([-1.0, 1.0], 400)
    judges = rng.choice([-1.0, 1.0], (400, 3))
    votes = Votes(names[first], names[second], human, judges, ("x", "y", "z"), np.arange(400))
    of_a = (votes.model_1 == "a") | (votes.model_2 == "a")
    other = Votes(
        votes.model_1,
        votes.model_2,
        np.where(of_a, -human, human),
        judges,
        votes.judge_names,
        votes.query,
    )
    assert np.allclose(chances(votes, "a")[1], chances(other, "a")[1])
