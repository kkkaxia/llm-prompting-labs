"""Limits, JSON and seeds against hand counts and against a sampler with a known answer."""

from collections import Counter

import numpy as np
import pytest

from promptlab import sampling
from promptlab.models import Settings

CHANCES = {"a": 0.5, "b": 0.2, "c": 0.15, "d": 0.1, "e": 0.05}


def test_which_tokens_stay():
    assert sampling.kept(CHANCES) == list("abcde")
    assert sampling.kept(CHANCES, top_k=2) == ["a", "b"]
    assert sampling.kept(CHANCES, top_p=0.4) == ["a"]
    assert sampling.kept(CHANCES, top_p=0.6) == ["a", "b"]  # "a" alone gives only 0.5
    assert sampling.kept(CHANCES, top_p=0.8) == ["a", "b", "c"]
    # After top-k the shares are counted again: "a" is 0.5 of 0.7, which is above 0.7 already.
    assert sampling.kept(CHANCES, top_p=0.7, top_k=2) == ["a"]


def test_temperature_by_hand():
    cold = sampling.heated({"a": 0.6, "b": 0.3}, 0.5)
    assert cold == pytest.approx({"a": 0.8, "b": 0.2})  # squares: 0.36 to 0.09
    assert sampling.heated(CHANCES, 1.0) == pytest.approx(CHANCES)


def test_the_limit_comes_before_the_temperature():
    """With heat first, "a" would have less than half and top-p 0.5 would let a second token in."""
    settings = Settings(temperature=3.0, top_p=0.5)
    assert sampling.limited(CHANCES, settings) == {"a": 1.0}
    assert sampling.kept(sampling.heated(CHANCES, 3.0), top_p=0.5) == ["a", "b"]


def test_distance_by_hand():
    assert sampling.distance({"a": 0.5, "b": 0.5}, {"a": 5, "b": 5}) == 0
    assert sampling.distance({"a": 0.5, "b": 0.5}, {"a": 10}) == pytest.approx(0.5)
    assert sampling.distance({"a": 1.0}, {"b": 3}) == 1


def test_a_right_sampler_stays_within_luck_and_a_wrong_one_does_not():
    rng, names = np.random.default_rng(1), list(CHANCES)

    def far(chances) -> float:
        found, rounds = 0, 400
        for _ in range(rounds):
            drawn = Counter(rng.choice(names, size=300, p=list(chances.values())).tolist())
            found += sampling.distance(CHANCES, drawn) > sampling.distance_by_luck(CHANCES, 300, rounds=500)[1]
        return found / rounds

    assert far(CHANCES) == pytest.approx(0.05, abs=0.035)
    assert far(sampling.heated(CHANCES, 0.7)) > 0.9


@pytest.mark.parametrize(
    ("reply", "plain", "fenced"),
    [
        ('{"category": "news", "words": 3}', True, True),
        ('```json\n{"category": "news", "words": 3}\n```', False, True),
        ('Here it is: {"category": "news", "words": 3}', False, False),
        ('{"category": "news", "words": 3', False, False),
    ],
)
def test_reading_json(reply, plain, fenced):
    assert (sampling.parsed(reply) is not None) == plain
    assert (sampling.parsed(reply, fences=True) is not None) == fenced


@pytest.mark.parametrize(
    ("value", "good"),
    [
        ({"category": "news", "words": 3}, True),
        ({"words": 3, "category": "news"}, True),
        ({"category": "recipe", "words": 3}, False),
        ({"category": "news", "words": "3"}, False),
        ({"category": "news", "words": 3.0}, False),
        ({"category": "news", "words": True}, False),
        ({"category": "news"}, False),
        ({"category": "news", "words": 3, "note": ""}, False),
        (["news", 3], False),
        (None, False),
    ],
)
def test_the_form_of_a_reply(value, good):
    assert sampling.fits(value) == good
