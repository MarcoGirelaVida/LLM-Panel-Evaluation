"""Second study: every number is checked against a slower, simpler way to compute it."""

import numpy as np
import pytest

from judgecommittee.more_questions import (
    FOLDS,
    PENALTY,
    Answers,
    Pairs,
    compare,
    cross_fitted,
    folds_of,
    gains,
    shared_part,
    value,
    value_per_chatbot,
)

N = 300


@pytest.fixture
def pairs() -> Pairs:
    rng = np.random.default_rng(0)
    names = np.array([rng.choice(list("abcd"), 2, replace=False) for _ in range(N)])
    votes = np.sign(rng.normal(size=(N, 1)) + rng.normal(size=(N, 4)) * 1.5)
    votes[rng.random((N, 4)) < 0.2] = 0
    return Pairs(names[:, 0], names[:, 1], votes)


def test_folds_have_the_same_size() -> None:
    assert set(np.bincount(folds_of(N, 1))) == {N // FOLDS}


def test_shared_part_is_the_known_one() -> None:
    rng = np.random.default_rng(1)
    votes = rng.normal(size=(200_000, 1)) + np.sqrt(3) * rng.normal(size=(200_000, 4))
    assert shared_part(votes) == pytest.approx(0.25, abs=0.01)


def test_no_judge_beats_the_shared_part() -> None:
    """A judge who knows what people think on average reaches the limit, and not more."""
    rng = np.random.default_rng(2)
    n = 200_000
    truth = rng.normal(size=n)
    votes = truth[:, None] + np.sqrt(3) * rng.normal(size=(n, 4))
    one = Pairs(np.full(n, "a"), np.full(n, "b"), votes)
    assert value(truth, one, np.ones(n)) == pytest.approx(1 / (1 - 0.25), abs=0.01)


def test_score_never_sees_its_own_fold(pairs: Pairs) -> None:
    rng = np.random.default_rng(3)
    x, target, folds = rng.normal(size=(N, 5)), pairs.votes.mean(axis=1), folds_of(N, 0)
    before = cross_fitted(x, target, folds, np.ones(N))
    changed = np.where(folds == 4, 99.0, target)
    after = cross_fitted(x, changed, folds, np.ones(N))
    np.testing.assert_allclose(before[folds == 4], after[folds == 4])
    assert not np.allclose(before[folds != 4], after[folds != 4])


def test_ridge_agrees_with_the_textbook_and_weights_with_copies(pairs: Pairs) -> None:
    rng = np.random.default_rng(4)
    x, target, folds = rng.normal(size=(N, 3)), pairs.votes.mean(axis=1), folds_of(N, 0)
    x /= np.sqrt((x**2).mean(axis=0))
    counts = rng.integers(0, 3, N)
    score = cross_fitted(x, target, folds, counts.astype(float))
    copies = np.repeat(np.arange(N), counts)
    train = copies[folds[copies] != 0]
    weights = np.linalg.solve(
        x[train].T @ x[train] + PENALTY * np.eye(3), x[train].T @ target[train]
    )
    np.testing.assert_allclose(score[folds == 0], x[folds == 0] @ weights)


def test_value_per_chatbot_by_hand(pairs: Pairs) -> None:
    score = np.random.default_rng(5).normal(size=N) + pairs.votes.mean(axis=1)
    side = np.where(pairs.second == "a", 1, np.where(pairs.first == "a", -1, 0))
    s = (score * side)[side != 0]
    v = (pairs.votes * side[:, None])[side != 0]
    covariances = [np.cov(s, one)[0, 1] for one in v.T]
    variance = np.mean([one.var(ddof=1) for one in v.T])
    explained = np.mean(covariances) ** 2 / (s.var(ddof=1) * variance)
    assert value_per_chatbot(score, pairs, np.ones(N))[0] == pytest.approx(1 / (1 - explained))


def test_turning_every_pair_around_changes_nothing(pairs: Pairs) -> None:
    rng = np.random.default_rng(6)
    truth = pairs.votes.mean(axis=1)[:, None]
    plain = {j: np.sign(truth + rng.normal(size=(N, 1))) for j in ("x", "y")}
    checklist = {j: truth + rng.normal(size=(N, 3)) for j in ("x", "y")}
    turned = Pairs(pairs.second, pairs.first, -pairs.votes)
    other = Answers({k: -v for k, v in plain.items()}, {k: -v for k, v in checklist.items()})
    folds, once = folds_of(N, 0), np.ones(N)
    first = compare(pairs, Answers(plain, checklist), folds, once)
    assert compare(turned, other, folds, once) == pytest.approx(first)
    found = gains(first, ["x", "y"])
    expected = np.log(first["x, checklist"] / first["x, one question"])
    assert found["checklist gain, x"] == pytest.approx(expected)


def test_a_judge_that_says_nothing_is_worth_one(pairs: Pairs) -> None:
    assert value(np.zeros(N), pairs, np.ones(N)) == 1.0
