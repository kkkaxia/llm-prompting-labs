"""Agreement between repeats and intervals that count both the choice of examples and the luck of a repeat."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Interval:
    value: float
    low: float
    high: float

    @property
    def within_noise(self) -> bool:
        """For a difference: zero lies inside the interval."""
        return self.low <= 0 <= self.high

    def as_dict(self) -> dict[str, float]:
        return {"value": self.value, "low": self.low, "high": self.high}


def agreement(answers: Sequence[Hashable]) -> float:
    """Chance that two different repeats of one question gave the same answer."""
    n = len(answers)
    if n < 2:
        raise ValueError("agreement needs at least two answers")
    return sum(count * (count - 1) for count in Counter(answers).values()) / (n * (n - 1))


def softmax(scores: np.ndarray, temperature: float) -> np.ndarray:
    """Probabilities from which a token is drawn at a given temperature."""
    scaled = (scores - scores.max()) / temperature
    weights = np.exp(scaled)
    return weights / weights.sum()


def expected_agreement(scores: np.ndarray, temperature: float) -> float:
    """The same chance as `agreement`, computed from the scores without drawing anything."""
    return float((softmax(scores, temperature) ** 2).sum())


def interval(table: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Mean of a questions x repeats table with a 95% bootstrap interval.

    Questions are drawn first, then repeats inside every drawn question. Drawing single answers would treat
    three repeats of one question as three different questions and give an interval that is too narrow.
    """
    table = np.asarray(table, dtype=float)
    questions, repeats = table.shape
    rng = np.random.default_rng(seed)
    means = np.empty(draws)
    for i in range(draws):
        rows = rng.integers(questions, size=(questions, 1))
        means[i] = table[rows, rng.integers(repeats, size=(questions, repeats))].mean()
    low, high = np.quantile(means, [0.025, 0.975])
    return Interval(float(table.mean()), float(low), float(high))


def difference(second: np.ndarray, first: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Mean of `second` minus mean of `first`, both measured on the same questions."""
    second, first = np.asarray(second, dtype=float), np.asarray(first, dtype=float)
    if len(second) != len(first):
        raise ValueError("both tables need the same questions")
    questions = len(first)
    rng = np.random.default_rng(seed)
    gaps = np.empty(draws)
    for i in range(draws):
        rows = rng.integers(questions, size=(questions, 1))
        drawn = [t[rows, rng.integers(t.shape[1], size=(questions, t.shape[1]))].mean() for t in (second, first)]
        gaps[i] = drawn[0] - drawn[1]
    low, high = np.quantile(gaps, [0.025, 0.975])
    return Interval(float(second.mean() - first.mean()), float(low), float(high))
