"""Turns saved answers into tables: one row for a question, one column for a repeat."""

from __future__ import annotations

from collections.abc import Callable
from functools import lru_cache

import numpy as np

from promptlab import tasks


@lru_cache
def _known(name: str) -> dict[str, tasks.Example]:
    kind, _, language = name.partition(" ")
    load = tasks.problems if kind == "problems" else lambda part: tasks.commands(part, language)
    return {example.id: example for part in ("dev", "test") for example in load(part)}


def part_of(row: dict) -> str:
    return _known(row["set"])[row["id"]].part


def read(row: dict) -> str | None:
    """What the reply says, by the rule for its set."""
    if row["set"] == "problems":
        return tasks.read_number(row["text"], row["finished"])
    return tasks.read_label(row["text"])


def grade(row: dict) -> str:
    return tasks.grade(read(row), _known(row["set"])[row["id"]].answer)


def right(row: dict) -> bool:
    return grade(row) == tasks.RIGHT


def unread(row: dict) -> bool:
    return grade(row) == tasks.UNREAD


def last_number_right(row: dict) -> bool:
    """The looser rule, used to check that a conclusion does not depend on how replies are read."""
    return tasks.grade(tasks.last_number(row["text"]), _known(row["set"])[row["id"]].answer) == tasks.RIGHT


def select(rows: list[dict], part: str | None = None, **fields) -> list[dict]:
    found = [row for row in rows if all(row[name] == value for name, value in fields.items())]
    return found if part is None else [row for row in found if part_of(row) == part]


def table(rows: list[dict], value: Callable[[dict], float]) -> np.ndarray:
    """Questions x repeats, always in the same order. A missing or doubled answer is an error."""
    cells = {(row["id"], row["repeat"]): float(value(row)) for row in rows}
    questions = sorted({question for question, _ in cells})
    repeats = sorted({repeat for _, repeat in cells})
    if not cells or len(cells) != len(rows) or len(cells) != len(questions) * len(repeats):
        raise ValueError(f"incomplete answers: {len(rows)} for {len(questions)} questions and {len(repeats)} repeats")
    return np.array([[cells[question, repeat] for repeat in repeats] for question in questions])
