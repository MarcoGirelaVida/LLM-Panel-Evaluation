"""Saved runs: one JSON file per run in results/runs/, so git can keep them."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from judgecommittee.setup import Setup

ROOT = Path(__file__).parents[3]
Saved = dict[str, Any]


def code_version() -> str:
    """The current commit, with a + if files were changed since."""
    try:
        run = ["git", "-C", str(ROOT)]
        commit = subprocess.run(
            [*run, "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True
        ).stdout.strip()
        changed = subprocess.run(
            [*run, "status", "--porcelain", "src"], capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return commit + ("+" if changed else "")


# Read once at the start, because that is the code which computes the results.
CODE = code_version()


class Store:
    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def _path(self, run_id: str) -> Path:
        if not re.fullmatch(r"[0-9a-z-]{1,80}", run_id):
            raise KeyError(run_id)
        return self.folder / f"{run_id}.json"

    def add(self, kind: str, name: str, setup: Setup, content: Mapping[str, Any]) -> Saved:
        now = datetime.now().astimezone()
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40] or kind
        run_id = f"{now:%Y%m%d-%H%M%S}-{slug}"
        while self._path(run_id).exists():
            run_id += "-2"
        saved = {
            "id": run_id,
            "kind": kind,
            "name": name,
            "created": now.isoformat(timespec="seconds"),
            "note": "",
            "starred": False,
            "code": CODE,
            "setup": setup.shown(),
            "changes": setup.changes(),
            **content,
        }
        self._write(saved)
        return saved

    def _write(self, saved: Saved) -> None:
        self.folder.mkdir(parents=True, exist_ok=True)
        path = self._path(saved["id"])
        path.write_text(json.dumps(saved, indent=1, ensure_ascii=False) + "\n")

    def get(self, run_id: str) -> Saved:
        path = self._path(run_id)
        if not path.exists():
            raise KeyError(run_id)
        saved: Saved = json.loads(path.read_text())
        return saved

    def list(self) -> list[Saved]:
        runs = [json.loads(p.read_text()) for p in self.folder.glob("*.json")]
        return sorted(runs, key=lambda r: r["created"], reverse=True)

    def change(self, run_id: str, values: Mapping[str, Any]) -> Saved:
        saved = self.get(run_id)
        saved |= {k: v for k, v in values.items() if k in {"name", "note", "starred"}}
        self._write(saved)
        return saved

    def delete(self, run_id: str) -> None:
        self.get(run_id)
        self._path(run_id).unlink()


def log_entry(saved: Saved) -> str:
    """The run as an entry for docs/AI/analysis-log.md, in the group's template."""
    changes = saved["changes"]
    kind = "exploratory" if changes or saved["kind"] != "lab" else "confirmatory"
    deviation = "; ".join(f"{c['label']}: {c['here']} instead of {c['there']}" for c in changes)
    lines = [
        f"### {saved['created'][:10]}: {saved['name']}",
        "- **Who:** (your name)",
        f"- **Type:** {kind}",
        f"- **Goal:** {saved['note'] or '(why did you try this?)'}",
        f"- **What was done:** control panel, code version {saved['code']}, "
        f"file `results/runs/{saved['id']}.json`",
        f"- **Result:** {saved.get('headline', '(see the file)')}",
        "- **Dead ends / what failed:**",
        "- **AI mistakes caught:**",
        f"- **Deviation from the preregistration:** {deviation or 'none'}",
        "- **Next:**",
    ]
    return "\n".join(lines) + "\n"
