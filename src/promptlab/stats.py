"""Agreement between repeats, and intervals that count both the choice of questions and the luck of a repeat."""

from __future__ import annotations

from collections import Counter
from collections.abc import Hashable, Sequence
from dataclasses import dataclass

import numpy as np

EDGE = 0.01  # one percentage point
TINY = 1e-9  # an end that should be exactly 0 may come out as 0.000...3, depending on the computer


@dataclass(frozen=True)
class Interval:
    value: float
    low: float
    high: float

    @property
    def within_noise(self) -> bool:
        """For a difference: zero lies inside the interval."""
        return self.low <= TINY and self.high >= -TINY

    @property
    def on_the_edge(self) -> bool:
        """For a difference: an end lies within one point of zero, so another sample could change the verdict."""
        return min(abs(self.low), abs(self.high)) <= EDGE + TINY

    def verdict(self) -> dict[str, float | bool]:
        return self.as_dict() | {"within noise": self.within_noise, "on the edge": self.on_the_edge}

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


def bootstrap(values: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Mean of one value per question with a 95% interval: the questions are drawn again with repetition."""
    values = np.asarray(values, dtype=float)
    rows = np.random.default_rng(seed).integers(len(values), size=(draws, len(values)))
    low, high = np.quantile(values[rows].mean(axis=1), [0.025, 0.975])
    return Interval(float(values.mean()), float(low), float(high))


def interval(table: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Mean of a questions x repeats table with a 95% interval.

    Only questions are drawn. The average of a question already carries the luck of its repeats, so drawing the
    repeats as well would count that luck twice and make the interval too wide. Drawing single answers would make
    it too narrow, because three repeats of one question are not three questions.
    """
    return bootstrap(np.asarray(table, dtype=float).mean(axis=1), draws, seed)


def difference(second: np.ndarray, first: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Mean of `second` minus mean of `first`, both measured on the same questions."""
    second, first = np.asarray(second, dtype=float), np.asarray(first, dtype=float)
    if len(second) != len(first):
        raise ValueError("both tables need the same questions")
    return bootstrap(second.mean(axis=1) - first.mean(axis=1), draws, seed)


def ratio(part: np.ndarray, whole: np.ndarray, draws: int = 4000, seed: int = 0) -> Interval:
    """Sum of `part` divided by sum of `whole`, one number in each for a question, with a 95% interval.

    For shares counted among some replies only, for example repaired queries among the refused ones: a question may have
    many of them or none. The questions are drawn again, as in `bootstrap`.
    """
    part, whole = np.asarray(part, dtype=float), np.asarray(whole, dtype=float)
    rows = np.random.default_rng(seed).integers(len(whole), size=(draws, len(whole)))
    bottom = whole[rows].sum(axis=1)
    shares = part[rows].sum(axis=1)[bottom > 0] / bottom[bottom > 0]
    low, high = np.quantile(shares, [0.025, 0.975])
    return Interval(float(part.sum() / whole.sum()), float(low), float(high))
