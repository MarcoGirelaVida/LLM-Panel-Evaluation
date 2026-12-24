"""The loaders must notice a wrong file and read the right one correctly."""

import pandas as pd
import pytest

from judgecommittee.data import check_table, load_mtbench, to_votes


def test_votes_survive_the_file_format(votes, table):
    loaded = to_votes(table)
    assert (loaded.human == votes.human).all()
    assert (loaded.judges == votes.judges).all()
    assert (loaded.model_1 == votes.model_1).all()
    assert loaded.judge_names == votes.judge_names


def test_wrong_files_are_refused(table):
    check_table(table, pairs=2000)
    with pytest.raises(ValueError, match="expected 5240 pairs"):
        check_table(table)
    with pytest.raises(ValueError, match="one human and 31 judges"):
        check_table(table, pairs=2000, judges=31)
    broken = table.copy()
    broken["preference_labels"] = [
        {**row, "human": "tie"} if i == 7 else row
        for i, row in enumerate(table["preference_labels"])
    ]
    with pytest.raises(ValueError, match="pair 7"):
        check_table(broken, pairs=2000)


def test_pairs_with_the_same_question_get_the_same_number(table):
    table = table.head(4).copy()
    table["query"] = ["What is 2 + 2?", "Name a colour.", "  what IS 2 +  2? ", "Name a colour"]
    question = to_votes(table).query
    assert question[0] == question[2]
    assert len(set(question)) == 3


def test_mtbench_follows_the_published_recipe(tmp_path):
    columns = ["question_id", "model_a", "model_b", "winner", "judge", "turn"]
    human = [
        [1, "alpaca", "vicuna", "model_a", "expert_1", 1],
        [
            1,
            "vicuna",
            "alpaca",
            "model_b",
            "expert_2",
            1,
        ],  # listed the other way round: also alpaca
        [1, "alpaca", "vicuna", "model_b", "expert_3", 1],  # 2 against 1: alpaca wins question 1
        [1, "alpaca", "vicuna", "model_b", "expert_3", 2],  # second turn: ignored
        [2, "alpaca", "vicuna", "model_a", "expert_1", 1],
        [2, "alpaca", "vicuna", "model_b", "expert_2", 1],  # experts are split: dropped
        [3, "alpaca", "vicuna", "tie", "expert_1", 1],
        [3, "alpaca", "vicuna", "model_b", "expert_2", 1],  # the tie counts for nobody: vicuna wins
        [3, "alpaca", "vicuna", "model_a", "author_1", 1],  # an author of the benchmark: ignored
        [3, "alpaca", "vicuna", "model_a", "author_2", 1],
        [4, "alpaca", "vicuna", "model_a", "expert_1", 1],  # GPT-4 is undecided here: dropped
    ]
    gpt4 = [
        [1, "alpaca", "vicuna", "model_b", "gpt4", 1],
        [2, "alpaca", "vicuna", "model_a", "gpt4", 1],
        [3, "alpaca", "vicuna", "model_b", "gpt4", 1],
        [4, "alpaca", "vicuna", "tie (inconsistent)", "gpt4", 1],
    ]
    paths = tmp_path / "human.parquet", tmp_path / "gpt4.parquet"
    for rows, path in zip((human, gpt4), paths, strict=True):
        pd.DataFrame(rows, columns=columns).to_parquet(path)
    votes = load_mtbench(*paths)
    assert votes.query.tolist() == [1, 3]
    assert votes.model_1.tolist() == ["alpaca", "alpaca"]
    assert votes.human.tolist() == [1.0, -1.0]
    assert votes.judges[:, 0].tolist() == [-1.0, -1.0]
