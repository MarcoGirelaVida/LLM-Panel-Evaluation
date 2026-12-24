"""The fast engine must give the numbers of the first, slower implementation, and never cheat."""

from dataclasses import fields, replace

import numpy as np
import pytest

from judgecommittee import analysis
from judgecommittee.engine import Dataset, Engine
from judgecommittee.estimators import saving_factor
from judgecommittee.evaluate import MainComparison, bootstrap_weights
from judgecommittee.extras import Extra, extra_information
from judgecommittee.modern_judge import COMMITTEE, PENALTY, Reading, savings
from judgecommittee.panel.server import demo_table
from judgecommittee.rules import RULES, Training, on, rule
from judgecommittee.setup import PREREGISTERED, Setup, controls
from judgecommittee.simulate import JUDGE_NAMES, World, make_votes
from judgecommittee.votes import Votes

SMALL = replace(PREREGISTERED, min_pairs=100)


def dataset(pairs: int = 2500, seed: int = 5, world: World | None = None) -> Dataset:
    rng = np.random.default_rng(seed)
    v = make_votes(world or World(), pairs, rng)
    votes = Votes(v.model_1, v.model_2, v.human, v.judges, JUDGE_NAMES, v.query)
    return Dataset(votes, rng.choice(["code", "advice"], pairs), rng.choice([-1.0, 1.0], pairs))


@pytest.fixture(scope="module")
def engine() -> Engine:
    return Engine(dataset())


def test_the_default_setup_is_the_preregistration():
    assert (
        Setup(
            members="best",
            k=32,
            voting="ridge",
            penalty=100.0,
            length=False,
            baseline="best single",
            learn_from="other chatbots",
            min_pairs=400,
            question_types=(),
            leave_out=(),
            share=100,
            noise=0,
        )
        == PREREGISTERED
    )
    assert PREREGISTERED.changes() == []


def test_every_setting_describes_itself():
    for control in controls():
        assert all(control[part] for part in ("label", "help", "group")), control["name"]


def test_engine_equals_the_first_implementation(engine):
    votes = engine.data.votes
    models = votes.models(SMALL.min_pairs)
    outcome = engine.run(SMALL, draws=200)
    assert outcome.chatbots == list(models)
    slow = analysis.saving_factors(votes, models, analysis.committees(votes.judge_names))
    np.testing.assert_allclose(outcome.tau, slow[analysis.PRIMARY], rtol=1e-9)
    np.testing.assert_allclose(outcome.tau_baseline, slow[analysis.BASELINE], rtol=1e-9)
    # The interval too: the same draws, the same rule.
    first = analysis.main_result(votes, models, draws=200, seed=20261224)
    assert outcome.gain["low"] == pytest.approx(first["low"], rel=1e-6)
    assert outcome.gain["high"] == pytest.approx(first["high"], rel=1e-6)


@pytest.mark.parametrize("voting", ["majority", "average", "ridge"])
@pytest.mark.parametrize("k", [3, 16])
def test_other_committees_equal_the_first_implementation(engine, voting, k):
    votes, models = engine.data.votes, engine.data.votes.models(SMALL.min_pairs)
    slow = analysis.saving_factors(votes, models, analysis.committees(votes.judge_names))
    np.testing.assert_allclose(
        engine.run(replace(SMALL, voting=voting, k=k)).tau, slow[f"{voting}, top {k}"]
    )


def test_one_chatbot_by_hand(engine):
    """The whole calculation for one chatbot, written out with plain regressions."""
    votes = engine.data.votes
    outcome = engine.run(SMALL)
    name = outcome.chatbots[0]
    own = (votes.model_1 == name) | (votes.model_2 == name)
    x, y = votes.judges[~own], votes.human[~own]
    weights = np.linalg.solve(x.T @ x + 100 * np.eye(32), x.T @ y)
    side = np.where(votes.model_1[own] == name, 1, -1)
    tau = saving_factor(votes.human[own] * side, votes.judges[own] @ weights * side)
    np.testing.assert_allclose(outcome.weights[0][:-1], weights, atol=1e-9)
    assert outcome.tau[0] == pytest.approx(tau)


