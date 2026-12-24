"""The estimators must be right on average, not just run. Truth is known because we make it up."""

import numpy as np
import pytest

from judgecommittee.estimators import (
    human_only,
    ppi_plus_plus,
    resampled_saving_factor,
    saving_factor,
    tuned_weight,
)


def judge_with_accuracy(truth, accuracy, rng):
    return np.where(rng.random(truth.shape) < accuracy, truth, 1 - truth)


def test_human_only_is_the_average():
    estimate = human_only(np.array([1.0, 0.0, 1.0, 1.0]))
    assert estimate.value == 0.75
    assert estimate.variance == pytest.approx(0.25 / 4)  # sample variance 1/4, divided by n = 4


def test_a_useless_judge_changes_nothing():
    y = np.array([1.0, 0.0, 1.0, 1.0, 0.0])
    constant = np.ones(5)
    assert ppi_plus_plus(y, constant, np.ones(100)).value == human_only(y).value


def test_a_perfect_judge_replaces_the_human(rng):
    truth = (rng.random(20_000) < 0.7).astype(float)
    estimate = ppi_plus_plus(truth[:100], truth[:100], truth[100:])
    assert estimate.value == pytest.approx(truth.mean(), abs=0.02)
    assert estimate.variance < human_only(truth[:100]).variance / 10


def test_weight_is_the_regression_slope_for_a_very_large_pool(rng):
    y = (rng.random(500) < 0.6).astype(float)
    s = judge_with_accuracy(y, 0.8, rng)
    pool = rng.choice(s, size=200_000)
    slope = np.cov(y, s)[0, 1] / s.var(ddof=1)
    assert tuned_weight(y, s, pool) == pytest.approx(slope, rel=0.02)


def test_unlabelled_average_can_be_written_as_overall_average(rng):
    """λ · (unlabelled mean - labelled mean) = slope · (mean of all pairs - labelled mean).

    This is why our saving factor does not depend on how many pairs of the pool are labelled when
    the truth is the average of that same pool.
    """
    y = (rng.random(80) < 0.6).astype(float)
    s, pool = judge_with_accuracy(y, 0.8, rng), rng.integers(0, 2, 320).astype(float)
    everything = np.concatenate([s, pool])
    slope = np.cov(y, s)[0, 1] / everything.var(ddof=1)
    expected = y.mean() + slope * (everything.mean() - s.mean())
    assert ppi_plus_plus(y, s, pool).value == pytest.approx(expected)


@pytest.mark.parametrize("accuracy", [0.6, 0.8, 0.9])
def test_unbiased_and_saving_factor_matches_theory(accuracy, rng):
    n, pool, repeats = 200, 5_000, 4_000
    human, assisted, covered = [], [], 0
    for _ in range(repeats):
        truth = rng.integers(0, 2, n + pool).astype(float)
        judge = judge_with_accuracy(truth, accuracy, rng)
        estimate = ppi_plus_plus(truth[:n], judge[:n], judge[n:])
        low, high = estimate.interval()
        covered += low <= 0.5 <= high
        human.append(truth[:n].mean())
        assisted.append(estimate.value)
    assert np.mean(assisted) == pytest.approx(0.5, abs=4 * np.std(assisted) / repeats**0.5)
    rho2 = (2 * accuracy - 1) ** 2
    expected = 1 / (1 - rho2 * pool / (n + pool))
    assert np.var(human) / np.var(assisted) == pytest.approx(expected, rel=0.08)
    assert covered / repeats == pytest.approx(0.95, abs=0.015)


def test_saving_factor_formula():
    y = np.array([1.0, 1.0, 0.0, 0.0] * 25)
    assert saving_factor(y, np.ones(100)) == 1.0
    s = y.copy()
    s[:10] = 1 - s[:10]
    rho2 = np.corrcoef(y, s)[0, 1] ** 2
    assert saving_factor(y, s) == pytest.approx(1 / (1 - rho2))
    assert saving_factor(y, 3 - 7 * s) == pytest.approx(1 / (1 - rho2))  # scale does not matter


@pytest.mark.parametrize("n", [50, 200])
def test_resampling_agrees_with_the_formula(n, rng):
    """Hiding votes and estimating again gives τ = 1/(1 - ρ²), however large the labelled share."""
    y = rng.integers(0, 2, 400).astype(float)
    scores = np.column_stack([judge_with_accuracy(y, a, rng) for a in (0.6, 0.75, 0.9)])
    measured = resampled_saving_factor(y, scores, n, 6_000, rng)
    formula = [saving_factor(y, scores[:, j]) for j in range(3)]
    assert measured == pytest.approx(formula, rel=0.08)
