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


@pytest.mark.parametrize(("questions", "repeats"), [(40, 10), (100, 2), (200, 3)])
def test_intervals_cover_the_truth_about_95_times_in_100(questions, repeats):
    """The three sizes used in the labs. Questions differ in difficulty, the second prompt is better by 10 points.

    Both ends matter: below 0.925 the interval promises too much, above 0.975 it hides real differences.
    """
    rng = np.random.default_rng(questions)
    rounds, single, paired, narrow = 1500, 0, 0, 0
    for i in range(rounds):
        chances = rng.uniform(0, 0.9, questions)
        first, second = answers(rng, chances, repeats), answers(rng, chances + 0.1, repeats)
        mean, gap = stats.interval(first, draws=400, seed=i), stats.difference(second, first, draws=400, seed=i)
        single += mean.low <= 0.45 <= mean.high
        paired += gap.low <= 0.1 <= gap.high
        # The mistake to avoid: repeats of a question taken for new questions.
        flat = stats.interval(first.reshape(-1, 1), draws=400, seed=i) if i < 50 else mean
        narrow += (flat.high - flat.low) < (mean.high - mean.low)
    assert 0.925 <= single / rounds <= 0.975
    assert 0.925 <= paired / rounds <= 0.975
    assert narrow >= 45


def test_ten_questions_give_intervals_that_are_a_little_too_narrow():
    """Said on the page of lab 2, where ten terms were explained five times."""
    rng, rounds, caught = np.random.default_rng(10), 1500, 0
    for i in range(rounds):
        found = stats.interval(answers(rng, rng.uniform(0, 0.9, 10), 5), draws=400, seed=i)
        caught += found.low <= 0.45 <= found.high
    assert 0.88 <= caught / rounds <= 0.925


def test_verdict_names_an_interval_that_ends_close_to_zero():
    assert stats.Interval(0.05, 0.01, 0.09).on_the_edge
    assert stats.Interval(-0.04, -0.09, 0.0).on_the_edge
    assert not stats.Interval(0.05, 0.011, 0.09).on_the_edge
    assert stats.Interval(0.0, -0.05, 0.05).verdict() == {
        "value": 0.0, "low": -0.05, "high": 0.05, "within noise": True, "on the edge": False
    }  # fmt: skip


def test_a_rounding_error_at_zero_does_not_change_the_verdict():
    for error in (-3e-18, 0.0, 3e-18):
        assert stats.Interval(-0.04, -0.09, error).within_noise
        assert stats.Interval(0.04, error, 0.09).within_noise
        assert stats.Interval(0.05, 0.01 + error, 0.09).on_the_edge
    assert not stats.Interval(0.04, 0.0001, 0.09).within_noise


def test_repeats_that_always_agree_add_nothing():
    table = np.array([[1.0], [0.0], [1.0], [1.0]])
    assert stats.interval(table) == stats.interval(np.repeat(table, 5, axis=1))


def test_a_difference_needs_the_same_questions():
    with pytest.raises(ValueError):
        stats.difference(np.ones((3, 2)), np.ones((4, 2)))