def test_votes_on_the_graded_chatbot_never_change_its_weights():
    data = dataset()
    votes = data.votes
    name = Engine(data).run(SMALL).chatbots[0]
    own = (votes.model_1 == name) | (votes.model_2 == name)
    turned = replace(votes, human=np.where(own, -votes.human, votes.human))
    before, after = Engine(data).run(SMALL), Engine(replace(data, votes=turned)).run(SMALL)
    np.testing.assert_allclose(before.weights[0], after.weights[0], atol=1e-12)
    assert not np.allclose(before.weights[1], after.weights[1])  # others may learn from them


def test_cheating_looks_better_than_it_is(engine):
    honest = engine.run(replace(SMALL, penalty=1.0))
    cheating = engine.run(replace(SMALL, penalty=1.0, learn_from="cheating"))
    assert cheating.committee["value"] > honest.committee["value"]


def test_question_types_can_limit_only_the_grading(engine):
    all_pairs = engine.run(replace(SMALL, min_pairs=50))
    graded = replace(SMALL, min_pairs=50, question_types=("code",))
    grading, both = engine.run(graded), engine.run(replace(graded, types_limit="both"))
    np.testing.assert_array_equal(grading.pairs, both.pairs)
    shared = [all_pairs.chatbots.index(c) for c in grading.chatbots]
    # Weights come from the pairs of all types, so they are the same as without a limit.
    np.testing.assert_allclose(grading.weights, all_pairs.weights[shared], atol=1e-9)
    assert not np.allclose(both.weights, all_pairs.weights[shared])


def test_extra_information_is_used_by_ridge_only(engine):
    data = engine.data
    helpful = data.votes.human + np.random.default_rng(3).normal(0, 1, len(data.votes))
    useless = np.random.default_rng(4).normal(0, 1, len(data.votes))
    extra = Extra(("helpful", "useless"), np.column_stack([helpful, useless]))
    richer = Engine(replace(data, extras={"checklist": extra}))
    setup = replace(SMALL, extras=("checklist",))
    more, before = richer.run(setup), engine.run(SMALL)
    assert more.committee["value"] > 1.3 * before.committee["value"]
    assert richer.column_names(setup)[-2:] == ["helpful", "useless"]
    assert more.weights[:, -2].min() > 5 * np.abs(more.weights[:, -1]).max()
    # The baseline and rules that learn no weights stay as they were.
    np.testing.assert_allclose(more.tau_baseline, before.tau_baseline)
    average = replace(SMALL, voting="average", k=5)
    np.testing.assert_array_equal(
        richer.run(replace(average, extras=("checklist",))).tau, engine.run(average).tau
    )


def test_turning_a_pair_around_turns_its_extra_information_around():
    table = demo_table(JUDGE_NAMES).head(60)
    turned = table.rename(columns=lambda c: c.translate(str.maketrans("12", "21")))
    turned[["new_vote", "new_full"]] *= -1  # already "first minus second"
    before, after = extra_information(table), extra_information(turned)
    assert set(before) == {"checklist", "layout", "opponent", "opus vote", "opus full"}
    for name, extra in before.items():
        np.testing.assert_allclose(extra.values, -after[name].values)
        known = slice(None) if extra.known is None else extra.known
        np.testing.assert_allclose((extra.values[known] ** 2).mean(axis=0), 1)


def test_the_new_judge_only_counts_where_it_read(engine):
    """The Lab gives the numbers of the third study's own code (modern_judge.py)."""
    data = engine.data
    rng = np.random.default_rng(6)
    known = rng.random(len(data.votes)) < 0.5
    said = np.where(known, data.votes.human + rng.normal(0, 1, len(known)), 0)
    said /= np.sqrt((said[known] ** 2).mean())
    lab = Engine(replace(data, extras={"opus vote": Extra(("new",), said[:, None], known)}))
    names = engine.run(SMALL).chatbots
    own = savings(Reading(data.votes, known, {"new": said}), {"new": ["new"]}, names, np.ones(2500))
    alone = replace(SMALL, members="chosen", chosen=(), extras=("opus vote",), penalty=PENALTY)
    same_pairs = replace(SMALL, new_judge_pairs=True)
    new, old = lab.run(alone), lab.run(same_pairs)
    assert new.chatbots == old.chatbots == names  # chatbots are counted in all pairs
    np.testing.assert_allclose(new.tau, np.exp(own["new"]), rtol=1e-6)
    np.testing.assert_allclose(old.tau, np.exp(own[COMMITTEE]), rtol=1e-6)
    np.testing.assert_array_equal(new.pairs, old.pairs)
    with pytest.raises(ValueError, match="no pair"):
        engine.run(same_pairs)


