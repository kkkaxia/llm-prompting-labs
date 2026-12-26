"""Averages and intervals when every question may have a different number of replies.

Each question counts once, with the mean of its replies. Intervals come from drawing questions, as in the first labs.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable

import numpy as np

from promptlab import stats


def means(rows: Iterable[dict], question: str, value: Callable[[dict], float]) -> dict[str, float]:
    found: dict[str, list[float]] = {}
    for row in rows:
        found.setdefault(row[question], []).append(float(value(row)))
    return {name: float(np.mean(values)) for name, values in sorted(found.items())}


def interval(rows: Iterable[dict], question: str, value: Callable[[dict], float]) -> stats.Interval:
    found = means(rows, question, value)
    if not found:
        raise ValueError("no replies")
    return stats.bootstrap(np.array(list(found.values())))


def difference(second: dict[str, float], first: dict[str, float]) -> stats.Interval:
    """Mean of `second` minus mean of `first` on the questions that both have."""
    both = sorted(second.keys() & first.keys())
    if not both:
        raise ValueError("no common questions")
    return stats.bootstrap(np.array([second[name] - first[name] for name in both]))
