"""Tests of the fifth study: what a judge reads of a session, and the score within the agents."""

import numpy as np
import pytest

from judgecommittee.agents import clicked, item, predictions, saving, savings, shorten, until


def message(role, node, content, tools=0):
    return {"role": role, "node_id": node, "content": content, "tool_calls": [{}] * tools or None}


SESSION = [
    message("user", "n0", "make a table"),
    message("assistant", "n1", "first try", tools=2),
    message("user", "n2", "it is empty"),
    message("assistant", "n3", None, tools=3),
    message("assistant", "n3", "now it works"),
    message("user", "n4", "great, thank you"),
    message("assistant", "n5", "you are welcome"),
]


def test_a_session_ends_with_the_answered_turn():
    session = until(SESSION, "n3")
    assert session.person == ["make a table", "it is empty"]
    assert (session.report, session.tools) == ("now it works", 5)
    assert until(SESSION, "n9") is None


def test_the_answer_is_the_last_click_of_the_task():
    clicks = [
        (0, "disapprove"),
        (1, "disapprove"),
        (1, None),
        (1, "approve"),
        (1, "edit"),
        (1, None),
    ]
    turns = [
        {"node_id": f"n{i}", "task_index": task, "on_active_path": True, "feedback_value": click}
        for i, (task, click) in enumerate(clicks)
    ]
    assert clicked(turns, "n5") == "n3"
    assert clicked(turns, "n2") == "n1"
    assert clicked(turns, "n0") == "n0"
    turns[3]["on_active_path"] = False  # the person took this turn back
    assert clicked(turns, "n5") == "n1"
    assert clicked([turns[4], turns[5]], "n5") is None


def test_every_reading_shows_only_its_part():
    session = until(SESSION, "n3")
    person, agent, both = (item(session, hears) for hears in ("person", "agent", "both"))
    empty = ["it is empty" in text for text in (person, agent, both)]
    works = ["now it works" in text for text in (person, agent, both)]
    assert empty == [True, False, True]
    assert works == [False, True, True]
    assert "make a table" in agent
    assert "thank you" not in person + agent + both


def test_long_texts_keep_their_beginning_and_end():
    assert shorten("abcdefgh", (2, 3)) == "ab [... cut ...] fgh"
    assert shorten("abcde", (2, 3)) == "abcde"


def test_knowing_only_the_good_agents_is_worth_nothing():
    rng = np.random.default_rng(1)
    group = np.repeat(np.arange(20), 100)
    level = rng.normal(size=20)[group]
    human = level + rng.normal(size=2000)
    assert saving(level, human, group, np.ones(2000)) == pytest.approx(1.0)


def test_the_score_is_worth_what_the_formula_says():
    rng = np.random.default_rng(2)
    group = np.repeat(np.arange(20), 1000)
    judge = rng.normal(size=20000)
    human = judge + rng.normal(size=20000)  # ρ² = 1/2, so τ = 2
    table = {"judge": judge, "noise": rng.normal(size=20000)}
    found = savings(table, {"both": ["judge", "noise"]}, human, group, np.ones(20000))
    assert np.exp(found["both"]) == pytest.approx(2.0, abs=0.06)


def test_the_weights_come_from_the_other_agents():
    rng = np.random.default_rng(3)
    group = np.repeat([0, 1, 2], 50)
    x, human = rng.normal(size=(150, 2)), rng.normal(size=150)
    changed = human.copy()
    changed[group == 0] = rng.permutation(human[group == 0])
    before, after = (predictions(x, y, group, np.ones(150)) for y in (human, changed))
    assert np.allclose(before[group == 0], after[group == 0])
    assert not np.allclose(before[group == 1], after[group == 1])
