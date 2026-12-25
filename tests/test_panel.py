"""The control panel's server, on made-up votes. No test needs the real dataset."""

import re
import time
from pathlib import Path

import numpy as np
import pytest
from fastapi.testclient import TestClient

from judgecommittee import blocks as blocks_module
from judgecommittee import experiments as experiments_module
from judgecommittee import rules as rules_module
from judgecommittee.blocks import numbers
from judgecommittee.estimators import saving_factor
from judgecommittee.experiments import EXPERIMENTS, Run, experiment
from judgecommittee.panel import server
from judgecommittee.panel.polls import polls
from judgecommittee.panel.server import STATIC, create_app, demo_table
from judgecommittee.panel.store import ROOT
from judgecommittee.rules import RULES
from judgecommittee.simulate import JUDGE_NAMES

QUICK = {"voting": "average", "k": 3}


@pytest.fixture(scope="module")
def panel(tmp_path_factory) -> TestClient:
    folder = tmp_path_factory.mktemp("runs")
    return TestClient(create_app(demo_table(JUDGE_NAMES), folder, demo=True))


def finish(panel: TestClient, job: dict) -> dict:
    """Wait for a background job."""
    for _ in range(600):
        job = panel.get(f"/api/jobs/{job['id']}").json()
        if job["status"] not in {"waiting", "running"}:
            return job
        time.sleep(0.05)
    raise TimeoutError


def test_page_and_its_files_are_served(panel):
    assert "<title>" in panel.get("/").text
    for file in (STATIC / "js").glob("*.js"):
        assert panel.get(f"/js/{file.name}").status_code == 200


def test_state_describes_everything_the_page_draws(panel):
    state = panel.get("/api/state").json()
    assert state["demo"]
    assert state["pairs"] == 5240
    assert len(state["judges"]) == 33
    assert len(state["chatbots"]) == 20
    assert {c["group"] for c in state["controls"]} <= set(state["groups"])
    assert state["preregistered"]["k"] == 32


def test_evaluate_quick_and_with_interval(panel):
    quick = panel.post("/api/evaluate", json={"setup": QUICK}).json()
    sure = panel.post("/api/evaluate", json={"setup": QUICK, "draws": 50}).json()
    assert quick["verdict"] == "no interval"
    assert quick["gain"]["low"] is None
    assert quick["gain"]["value"] == sure["gain"]["value"]
    assert sure["gain"]["low"] < sure["gain"]["value"] < sure["gain"]["high"]
    assert [c["name"] for c in quick["changes"]] == ["k", "voting"]


@pytest.mark.parametrize(
    "setup", [{"k": 0}, {"voting": "dictator"}, {"nonsense": 1}, {"question_types": ["None"]}]
)
def test_impossible_setups_get_a_readable_problem(panel, setup):
    answer = panel.post("/api/evaluate", json={"setup": setup})
    assert answer.status_code == 422
    assert answer.json()["problem"]


def test_a_run_can_be_saved_repeated_logged_and_deleted(panel):
    saved = panel.post(
        "/api/runs", json={"setup": QUICK, "name": "Tëst / run", "note": "why not", "draws": 40}
    ).json()
    where = f"/api/runs/{saved['id']}"
    assert saved["id"] in [r["id"] for r in panel.get("/api/runs").json()]
    assert panel.post(f"{where}/repeat").json()["same"]
    assert panel.patch(where, json={"starred": True, "result": "forged"}).json()["starred"]
    assert panel.get(where).json()["result"] == saved["result"]  # only name, note and star change
    log = panel.get(f"{where}/log").text
    assert "exploratory" in log
    assert "why not" in log
    assert "Average instead of Ridge" in log
    assert panel.delete(where).status_code == 200
    assert panel.get(where).status_code == 404


def test_only_the_untouched_setup_is_called_confirmatory(panel):
    saved = panel.post("/api/runs", json={"setup": {}, "name": "main", "draws": 2}).json()
    log = panel.get(f"/api/runs/{saved['id']}/log").text
    assert "confirmatory" in log
    assert "Deviation from the preregistration:** none" in log
    panel.delete(f"/api/runs/{saved['id']}")


def test_run_names_can_not_leave_the_folder(panel):
    assert panel.get("/api/runs/..%2F..%2Fsecret").status_code == 404
    assert panel.delete("/api/runs/UPPER.json").status_code == 404


