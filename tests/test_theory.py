"""The what-if formulas, checked against brute force."""

import numpy as np
import pytest

from judgecommittee import theory


def test_explained_equals_a_regression_on_equally_good_and_alike_judges():
    skill, alike, k = 0.75, 0.6, 7
    between = np.full((k, k), alike) + (1 - alike) * np.eye(k)
    with_human = np.full(k, 2 * skill - 1)
    r2 = with_human @ np.linalg.solve(between, with_human)
    assert theory.explained(skill, alike, k) == pytest.approx(r2)
    assert theory.explained(skill, alike, np.inf) == pytest.approx(0.25 / 0.6)
    assert theory.explained(skill, alike, 1) == pytest.approx(0.25)


@pytest.mark.parametrize("votes_per_pair", [1, 3])
def test_nobody_beats_the_noise_of_people(votes_per_pair):
    """A made-up world where a share p of people prefers answer 1, with p different per pair."""
    rng = np.random.default_rng(0)
    p = rng.choice([0.1, 0.3, 0.7, 0.9], 400_000)
    people = np.where(rng.random((len(p), votes_per_pair + 1)) < p[:, None], 1, -1)
    truth, somebody_else = people[:, 1:].mean(axis=1), people[:, 0]
    agreement = (people[:, 0] == people[:, 1]).mean()
    # The best possible judge knows p itself.
    best_r2 = np.corrcoef(truth, 2 * p - 1)[0, 1] ** 2
    top = theory.ceiling(agreement)
    assert theory.with_more_votes(top, agreement, votes_per_pair) == pytest.approx(
        best_r2, abs=0.01
    )
    # One more person explains less than the best possible judge.
    assert np.corrcoef(truth, somebody_else)[0, 1] ** 2 < best_r2


def test_what_if_page():
    now = theory.what_if(0.75, 0.7, 32, 0.8)
    assert now["possible"]
    assert now["tau"] < now["limit"] <= now["ceiling"]
    assert now["ceiling"] == pytest.approx(1 / (1 - 0.6))
    assert not theory.what_if(0.9, 0.1, 32, 0.7)["possible"]  # better than people can be


def test_lines_on_the_map_are_where_the_map_reaches_the_level():
    judges, people = 32, 0.85
    picture = theory.what_if_map(judges, people, 1)
    assert [line["level"] for line in picture["lines"]] == [1.25, 1.5, 2.0]
    for line in picture["lines"]:
        for skill, alike in zip(line["x"], picture["y"], strict=True):
            tau = theory.saving(theory.explained(skill, alike, judges))
            assert tau == pytest.approx(line["level"])
    # If people only agree on 70%, nothing can reach twice the data.
    assert [li["level"] for li in theory.what_if_map(judges, 0.7, 1)["lines"]] == [1.25, 1.5]
