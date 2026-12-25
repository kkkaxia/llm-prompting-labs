"""Agreement and intervals against hand counts, formulas and data with a planted answer."""

import numpy as np
import pytest

from promptlab import stats


def test_agreement_counted_by_hand():
    assert stats.agreement(["a", "a", "a"]) == 1
    assert stats.agreement(["a", "b", "c"]) == 0
    assert stats.agreement(["a", "a", "b", "b"]) == pytest.approx(2 / 6)  # pairs: aa and bb out of six


def test_temperature_changes_chances_as_the_formula_says():
    scores = np.log([0.7, 0.2, 0.1])
    assert stats.softmax(scores, 1.0) == pytest.approx([0.7, 0.2, 0.1])
    assert stats.softmax(scores, 0.5) == pytest.approx(np.array([0.49, 0.04, 0.01]) / 0.54)
    assert stats.expected_agreement(scores, 1.0) == pytest.approx(0.49 + 0.04 + 0.01)
    assert stats.expected_agreement(scores, 0.01) == pytest.approx(1)


def test_drawn_answers_agree_as_often_as_expected():
    rng = np.random.default_rng(0)
    scores = rng.normal(size=50)
    for temperature in (0.3, 0.7, 1.5):
        drawn = rng.choice(50, size=4000, p=stats.softmax(scores, temperature)).tolist()
        assert stats.agreement(drawn) == pytest.approx(stats.expected_agreement(scores, temperature), abs=0.015)


def answers(rng, chances, repeats):
    return rng.random((len(chances), repeats)) < chances[:, None]


def test_interval_catches_a_planted_difference_about_95_times_in_100():
    """Questions differ in difficulty; the second prompt is better by exactly 10 points on every question."""
    rng = np.random.default_rng(1)
    caught = false_alarms = narrow = 0
    rounds = 200
    for i in range(rounds):
        chances = rng.uniform(0, 0.9, 100)
        first, second, same = (answers(rng, c, 3) for c in (chances, chances + 0.1, chances))
        found = stats.difference(second, first, draws=400, seed=i)
        caught += found.low <= 0.1 <= found.high
        false_alarms += not stats.difference(same, first, draws=400, seed=i).within_noise
        # The mistake to avoid: three repeats of a question taken for three questions.
        mean = stats.interval(first, draws=400, seed=i)
        flat = stats.interval(first.reshape(-1, 1), draws=400, seed=i)
        narrow += (flat.high - flat.low) < (mean.high - mean.low)
    assert 0.92 <= caught / rounds <= 1
    assert false_alarms / rounds <= 0.07
    assert narrow / rounds > 0.95


def test_a_difference_needs_the_same_questions():
    with pytest.raises(ValueError):
        stats.difference(np.ones((3, 2)), np.ones((4, 2)))