def test_sweep_runs_in_the_background_and_is_saved(panel):
    question = {"setup": QUICK, "name": "k", "values": [1, 3], "draws": 0, "title": "Sizes"}
    question |= {"split_by": "voting", "split_values": ["average", "majority"]}
    job = finish(panel, panel.post("/api/sweep", json=question).json())
    assert job["status"] == "done", job["error"]
    rows = job["result"]["rows"]
    assert [(r["group"], r["x"]) for r in rows] == [
        ("average", 1),
        ("average", 3),
        ("majority", 1),
        ("majority", 3),
    ]
    alone = panel.post("/api/evaluate", json={"setup": QUICK}).json()
    assert rows[1]["committee"]["value"] == alone["committee"]["value"]
    assert panel.get(f"/api/runs/{job['result']['id']}").json()["rows"] == rows


def test_a_sweep_that_never_works_fails_with_its_reason(panel):
    job = panel.post(
        "/api/sweep",
        json={"setup": {"question_types": ["None"]}, "name": "k", "values": [1, 2]},
    )
    job = finish(panel, job.json())
    assert job["status"] == "failed"
    assert "enough pairs" in job["error"]


def test_every_experiment_runs(panel):
    small = {"draws": 2, "sizes": [50]}
    for name, e in EXPERIMENTS.items():
        arguments = {a["name"]: small[a["name"]] for a in e.arguments if a["name"] in small}
        job = panel.post(
            "/api/experiment", json={"setup": {}, "name": name, "arguments": arguments}
        )
        job = finish(panel, job.json())
        assert job["status"] == "done", job["error"]
        assert job["result"]["blocks"]


def test_a_new_experiment_can_be_added_as_the_guide_says(panel):
    @experiment("My idea")
    def my_idea(run: Run, repeats: int = 3) -> list:
        """What this experiment does."""
        outcome = run.engine.run(run.setup, draws=repeats)
        return [numbers([("Gain", f"{outcome.gain['value']:.2f}", "over the best judge")])]

    try:
        listed = panel.get("/api/state").json()["experiments"]
        mine = next(e for e in listed if e["name"] == "My idea")
        assert mine["arguments"] == [{"name": "repeats", "label": "Repeats", "default": 3}]
        job = panel.post("/api/experiment", json={"setup": QUICK, "name": "My idea"}).json()
        assert finish(panel, job)["status"] == "done"
    finally:
        del EXPERIMENTS["My idea"]


def test_judges_and_pairs_pages(panel):
    judges = panel.post("/api/judges", json={"setup": {}}).json()
    assert len(judges["judges"]) == 33
    assert sorted(judges["order"]) == list(range(33))
    for show in panel.get("/api/state").json()["show"]:
        found = panel.post("/api/pairs", json={"setup": QUICK, "show": show, "count": 5}).json()
        assert found["found"] >= len(found["rows"])
    wrong = panel.post("/api/pairs", json={"setup": QUICK, "show": "wrong"}).json()["rows"]
    assert all(r["score"] * r["human"] < 0 for r in wrong)
    pair = panel.post(f"/api/pairs/{wrong[0]['id']}", json={"setup": QUICK}).json()
    assert len(pair["votes"]) == 32
    assert len(pair["answers"]) == 2
    assert panel.post("/api/pairs/999999", json={"setup": QUICK}).status_code == 404


def test_lab_side_views_and_what_if(panel):
    grown = panel.post("/api/growth", json={"setup": QUICK}).json()
    assert [p["x"] for p in grown["best"]] == list(range(1, 33))
    rows = panel.post("/api/without-one", json={"setup": QUICK}).json()["rows"]
    assert {r["member"] for r in rows} == {True, False}
    question = {"agreement": 0.75, "alike": 0.7, "judges": 32, "human_agreement": 0.8}
    assert panel.post("/api/what-if", json=question).json()["tau"] > 1
    assert len(panel.get("/api/typical").json()) == 3


def test_other_websites_can_not_ask_the_server(panel):
    assert panel.get("/api/state", headers={"host": "evil.example"}).status_code == 400


def test_the_package_holds_no_rows_of_the_dataset():
    """The dataset may not be shared, so only code and web files belong into the package."""
    allowed = {".py", ".js", ".css", ".html", ".svg", ".typed", ".pyc"}
    files = [f for f in Path(ROOT / "src" / "judgecommittee").rglob("*") if f.is_file()]
    assert {f.suffix for f in files if f.parent.name != "fonts"} <= allowed


def test_other_websites_can_not_send_commands_through_the_browser(panel):
    stranger = {"origin": "https://evil.example"}
    assert panel.post("/api/reload", headers=stranger).status_code == 403
    assert panel.get("/api/jobs", headers={"origin": "http://localhost:8032"}).status_code == 200


