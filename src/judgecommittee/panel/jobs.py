"""Long experiments run one after the other in the background, with progress and a stop button."""

from __future__ import annotations

import itertools
import time
import traceback
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Job:
    id: str
    name: str
    status: str = "waiting"  # waiting, running, done, failed, stopped
    done: float = 0.0
    step: str = ""
    result: dict[str, Any] = field(default_factory=dict)
    partial: Any = None  # what the experiment has shown so far
    error: str = ""
    started: float = 0.0
    seconds: float = 0.0
    stop_requested: bool = False

    def report(self, done: float, step: str) -> None:
        self.done, self.step = done, step
        self.seconds = time.time() - self.started

    def show(self, partial: Any) -> None:
        self.partial = partial

    def as_dict(self) -> dict[str, Any]:
        left = self.seconds * (1 - self.done) / self.done if self.done > 0.02 else None
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status,
            "done": self.done,
            "step": self.step,
            "result": self.result,
            "partial": self.partial if self.status == "running" else None,
            "error": self.error,
            "seconds": self.seconds,
            "seconds_left": left if self.status == "running" else None,
        }


class Jobs:
    def __init__(self) -> None:
        self._numbers = itertools.count(1)
        self._pool = ThreadPoolExecutor(max_workers=1)
        self.all: dict[str, Job] = {}

    def start(self, name: str, work: Callable[[Job], dict[str, Any]]) -> Job:
        job = Job(str(next(self._numbers)), name)
        self.all[job.id] = job
        self._pool.submit(self._run, job, work)
        return job

    @staticmethod
    def _run(job: Job, work: Callable[[Job], dict[str, Any]]) -> None:
        if job.stop_requested:
            job.status = "stopped"
            return
        job.status, job.started = "running", time.time()
        try:
            job.result = work(job)
            job.status, job.done = "done", 1.0
        except InterruptedError:
            job.status = "stopped"
        except Exception as problem:  # shown in the panel, so a bug in an experiment is visible
            job.status = "failed"
            job.error = f"{type(problem).__name__}: {problem}\n\n{traceback.format_exc()}"
        job.seconds = time.time() - job.started
