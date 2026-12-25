"""The control panel's server. It answers the web page's questions with the engine's numbers.

    pixi run panel            starts it and opens the browser
    pixi run panel-demo       the same with made-up votes, without the dataset

It only listens on this computer. The dataset never leaves it.
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
import sys
import threading
import time
import webbrowser
from collections.abc import Mapping
from dataclasses import asdict
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import numpy as np
import pandas as pd
import uvicorn
from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, PlainTextResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from judgecommittee import saved_studies, studies, theory
from judgecommittee.data import RAW, load_preference_dissection, to_votes, with_new_judge
from judgecommittee.engine import Dataset, Engine, Outcome
from judgecommittee.experiments import EXPERIMENTS, Run, growth, sweep, without_one
from judgecommittee.extras import extra_information
from judgecommittee.judges import describe
from judgecommittee.panel.jobs import Job, Jobs
from judgecommittee.panel.pairs import SHOW, PairReader
from judgecommittee.panel.polls import poll_chatbot
from judgecommittee.panel.store import CODE, ROOT, Store, log_entry
from judgecommittee.setup import GROUPS, PREREGISTERED, Setup, controls
from judgecommittee.simulate import World, as_file_table, make_votes
from judgecommittee.votes import Votes

STATIC = Path(__file__).parent / "static"
STUDIES = (studies.__name__, saved_studies.__name__)  # importing them fills EXPERIMENTS
THIS_COMPUTER = ["localhost", "127.0.0.1", "testserver"]
PORT = 8032
STARTED = time.time()  # tells the page whether a restart has happened
Json = dict[str, Any]


def dataset_from(table: pd.DataFrame) -> Dataset:
    words = [
        float(a["num_words"]) - float(b["num_words"])
        for a, b in zip(table["response_1"], table["response_2"], strict=True)
    ]
    types = table["scenario_group"].to_numpy(dtype=np.str_)
    return Dataset(to_votes(table), types, np.sign(np.array(words)), extra_information(table))


def demo_table(judge_names: tuple[str, ...]) -> pd.DataFrame:
    """A made-up dataset in the format of the real one, so the panel runs without the real one."""
    rng = np.random.default_rng(1)
    votes = make_votes(World(), 5240, rng)
    named = Votes(votes.model_1, votes.model_2, votes.human, votes.judges, judge_names, votes.query)
    table = as_file_table(named)
    types = ["Code", "Advice", "Creative Writing", "Exam Questions"]
    table["scenario_group"] = rng.choice(types, len(table))
    for column in ("response_1", "response_2"):
        words = rng.integers(20, 400, len(table))
        table[column] = pd.Series(
            [
                {
                    "model": r["model"],
                    "num_words": int(w),
                    "content": f"A made-up answer of {w} words." + "\n- point" * (w % 4),
                }
                for r, w in zip(table[column], words, strict=True)
            ]
        )
    # The checklist: people like relevant answers in this made-up world, and don't care for jokes.
    liked = rng.integers(0, 3, len(table)) + (votes.human > 0)
    for i, relevance in ((1, liked), (2, 3 - liked)):
        funny = rng.integers(0, 4, len(table))
        table[f"basic_response_{i}"] = pd.Series(
            [{"relevance": int(r), "funny": int(f)} for r, f in zip(relevance, funny, strict=True)]
        )
        table[f"errors_response_{i}"] = pd.Series([{"errors": []} for _ in range(len(table))])
    # A new judge that read some of the pairs.
    unread = rng.random(len(table)) > 0.3
    for column, luck in (("new_vote", 1.5), ("new_full", 1.0)):
        said = np.clip(np.round(votes.human + rng.normal(0, luck, len(table))), -2, 2)
        table[column] = np.where(unread, np.nan, said)
    return table


def clean(value: Any) -> Any:
    """Turn numpy values into plain ones, and numbers that JSON doesn't know into null."""
    if isinstance(value, Mapping):
        return {str(k): clean(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [clean(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def summary(engine: Engine, outcome: Outcome) -> Json:
    """One outcome as the panel needs it."""

    def low_high(draws: Any, tau: Any, m: int) -> list[float | None]:
        if draws is None:
            return [None, None]
        spread = 1.96 * float(np.log(draws[:, m]).std(ddof=1))
        return [float(tau[m] * np.exp(-spread)), float(tau[m] * np.exp(spread))]

    chatbots = [
        {
            "name": name,
            "pairs": outcome.pairs[m],
            "win_rate": outcome.win_rate[m],
            "committee": outcome.tau[m],
            "committee_range": low_high(outcome.draws_tau, outcome.tau, m),
            "baseline": outcome.tau_baseline[m],
            "baseline_range": low_high(outcome.draws_baseline, outcome.tau_baseline, m),
        }
        for m, name in enumerate(outcome.chatbots)
    ]
    voters = [
        {
            "judge": judge,
            "weight": outcome.weights[:, j].mean(),
            "seat": (outcome.weights[:, j] != 0).mean(),
            "baseline": np.abs(
                outcome.baseline_votes[:, j]
            ).mean(),  # how often it was the baseline
        }
        for j, judge in enumerate(engine.voters)
    ]
    extras = [
        {"name": name, "weight": outcome.weights[:, len(engine.voters) + i].mean()}
        for i, name in enumerate(engine.column_names(outcome.setup)[len(engine.voters) :])
    ]
    gain = outcome.gain
    if gain["low"] is None or gain["high"] is None:
        verdict = "no interval"
    elif gain["low"] > 1:
        verdict = "better"
    elif gain["high"] < 1:
        verdict = "worse"
    else:
        verdict = "unclear"
    data, learned_from = engine.slice_of(outcome.setup), None
    if outcome.setup.learn_from == "other chatbots":  # human votes behind the weights, on average
        used = [data.pairs - len(data.own[data.names.index(c)]) for c in outcome.chatbots]
        learned_from = float(np.mean(used))
    result: Json = clean(
        {
            "committee": outcome.committee,
            "baseline": outcome.baseline,
            "gain": gain,
            "verdict": verdict,
            "chatbots": chatbots,
            "voters": voters,
            "extras": extras,
            "ahead": int((outcome.tau > outcome.tau_baseline).sum()),
            "pairs": data.pairs,
            "learned_from": learned_from,
            "changes": outcome.setup.changes(),
        }
    )
    return result


def other_votes_only(setup: Setup) -> Setup:
    """Views that need hundreds of runs at once are too slow for learning from the same votes."""
    if setup.learn_from == "same votes":
        raise ValueError("this view is too slow while the weights are learned from the same votes")
    return setup


def headline(result: Json) -> str:
    committee, baseline, gain = result["committee"], result["baseline"], result["gain"]
    line = (
        f"100 human votes with the committee are worth {100 * committee['value']:.0f}, "
        f"with the baseline {100 * baseline['value']:.0f}. Gain {gain['value']:.3f}"
    )
    if gain["low"] is not None:
        line += f" (95% interval {gain['low']:.3f} to {gain['high']:.3f})"
    return line + "."


def create_app(table: pd.DataFrame, runs_folder: Path, demo: bool = False) -> FastAPI:
    app = FastAPI(title="Judge committee panel", docs_url="/api/docs", openapi_url="/api/openapi")
    # Other websites must not be able to talk to this server through the browser.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=THIS_COMPUTER)
    engine = Engine(dataset_from(table))
    reader, store, jobs = PairReader(engine, table), Store(runs_folder), Jobs()

    def read(values: Mapping[str, Any]) -> Setup:
        return Setup.read(values)

    @app.exception_handler(ValueError)
    def wrong_input(request: Request, problem: ValueError) -> JSONResponse:
        return JSONResponse({"problem": str(problem)}, status_code=422)

    @app.exception_handler(KeyError)
    def missing(request: Request, problem: KeyError) -> JSONResponse:
        return JSONResponse({"problem": f"not found: {problem}"}, status_code=404)

    # --- Start of the page ------------------------------------------------------------------

    @app.get("/api/state")
    def state() -> Json:
        votes = engine.data.votes
        everything = np.column_stack([votes.judges, engine.data.longer])
        agreement = (everything == votes.human[:, None]).mean(axis=0)
        types, counts = np.unique(engine.data.question_type, return_counts=True)
        chatbots, pairs = np.unique(
            np.concatenate([votes.model_1, votes.model_2]), return_counts=True
        )
        result: Json = clean(
            {
                "demo": demo,
                "started": STARTED,
                "code": CODE,
                "pairs": len(votes),
                "groups": GROUPS,
                "controls": controls(),
                "preregistered": asdict(PREREGISTERED),
                "judges": [
                    asdict(describe(v)) | {"agreement": a}
                    for v, a in zip(engine.voters, agreement, strict=True)
                ],
                "chatbots": [{"name": n, "pairs": p} for n, p in zip(chatbots, pairs, strict=True)],
                "question_types": [
                    {"name": n, "pairs": p} for n, p in zip(types, counts, strict=True)
                ],
                "experiments": [
                    {
                        "name": e.name,
                        "help": e.help,
                        "minutes": e.minutes,
                        "uses_setup": e.uses_setup,
                        "arguments": e.arguments,
                    }
                    for e in EXPERIMENTS.values()
                ],
                "show": SHOW,
            }
        )
        return result

    # --- Start --------------------------------------------------------------------------------

    @app.post("/api/polls")
    def some_polls(setup: Json = Body(), chatbot: str = Body(), people: int = Body()) -> Json:
        result: Json = clean(poll_chatbot(engine, read(setup), chatbot, people))
        return result

    # --- Lab ----------------------------------------------------------------------------------

    @app.post("/api/evaluate")
    def evaluate(setup: Json = Body(), draws: int = Body(0)) -> Json:
        return summary(engine, engine.run(read(setup), min(draws, 5000)))

    @app.post("/api/growth")
    def committee_growth(setup: Json = Body(embed=True)) -> Json:
        result: Json = clean(growth(engine, other_votes_only(read(setup))))
        return result

    @app.post("/api/without-one")
    def leave_one_out(setup: Json = Body(embed=True)) -> Json:
        return {"rows": clean(without_one(engine, other_votes_only(read(setup))))}

    # --- Sweeps and experiments ----------------------------------------------------------------

    @app.post("/api/sweep")
    def start_sweep(
        setup: Json = Body(),
        name: str = Body(),
        values: list[Any] = Body(),
        split_by: str | None = Body(None),
        split_values: list[Any] = Body([]),
        draws: int = Body(200),
        title: str = Body("Sweep"),
    ) -> Json:
        base = read(setup)
        question = {
            "name": name,
            "values": values,
            "split_by": split_by,
            "split_values": split_values,
            "draws": draws,
        }

        def work(job: Job) -> Json:
            run = Run(
                engine, base, job.report, lambda: job.stop_requested, lambda p: job.show(clean(p))
            )
            rows = sweep(run, name, values, split_by, split_values, draws)
            if all("problem" in row for row in rows):
                raise ValueError(rows[0]["problem"])
            content = clean({"sweep": question, "rows": rows, "seconds": job.seconds})
            return store.add("sweep", title, base, content)

        return jobs.start(title, work).as_dict()

    @app.post("/api/experiment")
    def start_experiment(
        setup: Json = Body(), name: str = Body(), arguments: Json = Body({})
    ) -> Json:
        chosen = EXPERIMENTS[name]
        # Some experiments always start from the preregistered setup, whatever the Lab shows.
        base = read(setup) if chosen.uses_setup else PREREGISTERED
        known = {a["name"]: a["default"] for a in chosen.arguments}
        given = {
            k: tuple(v) if isinstance(known[k], tuple) else type(known[k])(v)
            for k, v in arguments.items()
        }

        def work(job: Job) -> Json:
            run = Run(
                engine, base, job.report, lambda: job.stop_requested, lambda p: job.show(clean(p))
            )
            result = clean(chosen.function(run, **given))
            content = {
                "experiment": name,
                "arguments": clean(given),
                "blocks": result,
                "seconds": job.seconds,
            }
            return store.add("experiment", name, base, content)

        return jobs.start(name, work).as_dict()

    @app.get("/api/jobs")
    def all_jobs() -> list[Json]:
        # Only the id of the result and no unfinished rows, because the panel asks often.
        return [
            j.as_dict() | {"result": {"id": j.result.get("id")}, "partial": None}
            for j in jobs.all.values()
        ]

    @app.get("/api/jobs/{job_id}")
    def one_job(job_id: str) -> Json:
        return jobs.all[job_id].as_dict()

    @app.post("/api/jobs/{job_id}/stop")
    def stop_job(job_id: str) -> Json:
        jobs.all[job_id].stop_requested = True
        return jobs.all[job_id].as_dict()

    # --- Saved runs -------------------------------------------------------------------------------

    @app.get("/api/runs")
    def list_runs() -> list[Json]:
        hidden = {"blocks", "rows", "result"}
        return [
            {k: v for k, v in r.items() if k not in hidden}
            | {
                k: r["result"][k]
                for k in ("committee", "baseline", "gain", "verdict")
                if "result" in r
            }
            for r in store.list()
        ]

    @app.post("/api/runs")
    def save_run(
        setup: Json = Body(), name: str = Body(), note: str = Body(""), draws: int = Body(2000)
    ) -> Json:
        chosen = read(setup)
        result = summary(engine, engine.run(chosen, draws))
        saved = store.add(
            "lab",
            name,
            chosen,
            {"result": result, "draws": draws, "headline": headline(result), "note": note},
        )
        return saved

    @app.get("/api/runs/{run_id}")
    def one_run(run_id: str) -> Json:
        return store.get(run_id)

    @app.patch("/api/runs/{run_id}")
    def change_run(run_id: str, values: Json = Body()) -> Json:
        return store.change(run_id, values)

    @app.delete("/api/runs/{run_id}")
    def delete_run(run_id: str) -> Json:
        store.delete(run_id)
        return {"deleted": run_id}

    @app.get("/api/runs/{run_id}/log")
    def run_log(run_id: str) -> Response:
        return PlainTextResponse(log_entry(store.get(run_id)))

    @app.post("/api/runs/{run_id}/repeat")
    def repeat_run(run_id: str) -> Json:
        """Compute a saved Lab run again and compare the numbers."""
        saved = store.get(run_id)
        if saved["kind"] != "lab":
            raise HTTPException(422, "Only runs from the Lab can be repeated this way.")
        again = summary(engine, engine.run(read(saved["setup"]), saved["draws"]))
        largest = max(
            abs((again[part][k] or 0) - (saved["result"][part][k] or 0))
            for part in ("committee", "baseline", "gain")
            for k in ("value", "low", "high")
        )
        return {"largest_difference": largest, "same": largest < 1e-6, "result": again}

    # --- Judges -----------------------------------------------------------------------------------

    @app.post("/api/judges")
    def judges(setup: Json = Body(embed=True)) -> Json:
        chosen = read(setup)
        data, votes = engine.slice_of(chosen), engine.data.votes
        between, human = theory.inside_correlations(engine, chosen)
        types = np.unique(engine.data.question_type)
        everything = np.column_stack([votes.judges, engine.data.longer])
        right = everything == votes.human[:, None]
        mistakes = np.corrcoef((~right).astype(float).T)
        rows = []
        for j, voter in enumerate(engine.voters):
            alone = engine.run(
                Setup.read(
                    asdict(chosen)
                    | {
                        "members": "chosen",
                        "chosen": [voter],
                        "voting": "average",
                        "learn_from": "other chatbots",
                        "length": False,
                    }
                )
            )
            others = [i for i in range(len(votes.judge_names)) if i != j]
            nearest = sorted(others, key=lambda i: -between[j, i])[:3]
            rows.append(
                asdict(describe(voter))
                | {
                    "agreement": right[:, j].mean(),
                    "tau": alone.committee["value"],
                    "alike": between[j, others].mean(),
                    "inside": human[j],
                    "nearest": [
                        {"name": engine.voters[i], "alike": between[j, i]} for i in nearest
                    ],
                    "by_type": {
                        str(t): right[engine.data.question_type == t, j].mean() for t in types
                    },
                    "longer": (everything[:, j] == engine.data.longer)[
                        engine.data.longer != 0
                    ].mean(),
                }
            )
        longer_people = (votes.human == engine.data.longer)[engine.data.longer != 0].mean()
        result: Json = clean(
            {
                "judges": rows,
                "order": _similar_order(between),
                "votes": between,
                "mistakes": mistakes,
                "pairs": data.pairs,
                "longer_people": longer_people,
            }
        )
        return result

    # --- Pairs ------------------------------------------------------------------------------------

    @app.post("/api/pairs")
    def pairs(
        setup: Json = Body(),
        show: str = Body("all"),
        question_type: str = Body(""),
        chatbot: str = Body(""),
        search: str = Body(""),
        start: int = Body(0),
        count: int = Body(40),
    ) -> Json:
        chosen = read(setup)
        found = reader.find(chosen, show, question_type, chatbot, search)
        page = found[start : start + min(count, 200)]
        return {"found": len(found), "rows": clean([reader.short(int(i), chosen) for i in page])}

    @app.post("/api/pairs/{number}")
    def pair(number: int, setup: Json = Body(embed=True)) -> Json:
        if not 0 <= number < len(engine.data.votes):
            raise KeyError(number)
        result: Json = clean(reader.full(number, read(setup)))
        return result

    # --- What if ----------------------------------------------------------------------------------

    @app.post("/api/what-if")
    def what_if(
        agreement: float = Body(),
        alike: float = Body(),
        judges: int = Body(),
        human_agreement: float = Body(),
        votes_per_pair: int = Body(1),
    ) -> Json:
        result: Json = clean(
            theory.what_if(agreement, alike, judges, human_agreement, votes_per_pair)
            | {"map": theory.what_if_map(judges, human_agreement, votes_per_pair)}
        )
        return result

    @app.get("/api/typical")
    def typical() -> list[Json]:
        order = np.argsort(-theory.inside_correlations(engine, PREREGISTERED)[1][:-1])
        groups = [("all 32 judges", order), ("the best 5", order[:5]), ("the best 2", order[:2])]
        return [
            clean({"name": name} | theory.typical(engine, PREREGISTERED, [int(i) for i in chosen]))
            for name, chosen in groups
        ]

    # --- New code -------------------------------------------------------------------------------

    @app.post("/api/reload")
    def reload_code() -> Json:
        """Start the server again, so that it uses the code as it is now."""
        if any(j.status in {"waiting", "running"} for j in jobs.all.values()):
            raise ValueError("An experiment is still running. Stop it or wait for it.")
        problem = problem_in_code()
        if problem:
            raise ValueError(
                f"The new code has a problem, so the old one keeps running.\n\n{problem}"
            )
        threading.Timer(0.3, restart).start()
        return {"started": STARTED}

    @app.middleware("http")
    async def only_this_page(request: Request, call_next: Any) -> Any:
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).hostname not in THIS_COMPUTER:
            return PlainTextResponse("Only the panel's own page may ask.", status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-cache"
        return response

    app.mount("/", StaticFiles(directory=STATIC, html=True), name="page")
    return app


def problem_in_code() -> str:
    """Load the code in a second Python. Returns the error message, or nothing if all is well."""
    test = [sys.executable, "-c", "import judgecommittee.panel.server"]
    answer = subprocess.run(test, capture_output=True, text=True, timeout=60)
    return "" if answer.returncode == 0 else answer.stderr.strip()


def restart() -> None:
    """Replace this program by a new one with the same options."""
    options = [o for o in sys.argv[1:] if o != "--no-browser"]
    command = [sys.executable, "-m", "judgecommittee.panel.server", *options, "--no-browser"]
    os.execv(sys.executable, command)


def _similar_order(between: Any) -> list[int]:
    """An order in which similar voters are neighbours, for the similarity map."""
    from scipy.cluster.hierarchy import leaves_list, linkage
    from scipy.spatial.distance import squareform

    distance = np.clip(1 - (between + between.T) / 2, 0, None)
    np.fill_diagonal(distance, 0)
    tree = linkage(squareform(distance, checks=False), "average", optimal_ordering=True)
    return [int(i) for i in leaves_list(tree)]


def main() -> None:
    parser = argparse.ArgumentParser(description="Control panel for the judge committee project")
    parser.add_argument("--demo", action="store_true", help="made-up votes instead of the dataset")
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--no-browser", action="store_true", help="don't open the browser")
    options = parser.parse_args()

    path = RAW / "preference_dissection.parquet"
    if options.demo:
        from judgecommittee.simulate import JUDGE_NAMES

        table = demo_table(JUDGE_NAMES)
    elif path.exists():
        table = with_new_judge(load_preference_dissection(path))
    else:
        raise SystemExit(
            "The dataset is missing. Run `pixi run data` first, or try `pixi run panel-demo`."
        )
    folder = ROOT / "results" / ("runs-demo" if options.demo else "runs")
    app = create_app(table, folder, options.demo)
    address = f"http://localhost:{options.port}"
    print(f"\n  The control panel is ready: {address}\n  Stop it with Ctrl+C.\n")
    if not options.no_browser:
        threading.Timer(1.0, webbrowser.open, [address]).start()
    uvicorn.run(app, host="127.0.0.1", port=options.port, log_level="warning")


if __name__ == "__main__":
    main()
