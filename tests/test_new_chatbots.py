"""The seventh study: ties, scores, and nothing learned from the graded chatbot."""

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from judgecommittee.committees import PENALTY
from judgecommittee.estimators import saving_factor
from judgecommittee.new_chatbots import (
    CRITERIA,
    Duels,
    bend,
    compare,
    everything,
    few_votes,
    growing,
    interval,
    one_number,
    samples,
    to_duels,
    with_old_weights,
)

BOTS = ["a", "b", "c", "d"]


def invent(n=1500, noise=(1.0, 2.0, 4.0), seed=0, bots=BOTS) -> Duels:
    """People see how much better an answer is; every judge sees it with some noise."""
    rng = np.random.default_rng(seed)
    pairs = np.array([rng.choice(len(bots), 2, replace=False) for _ in range(n)])
    truth = 0.4 * (pairs[:, 1] - pairs[:, 0]) + rng.normal(size=n)
    human = np.where(np.abs(truth) < 0.3, 0.0, np.sign(truth + rng.normal(size=n)))
    judge = truth[:, None] + rng.normal(size=(n, len(noise))) * noise
    marks = judge[:, :, None] + rng.normal(size=(n, len(noise), len(CRITERIA))) * 0.5
    answers = np.concatenate([marks, np.sign(judge)[:, :, None]], axis=2)
    names = np.array(bots)[pairs]
    judges = tuple(f"judge {j}" for j in range(len(noise)))
    return Duels(names[:, 0], names[:, 1], human, answers, judges, rng.normal(size=n))


def once(duels: Duels):
    return np.ones((1, len(duels)))


def slowly(duels: Duels, chatbot: str, columns) -> list[float]:
    """The same three rules, written out with ordinary regressions and correlations."""
    side = duels.side(chatbot)
    train, mine = side == 0, side != 0
    x, y = columns(duels, train), duels.human
    width = x.shape[1] // len(duels.judge_names)

    def ridge(cols):
        size = np.sqrt((x[train][:, cols] ** 2).mean(axis=0))
        z = x[train][:, cols] / size
        w = np.linalg.solve(z.T @ z + PENALTY * np.eye(len(cols)), z.T @ y[train]) / size
        left = y[train] - x[train][:, cols] @ w
        return x[:, cols] @ w, (y[train] ** 2).sum() - (left**2).sum()

    each = [ridge(list(range(j, j + width))) for j in range(0, x.shape[1], width)]
    best = max(each, key=lambda e: e[1])[0]
    together, _ = ridge(list(range(x.shape[1])))
    average = np.mean([score for score, _ in each], axis=0)
    turned = side[mine]
    return [
        saving_factor(y[mine] * turned, score[mine] * turned) for score in (together, best, average)
    ]


@pytest.mark.parametrize("columns", [one_number, everything])
def test_fast_sums_agree_with_ordinary_regressions(columns):
    duels = invent()
    fast = np.exp(compare(duels, BOTS, columns, once(duels))[0])
    slow = [slowly(duels, bot, columns) for bot in BOTS]
    np.testing.assert_allclose(fast, slow, rtol=1e-8)


def test_a_bootstrap_sample_is_the_same_as_repeating_the_duels():
    duels = invent(600)
    times = samples(duels, 3, np.random.default_rng(1))
    assert (times.sum(axis=1) == len(duels)).all()
    assert (times[0] == 1).all()
    quick = compare(duels, BOTS, everything, times)
    rows = np.repeat(np.arange(len(duels)), times[2].astype(int))
    again = duels.rows(rows)
    np.testing.assert_allclose(quick[2], compare(again, BOTS, everything, once(again))[0])


@pytest.mark.parametrize("columns", [one_number, everything])
def test_votes_about_the_graded_chatbot_do_not_change_its_weights(columns):
    """Turn all votes about chatbot a around: every ρ flips its sign, so every τ stays the same."""
    duels = invent()
    own = duels.side("a") != 0
    human = np.where(own, -duels.human, duels.human)
    turned = replace(duels, human=human)
    before = compare(duels, ["a"], columns, once(duels))
    np.testing.assert_allclose(before, compare(turned, ["a"], columns, once(turned)))


def test_it_does_not_matter_which_answer_comes_first():
    duels = invent()
    swapped = Duels(
        duels.model_2,
        duels.model_1,
        -duels.human,
        -duels.answers,
        duels.judge_names,
        -duels.log_length,
    )
    for columns in (one_number, everything):
        np.testing.assert_allclose(
            compare(duels, BOTS, columns, once(duels)),
            compare(swapped, BOTS, columns, once(swapped)),
        )


