"""Computes every run saved in results/runs/ again and compares all numbers.

    python scripts/repeat_saved_runs.py

The report reads some numbers from runs that were started in the control panel. This script shows
that they follow from the raw data and the current code. It changes no file.
"""

from __future__ import annotations

import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

from judgecommittee.data import load_preference_dissection, with_new_judge
from judgecommittee.engine import Engine
from judgecommittee.experiments import EXPERIMENTS, Run, sweep
from judgecommittee.panel.server import clean, dataset_from, summary
from judgecommittee.setup import Setup

RUNS = Path(__file__).parents[1] / "results" / "runs"
ALLOWED = 1e-6


def compute(saved: dict[str, Any]) -> tuple[Any, Any]:
    """The result of a saved run, and the same computed again."""
    engine = Engine(dataset_from(with_new_judge(load_preference_dissection())))
    setup = Setup.read(saved["setup"])
    if saved["kind"] == "lab":
        return saved["result"], summary(engine, engine.run(setup, saved["draws"]))
    run = Run(engine, setup, lambda *_: None, lambda: False, lambda _: None)
    if saved["kind"] == "sweep":
        q = saved["sweep"]
        rows = sweep(run, q["name"], q["values"], q["split_by"], q["split_values"], q["draws"])
        return saved["rows"], clean(rows)
    experiment = EXPERIMENTS[saved["experiment"]]
    return saved["blocks"], clean(experiment.function(run, **saved["arguments"]))


def differences(old: Any, new: Any, place: str = "") -> list[str]:
    """Every place where the two results differ. Text is not compared: wording may change."""
    if isinstance(old, dict) and isinstance(new, dict):
        shared = [k for k in old if k in new]
        return [d for k in shared for d in differences(old[k], new[k], f"{place}/{k}")]
    if isinstance(old, list) and isinstance(new, list):
        if len(old) != len(new):
            return [f"{place}: {len(old)} against {len(new)} entries"]
        return [d for i, o in enumerate(old) for d in differences(o, new[i], f"{place}/{i}")]
    if isinstance(old, int | float) and isinstance(new, int | float):
        return [] if abs(old - new) <= ALLOWED else [f"{place}: {old} against {new}"]
    if (old is None) != (new is None):
        return [f"{place}: {old} against {new}"]
    return []


def repeat(path: Path) -> tuple[str, list[str]]:
    old, new = compute(json.loads(path.read_text()))
    return path.stem, differences(old, new)


def main() -> None:
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(repeat, sorted(RUNS.glob("*.json"))))
    for name, different in results:
        print(f"{'same' if not different else 'DIFFERENT':10}{name}")
        for line in different[:5]:
            print("          ", line)
    if any(different for _, different in results):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
