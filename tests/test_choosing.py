"""Tests of the fourth study: the judges choose the pairs that people vote on."""

import numpy as np
import pytest
from scipy.special import expit

from judgecommittee.choosing import (
    best_saving,
    choose,
    estimate,
    limit,
    logistic,
    rate,
    saving,
)


def world(size, strength, shift=0.0, seed=0):
    """Pairs with a judge's score s. A person says yes with chance expit(shift + strength * s)."""
    rng = np.random.default_rng(seed)
    s = rng.normal(size=size)
    p = expit(shift + strength * s)
    return s, p, (rng.random(size) < p).astype(float)


def test_without_a_choice_we_get_the_old_formula():
    s, _, y = world(5000, 1.5)
    ones = np.ones(5000)
    rho = np.corrcoef(y, s)[0, 1]
    assert saving(y, s, ones, ones) == pytest.approx(1 / (1 - rho**2))


def test_the_logistic_fit_finds_the_true_weights():
    s, _, y = world(200_000, 1.5, shift=0.7)
    b = logistic(np.column_stack([np.ones_like(s), s]), y, np.ones_like(s))
    assert b == pytest.approx([0.7, 1.5], abs=0.03)


def test_the_best_rate_reaches_the_best_saving():
    _, p, y = world(400_000, 2.0)
    mistake = np.sqrt(p * (1 - p))
    assert saving(y, p, mistake, np.ones_like(p)) == pytest.approx(best_saving(p), rel=0.01)


@pytest.mark.parametrize("seed", range(20))
def test_the_gain_stays_between_the_two_limits(seed):
    rng = np.random.default_rng(seed)
    p = rng.beta(*rng.uniform(0.05, 3, size=2), size=1000)
    b = p.mean()
    alone = b * (1 - b) / (p * (1 - p)).mean()  # 1 / (1 - ρ²) for the best possible score
    assert alone <= best_saving(p) * (1 + 1e-9)
    assert best_saving(p) <= limit(alone, b) * (1 + 1e-9)


def test_the_upper_limit_is_reached_by_a_judge_that_is_either_sure_or_clueless():
    p = np.repeat([0.0, 0.5, 1.0], [250, 500, 250])
    assert best_saving(p) == pytest.approx(limit(2.0, 0.5)) == pytest.approx(4.0)


def test_a_yes_no_judge_with_equal_mistakes_gains_nothing():
    p = np.repeat([0.2, 0.8], 500)
    assert best_saving(p) == pytest.approx(0.25 / 0.16)


def test_hiding_votes_confirms_the_formula_and_the_interval():
    s, p, y = world(20_000, 2.0, shift=0.5, seed=4)
    u = rate(p, float(np.sqrt(p * (1 - p)).mean()))
    rng = np.random.default_rng(5)
    values, inside = [], []
    for _ in range(3000):
        found = estimate(y, s, u, choose(u, 200, rng))
        low, high = found.interval()
        values.append(found.value)
        inside.append(low <= y.mean() <= high)
    measured = y.var() / 200 / np.mean((np.array(values) - y.mean()) ** 2)
    assert measured == pytest.approx(saving(y, s, u, np.ones_like(y)), rel=0.08)
    assert np.mean(inside) == pytest.approx(0.95, abs=0.015)
