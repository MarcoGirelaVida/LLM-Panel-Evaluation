"""Results as simple building blocks that the control panel knows how to draw.

An experiment returns a list of blocks. Every block is a plain dictionary, so it can be saved as
JSON and drawn again later.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

Block = dict[str, Any]


def text(body: str) -> Block:
    """A short paragraph in plain words."""
    return {"type": "text", "body": body}


def numbers(items: Sequence[tuple[str, str, str]]) -> Block:
    """Big numbers in a row: (label, value, note)."""
    return {
        "type": "numbers",
        "items": [dict(zip(("label", "value", "note"), i, strict=True)) for i in items],
    }


def bars(
    title: str,
    rows: Sequence[dict[str, Any]],
    axis: str = "",
    start: float = 0.0,
    reference: tuple[float, str] | None = None,
    note: str = "",
) -> Block:
    """Horizontal bars. A row has `label` and `value`, and may have `low`, `high` and `role`.

    `role` sets the colour: "committee", "baseline" or "plain".
    """
    return {
        "type": "bars",
        "title": title,
        "rows": list(rows),
        "axis": axis,
        "start": start,
        "reference": reference,
        "note": note,
    }


def lines(
    title: str,
    series: Sequence[dict[str, Any]],
    x: str,
    y: str,
    reference: tuple[float, str] | None = None,
    log: bool = False,
    note: str = "",
) -> Block:
    """Lines over a numeric axis. A series has `name`, `points` as {x, y, low, high}, and `role`."""
    return {
        "type": "lines",
        "title": title,
        "series": list(series),
        "x": x,
        "y": y,
        "reference": reference,
        "log": log,
        "note": note,
    }


def dots(title: str, points: Sequence[dict[str, Any]], x: str, y: str, note: str = "") -> Block:
    """A cloud of named points {label, x, y, group}."""
    return {"type": "dots", "title": title, "points": list(points), "x": x, "y": y, "note": note}


def split(
    title: str,
    parts: Sequence[tuple[str, float]],
    note: str = "",
    mark: tuple[float, str] | None = None,
) -> Block:
    """One whole, divided into named parts. `mark` is a labelled position on the same scale."""
    return {
        "type": "split",
        "title": title,
        "note": note,
        "mark": mark,
        "parts": [{"label": name, "value": value} for name, value in parts],
    }


def table(
    title: str, columns: Sequence[str], rows: Sequence[Sequence[Any]], note: str = ""
) -> Block:
    return {
        "type": "table",
        "title": title,
        "columns": list(columns),
        "rows": [list(r) for r in rows],
        "note": note,
    }