def test_an_empty_committee_saves_nothing(engine):
    outcome = engine.run(replace(SMALL, members="chosen", chosen=()))
    assert outcome.committee["value"] == 1


def test_perfect_judges_do_not_break_the_numbers():
    data = dataset()
    votes = data.votes
    perfect = np.repeat(votes.human[:, None], 32, axis=1)
    engine = Engine(replace(data, votes=replace(votes, judges=perfect)))
    assert np.isfinite(engine.run(SMALL).tau).all()


def test_same_votes_mode_is_worth_something_but_less(engine):
    from judgecommittee.same_votes import run_same_votes

    setup = replace(SMALL, learn_from="same votes", n=100, voting="average", k=3, min_pairs=250)
    few = run_same_votes(engine, setup, repeats=150).committee["value"]
    many = engine.run(replace(setup, learn_from="other chatbots")).committee["value"]
    assert 1.0 < few < many + 0.1


def test_same_votes_mode_without_information_saves_nothing():
    from judgecommittee.same_votes import run_same_votes

    data = dataset()
    votes = data.votes
    noise = np.random.default_rng(0).choice([-1.0, 1.0], votes.judges.shape)
    engine = Engine(replace(data, votes=replace(votes, judges=noise)))
    setup = replace(SMALL, learn_from="same votes", n=100, voting="average", k=3, min_pairs=250)
    assert run_same_votes(engine, setup, repeats=150).committee["value"] == pytest.approx(
        1, abs=0.06
    )


def test_rules_only_give_weight_to_members(engine):
    data = engine.slice_of(SMALL)
    votes = data.table[0].astype(float)
    train = Training(len(votes), votes[:, :-1].T @ votes[:, :-1], votes[:, :-1].T @ votes[:, -1])
    members = np.array([2, 5, 9])
    for r in RULES.values():
        weights = r.weights(train, members, 100.0)
        assert np.flatnonzero(weights).tolist() == [2, 5, 9], r.name


def test_a_new_rule_can_be_added_as_the_guide_says(engine):
    @rule("squared", "Weights that grow with the square of a judge's skill.")
    def squared(train, members, penalty):
        return on(members, train, (2 * train.agreement[members] - 1) ** 2)

    try:
        assert (engine.run(replace(SMALL, voting="squared")).committee["value"] or 0) > 1
    finally:
        del RULES["squared"]


def test_setups_survive_a_round_trip_and_wrong_values_are_refused():
    setup = Setup.read({"members": "random", "k": 7, "voting": "average", "leave_out": ["gpt-4"]})
    assert Setup.read({f.name: getattr(setup, f.name) for f in fields(setup)}) == setup
    assert [c["name"] for c in setup.changes()] == ["members", "k", "voting", "leave_out"]
    assert "penalty" not in setup.shown()  # an average needs no penalty
    for wrong, problem in (
        ({"k": 0}, "between 1 and 32"),
        ({"voting": "dictator"}, "can't be"),
        ({"unknown": 1}, "unknown settings"),
    ):
        with pytest.raises(ValueError, match=problem):
            Setup.read(wrong)


def test_bootstrap_counts_are_the_same_in_both_implementations(engine):
    votes = engine.data.votes
    counts = bootstrap_weights(votes.query, 3, np.random.default_rng(1))
    models = votes.models(SMALL.min_pairs)
    slow = [MainComparison(votes, models).gain(c) for c in counts]
    data, graded = engine.slice_of(SMALL), engine.graded(SMALL)
    tau, base, *_ = engine._taus(SMALL, data, graded, counts.astype(np.float32))
    np.testing.assert_allclose(np.exp(np.log(tau / base).mean(axis=1)), slow, rtol=1e-6)
