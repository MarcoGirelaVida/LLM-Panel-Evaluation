"""Committee rules, and the rule that nothing is learned from the chatbot being evaluated."""

import numpy as np
import pytest

from judgecommittee.committees import (
    agreement,
    average_vote,
    best_judges,
    best_of_each,
    best_single,
    fixed,
    majority_vote,
    ridge,
    ridge_weights,
    top,
)
from judgecommittee.evaluate import (
    MainComparison,
    average_gain,
    bootstrap_weights,
    saving_factors,
    scores_without_cheating,
    with_interval,
)
from judgecommittee.simulate import World, make_copycats, make_votes

RULES = {"best": best_single, "ridge": ridge()}


def test_best_judge_is_the_one_that_agrees_most(votes):
    assert best_judges(votes, 1)[0] == np.argmax(agreement(votes))
    assert agreement(votes)[best_judges(votes, 32)[-1]] == agreement(votes).min()


def test_votes_are_combined_as_described(votes):
    members = fixed(np.array([0, 1, 2, 3]))
    table = np.array([[1, 1, 1, -1], [1, 1, -1, -1], [-1, -1, -1, 1]], dtype=float)
    assert average_vote(members)(votes, table).tolist() == [0.5, 0.0, -0.5]
    assert majority_vote(members)(votes, table).tolist() == [1.0, 0.0, -1.0]


def test_best_of_each_takes_one_judge_per_group(votes):
    groups = np.repeat(np.arange(4), 8)
    chosen = best_of_each(groups)(votes)
    assert groups[chosen].tolist() == [0, 1, 2, 3]
    scores = agreement(votes)
    assert all(scores[c] == scores[groups == g].max() for g, c in enumerate(chosen))


def test_ridge_without_penalty_is_least_squares(votes):
    expected = np.linalg.lstsq(votes.judges, votes.human, rcond=None)[0]
    assert ridge_weights(votes.human, votes.judges, 0.0) == pytest.approx(expected)


def test_turning_pairs_around_changes_nothing(votes, rng):
    """Which answer is shown first is arbitrary, so it must not matter."""
    flip = np.where(rng.random(len(votes)) < 0.5, -1.0, 1.0)
    turned = type(votes)(
        np.where(flip > 0, votes.model_1, votes.model_2),
        np.where(flip > 0, votes.model_2, votes.model_1),
        votes.human * flip,
        votes.judges * flip[:, None],
        votes.judge_names,
        votes.query,
    )
    models = votes.models(100)
    before, after = (saving_factors(v, models, RULES) for v in (votes, turned))
    assert before.to_numpy() == pytest.approx(after.to_numpy())


def test_no_cheating(votes):
    """Changing every human vote of a chatbot must not change the scores of its pairs."""
    model = votes.models()[0]
    own = (votes.model_1 == model) | (votes.model_2 == model)
    changed = type(votes)(
        votes.model_1,
        votes.model_2,
        np.where(own, -votes.human, votes.human),
        votes.judges,
        votes.judge_names,
        votes.query,
    )
    rules = {**RULES, "top 5": average_vote(top(5)), "majority": majority_vote(top(5))}
    _, before = scores_without_cheating(votes, model, rules)
    _, after = scores_without_cheating(changed, model, rules)
    assert (before == after).all()


def test_fast_comparison_equals_the_slow_one(votes, rng):
    models = votes.models(100)
    fast = MainComparison(votes, models)
    assert fast.gain() == pytest.approx(
        average_gain(saving_factors(votes, models, RULES), "ridge", "best")
    )
    weights = bootstrap_weights(votes.query, 1, rng)[0]
    repeated = votes.rows(np.repeat(np.arange(len(votes)), weights))
    assert fast.gain(weights) == pytest.approx(
        average_gain(saving_factors(repeated, models, RULES), "ridge", "best")
    )


def test_bootstrap_draws_pairs_with_the_same_question_together(rng):
    query = np.array([0, 0, 1, 2, 2, 2])
    weights = bootstrap_weights(query, 50, rng)
    assert (weights[:, 0] == weights[:, 1]).all()
    assert (weights[:, 3] == weights[:, 5]).all()
    assert (weights[:, [0, 2, 3]].sum(axis=1) == 3).all()


def test_interval_is_centred_on_the_estimate():
    gains = np.exp(np.random.default_rng(0).normal(-0.05, 0.02, 4000))  # too low on average
    result = with_interval(1.10, gains)
    assert result.low < 1.10 < result.high
    assert np.log(result.high / 1.10) == pytest.approx(np.log(1.10 / result.low))
    assert np.log(result.high / 1.10) == pytest.approx(1.96 * 0.02, rel=0.05)


def test_copycats_do_not_help_and_an_outsider_does(rng):
    copy_errors = np.linspace(0.05, 0.4, 10)
    useless = make_copycats(60_000, 0.78, copy_errors, 0.5, rng)
    helpful = make_copycats(60_000, 0.78, copy_errors, 0.7, rng)
    assert MainComparison(useless, useless.models(1000)).gain() == pytest.approx(1.0, abs=0.003)
    assert MainComparison(helpful, helpful.models(1000)).gain() > 1.08


def test_made_up_world_matches_published_figures(rng):
    votes = make_votes(World(), 50_000, rng)
    assert agreement(votes).min() == pytest.approx(0.57, abs=0.02)
    assert agreement(votes).max() == pytest.approx(0.78, abs=0.02)
    same_vote = (votes.judges.T @ votes.judges / len(votes) + 1) / 2
    group = World().group
    alike = (group[:, None] == group) & ~np.eye(32, dtype=bool)
    assert same_vote[alike].mean() == pytest.approx(0.85, abs=0.02)
    assert same_vote[group[:, None] != group].mean() == pytest.approx(0.74, abs=0.02)
