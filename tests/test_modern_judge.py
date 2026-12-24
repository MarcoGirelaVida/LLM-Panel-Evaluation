"""Third study: the fast weighted code against the plain code of the first study."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from judgecommittee.committees import ridge
from judgecommittee.evaluate import saving_factors
from judgecommittee.modern_judge import COMMITTEE, Reading, first_minus_second, savings
from judgecommittee.simulate import World, make_votes
from judgecommittee.votes import Votes

N = 1200


@pytest.fixture
def votes() -> Votes:
    return make_votes(World(), N, np.random.default_rng(0))


def chatbots(votes: Votes) -> list[str]:
    return sorted(set(votes.model_1))[:5]


def test_committee_is_the_one_of_the_first_study(votes: Votes) -> None:
    everything = np.ones(N, dtype=bool)
    found = savings(Reading(votes, everything, {}), {}, chatbots(votes), np.ones(N))
    table = saving_factors(votes, chatbots(votes), {"committee": ridge()})
    np.testing.assert_allclose(np.exp(found[COMMITTEE]), table["committee"])


def test_weights_are_the_same_as_repeating_pairs(votes: Votes) -> None:
    rng = np.random.default_rng(1)
    sample = rng.random(N) < 0.5
    column = np.where(sample, votes.human + rng.normal(size=N), 0.0)
    count = rng.integers(0, 3, N)
    setups = {"new": ["vote"], "both": ["vote", COMMITTEE]}
    reading = Reading(votes, sample, {"vote": column})
    weighted = savings(reading, setups, chatbots(votes), count.astype(float))
    rows = np.repeat(np.arange(N), count)
    # The scale of a column is taken from the original sample, which only changes the penalty.
    scale = np.sqrt((column[sample] ** 2).mean() / (column[rows][sample[rows]] ** 2).mean())
    repeated = Reading(votes.rows(rows), sample[rows], {"vote": column[rows]})
    again = savings(repeated, setups, chatbots(votes), np.ones(len(rows)))
    assert scale == pytest.approx(1, abs=0.1)
    for name in weighted:
        np.testing.assert_allclose(weighted[name], again[name], atol=1e-3)


def test_graded_chatbot_is_never_learned_from(votes: Votes) -> None:
    """Changing the human votes of one chatbot's pairs must not change its weights."""
    chatbot = chatbots(votes)[0]
    own = (votes.model_1 == chatbot) | (votes.model_2 == chatbot)
    sample = np.ones(N, dtype=bool)
    rng = np.random.default_rng(2)
    columns = {"a": votes.human + rng.normal(size=N), "b": rng.normal(size=N)}
    flipped = Votes(
        votes.model_1,
        votes.model_2,
        np.where(own, -votes.human, votes.human),
        votes.judges,
        votes.judge_names,
        votes.query,
    )
    setups = {"two": ["a", "b"]}
    before = savings(Reading(votes, sample, columns), setups, [chatbot], np.ones(N))
    after = savings(Reading(flipped, sample, columns), setups, [chatbot], np.ones(N))
    for name in before:  # the same scores, all votes flipped: ρ² stays the same
        np.testing.assert_allclose(before[name], after[name])


def test_a_judge_without_information_is_worth_nothing(votes: Votes) -> None:
    reading = Reading(votes, np.ones(N, dtype=bool), {"nothing": np.zeros(N)})
    found = savings(reading, {"nothing": ["nothing"]}, chatbots(votes), np.ones(N))
    np.testing.assert_allclose(found["nothing"], 0)


def test_the_side_of_a_turned_pair() -> None:
    """ "A is clearly better" is a vote for response 1, or for response 2 if that one was "A"."""
    turned = np.array([False, True, False, True, False])
    np.testing.assert_array_equal(
        first_minus_second(["A2", "A2", "B1", "B1", "0"], turned), [2, -2, -1, 1, 0]
    )


def test_saved_votes_come_from_the_saved_answers() -> None:
    saved = Path(__file__).parents[1] / "results" / "modern_judge"
    answers = pd.read_csv(saved / "answers.csv", dtype=str).set_index("row")
    votes = pd.read_csv(saved / "votes.csv", dtype={"row": str}).set_index("row")
    pairs = pd.read_csv(saved / "pairs.csv", dtype={"row": str}).set_index("row")
    for question in ("vote", "full"):
        said = answers.loc[pairs.index, question].tolist()
        again = first_minus_second(said, pairs["turned"].to_numpy())
        np.testing.assert_array_equal(votes.loc[pairs.index, question], again)


def test_grading_only_some_pairs(votes: Votes) -> None:
    """The weights stay the same, so grading all pairs of a chatbot in two halves is no loss."""
    everything = np.ones(N, dtype=bool)
    reading = Reading(votes, everything, {"vote": votes.judges[:, 0]})
    setups, chosen = {"new": ["vote"]}, chatbots(votes)
    whole = savings(reading, setups, chosen, np.ones(N))
    same = savings(reading, setups, chosen, np.ones(N), everything)
    half = savings(reading, setups, chosen, np.ones(N), np.arange(N) % 2 == 0)
    np.testing.assert_array_equal(whole["new"], same["new"])
    assert not np.allclose(whole["new"], half["new"])