def test_the_slope_is_found_again_when_ties_count_half():
    rng = np.random.default_rng(3)
    gaps = rng.normal(size=(40_000, 1)) * 2
    wins = rng.random(40_000) < 1 / (1 + np.exp(-0.7 * gaps[:, 0]))
    human = np.where(wins, 1.0, -1.0)
    assert bend(gaps, human)[0] == pytest.approx(0.7, abs=0.03)
    assert bend(gaps, np.zeros(40_000))[0] == pytest.approx(0, abs=1e-6)


def test_the_file_format_and_its_directions():
    def table(judge, scores_a, scores_b, pref, wrong=()):
        rows = range(len(scores_a))
        return pd.DataFrame(
            {
                "battle_id": [f"d{i}" for i in rows],
                "judge": judge,
                "model_a": ["x", "y", "x"],
                "model_b": ["y", "z", "z"],
                "scores_a": [json.dumps(dict.fromkeys(CRITERIA, s)) for s in scores_a],
                "scores_b": [json.dumps(dict.fromkeys(CRITERIA, s)) for s in scores_b],
                "human_pref": [0.0, 0.5, 1.0],  # the first wins, a tie, the second wins
                "judge_pref": pref,
                "len_a": [99, 0, 9],
                "len_b": [9, 0, 99],
                "parse_error": [i in wrong for i in rows],
            }
        )

    one = table("one", [9, 5, 2], [4, 5, 8], [0.0, 0.5, 1.0])
    two = table("two", [7, 5, 6], [6, 5, 5], [0.0, 0.5, 0.0]).iloc[::-1]
    duels = to_duels([one.assign(len_a=np.nan, len_b=np.nan), two])
    assert duels.human.tolist() == [1, 0, -1]
    assert duels.gaps.tolist() == [[5, 1], [0, 0], [-6, 1]]
    assert np.sign(duels.log_length).tolist() == [1, 0, -1]
    assert duels.answers[:, :, -1].tolist() == [[1, 1], [0, 0], [-1, 1]]
    assert len(to_duels([one, table("two", [7, 5, 6], [6, 5, 5], [0, 0.5, 0], wrong=[1])])) == 2
    with pytest.raises(ValueError, match="disagree"):
        to_duels([one, two.assign(human_pref=0.0)])


def test_growing_ends_at_the_committee_and_starts_at_the_best_judge():
    duels = invent()
    table = growing(duels, BOTS)
    steps = table[table["kind"] == "best judges together"]["tau"].to_numpy()
    logs = compare(duels, BOTS, one_number, once(duels))[0].mean(axis=0)
    assert steps[-1] == pytest.approx(np.exp(logs[0]))
    assert steps[0] == pytest.approx(np.exp(logs[1]))
    assert steps[0] == pytest.approx(table["tau"][0])  # judge 0 has the least noise


def test_old_weights_come_only_from_the_old_duels():
    old, new = invent(seed=1, bots=["p", "q", "r", "a"]), invent(seed=2)
    first = with_old_weights(old, new, ["b"], once(new))
    human = np.where(new.side("b") == 0, 1.0, new.human)  # other new votes play no part
    changed = replace(new, human=human)
    np.testing.assert_allclose(first, with_old_weights(old, changed, ["b"], once(new)))
    shared = old.side("a") != 0  # and neither do old votes about a chatbot that is in both sets
    human = np.where(shared, 1.0, old.human)
    changed = replace(old, human=human)
    np.testing.assert_allclose(first, with_old_weights(changed, new, ["b"], once(new)))


def test_a_hundred_votes_with_good_judges_are_worth_more():
    found = np.exp(few_votes(invent(6000, noise=(0.5, 0.5, 0.5)), "a", [1], repeats=200))
    assert found.shape == (3,)
    assert (found > 1.1).all()


def test_interval_is_symmetric_on_the_log_scale():
    logs = np.concatenate([[0.1], np.random.default_rng(0).normal(0.3, 0.05, 20_000)])
    found = interval(logs, 0.95)
    assert found["value"] == pytest.approx(np.exp(0.1))
    assert np.log(found["high"]) - 0.1 == pytest.approx(1.96 * 0.05, rel=0.03)
    assert found["value"] / found["low"] == pytest.approx(found["high"] / found["value"])


def test_two_scripts_agree_about_what_the_judges_said():
    """Once the verdict was the sign of the average mark here, and the judge's own word there."""
    folder = Path(__file__).parents[1] / "results/new_chatbots"
    first = json.loads((folder / "exploratory.json").read_text())
    second = json.loads((folder / "one_mark.json").read_text())
    for name, found in second.items():
        shared = found["worth"].keys() & first[name]["worth"].keys()
        assert len(shared) == 3
        for rule in shared:
            assert found["worth"][rule] == pytest.approx(first[name]["worth"][rule])