def test_broken_code_is_reported_and_never_loaded(panel, monkeypatch):
    restarts = []
    monkeypatch.setattr(server, "restart", lambda: restarts.append(1))
    monkeypatch.setattr(server, "problem_in_code", lambda: "SyntaxError: line 3")
    answer = panel.post("/api/reload")
    assert answer.status_code == 422
    assert "line 3" in answer.json()["problem"]
    assert not restarts


def test_the_examples_in_the_guide_work(panel):
    """The code that the guide page shows, copied out of the page and run."""
    page = (STATIC / "js" / "guide.js").read_text()
    examples = re.findall(r"code\(`(.+?)`\)", page, re.DOTALL)
    assert len(examples) == 2
    names = vars(rules_module) | vars(blocks_module) | vars(experiments_module)
    before = set(RULES), set(EXPERIMENTS)
    try:
        for example in examples:
            exec(example, dict(names))
        (new_rule,), (new_experiment,) = set(RULES) - before[0], set(EXPERIMENTS) - before[1]
        train = rules_module.Training(10, 10 * np.eye(3), np.array([2.0, 4.0, 6.0]))
        weights = RULES[new_rule].weights(train, np.array([0, 2]), 1.0)
        np.testing.assert_allclose(weights, [0.04, 0, 0.36])
        job = panel.post(
            "/api/experiment",
            json={"setup": {}, "name": new_experiment, "arguments": {"draws": 2}},
        )
        assert finish(panel, job.json())["status"] == "done"
    finally:
        for name in set(RULES) - before[0]:
            del RULES[name]
        for name in set(EXPERIMENTS) - before[1]:
            del EXPERIMENTS[name]


def test_experiments_that_ignore_the_lab_really_do(panel):
    """The page says so next to them. A setup with flipped votes must not leak into the result."""
    ask = {"name": "Why not twice the data?", "arguments": {}}
    strange = {"noise": 30, "baseline": "answer length"}
    runs = [
        finish(panel, panel.post("/api/experiment", json={"setup": s, **ask}).json())["result"]
        for s in ({}, strange)
    ]
    plain, other = (panel.get(f"/api/runs/{r['id']}").json() for r in runs)
    assert other["changes"] == []
    assert other["blocks"] == plain["blocks"]


def test_result_says_how_many_votes_the_weights_need(panel):
    result = panel.post("/api/evaluate", json={"setup": QUICK}).json()
    assert result["learned_from"] == pytest.approx(
        5240 - np.mean([c["pairs"] for c in result["chatbots"]])
    )
    few = panel.post("/api/evaluate", json={"setup": {**QUICK, "learn_from": "cheating"}}).json()
    assert few["learned_from"] is None


def test_polls_show_what_the_saving_factor_says():
    """The judges' help makes the polls τ times less variable, and not biased."""
    rng = np.random.default_rng(3)
    y = (rng.random(4000) < 0.6).astype(float)
    s = np.where(rng.random(4000) < 0.8, y, 1 - y)
    alone, helped = polls(y, s, people=200, tries=20_000)
    tau = saving_factor(y, s)
    assert tau > 1.4
    assert alone.var() / helped.var() == pytest.approx(tau, rel=0.04)
    assert helped.mean() == pytest.approx(y.mean(), abs=4 * helped.std() / 20_000**0.5)


def test_polls_for_the_start_page(panel):
    question = {"setup": {}, "chatbot": "gpt-4", "people": 100}
    chatbots = panel.post("/api/evaluate", json={"setup": {}, "draws": 0}).json()["chatbots"]
    question["chatbot"] = chatbots[0]["name"]
    team = panel.post("/api/polls", json=question).json()
    assert len(team["alone"]) == len(team["helped"]) == 200
    assert team["helped_within"] < team["alone_within"]
    assert team["worth"] == pytest.approx(chatbots[0]["committee"])
    # Nobody helps: then the two kinds of polls are the same, and the judges say nothing.
    nobody = {"members": "chosen", "chosen": []}
    empty = panel.post("/api/polls", json=question | {"setup": nobody}).json()
    assert empty["alone"] == empty["helped"]
    assert empty["judges_say"] is None
    assert empty["worth"] == 1
    assert panel.post("/api/polls", json=question | {"people": 1}).status_code == 422
    assert panel.post("/api/polls", json=question | {"chatbot": "x"}).status_code == 422
