"""Votes counted by hand, by a formula and by brute force, and the trap problems solved a second time."""

from itertools import count

import numpy as np
import pytest

from promptlab import voting
from promptlab.traps import KINDS, traps


def test_votes_by_hand():
    assert voting.vote(["7", "7", "5"], "7") == 1
    assert voting.vote(["7", "5", "5"], "7") == 0
    assert voting.vote(["7", "7", "5", "5", None], "7") == 0.5  # a tie is settled by a draw
    assert voting.vote(["7", None, None], "7") == 1  # replies without an answer do not vote
    assert voting.vote([None, None, None], "7") == 0


def test_chance_over_all_draws_by_hand():
    # Three voters from a, a, a, b, b: of ten draws one is aaa, six are aab, three are abb.
    assert voting.chance(list("aaabb"), "a", 3) == pytest.approx(0.7)
    assert voting.chance(list("aaabb"), "a", 1) == pytest.approx(0.6)
    assert voting.chance(list("aaabb"), "c", 3) == 0
    assert voting.unanimous(list("aaab"), 3) == {"a": 0.25, "b": 0}


def test_the_jury_formula():
    assert voting.jury(0.6, 3) == pytest.approx(0.648)
    assert voting.jury(0.5, 5) == pytest.approx(0.5)
    assert voting.jury(0.4, 5) < 0.4 < 0.6 < voting.jury(0.6, 5)


@pytest.mark.parametrize("right", [0.2, 0.4, 0.6, 0.8])
def test_two_answers_vote_as_the_formula_says(right):
    rng, rounds = np.random.default_rng(3), 1500
    found = [voting.chance(np.where(rng.random(15) < right, "a", "b").tolist(), "a", 5) for _ in range(rounds)]
    assert np.mean(found) == pytest.approx(voting.jury(right, 5), abs=0.02)


def test_scattered_mistakes_make_a_vote_better_than_the_formula():
    """A jury needs more than half. Here 40% is enough, because the mistakes do not agree with each other."""
    rng = np.random.default_rng(4)
    drawn = [rng.choice(list("abcdefg"), size=15, p=[0.4] + [0.1] * 6).tolist() for _ in range(600)]
    assert np.mean([voting.chance(answers, "a", 5) for answers in drawn]) > 0.55 > 0.4 > voting.jury(0.4, 5)


# The answers to the traps, found by walking through each story


def snail(high, up, down):
    place = 0
    for day in count(1):
        place += up
        if place >= high:
            return day
        place -= down


def algae(day):
    glass = [1.0]
    while len(glass) < day:
        glass.insert(0, glass[0] / 2)
    return glass.index(0.5) + 1


def drying(before, after):
    return next(kg for kg in range(1, 101) if (100 - before) * 100 == (100 - after) * kg)


STORIES = {
    "pair": lambda total, more: next(pen for pen in range(total) if pen + pen + more == total),
    "printers": lambda few, many: many / (few * 1 / few * many / few),  # one printer makes 1/few of a poster a minute
    "algae": algae,
    "snail": snail,
    "two speeds": lambda there, back: 2 * 120 / (120 / there + 120 / back),
    "up and down": lambda price, p: (price + price * p / 100) - (price + price * p / 100) * p / 100,
    "posts": lambda long, step: len(range(0, long + 1, step)),
    "cuts": lambda pieces, minutes: sum(minutes for _ in range(1, pieces)),
    "race": lambda place: place,
    "all but": lambda every, stay: every - (every - stay),
    "sisters": lambda brothers, sisters: len({"Iga", *range(sisters)}),
    "clock": lambda strikes, seconds, asked: np.linspace(0, seconds, strikes)[1] * (asked - 1),
    "stairs": lambda floor, seconds, asked: seconds / len(range(1, floor)) * len(range(1, asked)),
    "days": lambda first, last: len(range(first, last + 1)),
    "drying": drying,
    "handshakes": lambda people: sum(a < b for a in range(people) for b in range(people)),
}


def test_every_trap_has_the_right_answer_and_a_different_tempting_one():
    assert STORIES.keys() == KINDS.keys()
    for trap in traps():
        numbers = KINDS[trap.kind].numbers[int(trap.id[-1]) - 1]
        assert float(trap.answer) == pytest.approx(STORIES[trap.kind](*numbers)), trap.id
        assert trap.tempting != trap.answer, trap.id
        assert "{" not in trap.text
    assert len(traps()) == 48
