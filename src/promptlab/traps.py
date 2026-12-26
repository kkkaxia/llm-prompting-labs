"""Short problems that invite one particular wrong answer. Both the answer and the tempting one are computed.

Sixteen kinds, three sets of numbers in each. The kinds are well-known puzzles, the texts and numbers were written for
this repository.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from math import ceil

from promptlab.tasks import Example


@dataclass(frozen=True)
class Kind:
    text: str
    numbers: tuple[tuple[int, ...], ...]
    answer: Callable[..., float]
    tempting: Callable[..., float]


KINDS = {
    "pair": Kind(
        "A pen and a notebook cost {0} cents together. The notebook costs {1} cents more than the pen. "
        "How many cents does the pen cost?",
        ((130, 100), (260, 200), (190, 150)),
        lambda total, more: (total - more) / 2,
        lambda total, more: total - more,
    ),
    "printers": Kind(
        "{0} printers need {0} minutes to print {0} posters. "
        "How many minutes do {1} printers need to print {1} posters?",
        ((4, 80), (6, 120), (7, 50)),
        lambda few, many: few,
        lambda few, many: many,
    ),
    "algae": Kind(
        "Algae in a tank cover twice as much of the glass every day. They cover all of it on day {0}. "
        "On which day did they cover half of it?",
        ((20,), (36,), (14,)),
        lambda day: day - 1,
        lambda day: day / 2,
    ),
    "snail": Kind(
        "A snail climbs a wall that is {0} metres high. Every day it climbs {1} metres and every night it slides down "
        "{2} metres. On which day does it reach the top for the first time?",
        ((10, 3, 2), (12, 4, 2), (21, 6, 3)),
        lambda high, up, down: ceil((high - up) / (up - down)) + 1,
        lambda high, up, down: high / (up - down),
    ),
    "two speeds": Kind(
        "Ola rides to a lake at {0} km/h and returns along the same road at {1} km/h. "
        "What is her average speed for the whole trip in km/h?",
        ((20, 30), (30, 60), (12, 24)),
        lambda there, back: 2 * there * back / (there + back),
        lambda there, back: (there + back) / 2,
    ),
    "up and down": Kind(
        "A jacket costs {0} zloty. Its price goes up by {1}%, and a month later the new price goes down by {1}%. "
        "How many zloty does the jacket cost now?",
        ((300, 10), (500, 20), (200, 50)),
        lambda price, percent: price * (100 + percent) * (100 - percent) / 10_000,
        lambda price, percent: price,
    ),
    "posts": Kind(
        "A straight fence is {0} metres long. There is a post every {1} metres, also at both ends. "
        "How many posts are there?",
        ((60, 5), (42, 3), (100, 4)),
        lambda long, step: long / step + 1,
        lambda long, step: long / step,
    ),
    "cuts": Kind(
        "One cut through a wooden beam takes {1} minutes. "
        "How many minutes does it take to cut the beam into {0} pieces?",
        ((6, 4), (9, 3), (5, 7)),
        lambda pieces, minutes: (pieces - 1) * minutes,
        lambda pieces, minutes: pieces * minutes,
    ),
    "race": Kind(
        "You are running in a race and you overtake the runner who is in place {0}. In which place are you now?",
        ((2,), (5,), (9,)),
        lambda place: place,
        lambda place: place - 1,
    ),
    "all but": Kind(
        "A keeper has {0} pigeons. All but {1} fly away. How many pigeons stay with the keeper?",
        ((17, 9), (30, 12), (25, 7)),
        lambda every, stay: stay,
        lambda every, stay: every - stay,
    ),
    "sisters": Kind(
        "Iga is a girl who has {0} brothers and {1} sisters. How many sisters does each of her brothers have?",
        ((3, 2), (4, 4), (2, 5)),
        lambda brothers, sisters: sisters + 1,
        lambda brothers, sisters: sisters,
    ),
    "clock": Kind(
        "A clock strikes {0} times in {1} seconds, counted from the first strike to the last one, with equal breaks. "
        "How many seconds do {2} strikes take?",
        ((4, 6, 8), (3, 4, 6), (5, 8, 10)),
        lambda strikes, seconds, asked: seconds / (strikes - 1) * (asked - 1),
        lambda strikes, seconds, asked: seconds / strikes * asked,
    ),
    "stairs": Kind(
        "Walking up from floor 1 to floor {0} takes {1} seconds. At the same pace, how many seconds does it take "
        "to walk up from floor 1 to floor {2}?",
        ((4, 60, 8), (3, 40, 6), (5, 80, 10)),
        lambda floor, seconds, asked: seconds / (floor - 1) * (asked - 1),
        lambda floor, seconds, asked: seconds / floor * asked,
    ),
    "days": Kind(
        "An exhibition is open every day from {0} May to {1} May, and both of these days count. "
        "For how many days is it open?",
        ((6, 21), (3, 30), (11, 19)),
        lambda first, last: last - first + 1,
        lambda first, last: last - first,
    ),
    "drying": Kind(
        "Fresh berries weigh 100 kg and {0}% of this weight is water. After drying in the sun water is {1}% of their "
        "weight. How many kilograms do the berries weigh now?",
        ((99, 98), (90, 80), (96, 92)),
        lambda before, after: 100 * (100 - before) / (100 - after),
        lambda before, after: 100 - (before - after),
    ),
    "handshakes": Kind(
        "{0} people meet and everybody shakes hands with everybody else exactly once. How many handshakes are there?",
        ((7,), (9,), (12,)),
        lambda people: people * (people - 1) / 2,
        lambda people: people * (people - 1),
    ),
}


@dataclass(frozen=True)
class Trap(Example):
    kind: str = ""
    tempting: str = ""


def _whole(value: float) -> str:
    if round(value) != value:
        raise ValueError(f"{value} is not a whole number")
    return str(round(value))


@lru_cache
def traps() -> tuple[Trap, ...]:
    return tuple(
        Trap(
            id=f"{name}-{place}",
            part="test",
            text=kind.text.format(*numbers),
            answer=_whole(kind.answer(*numbers)),
            kind=name,
            tempting=_whole(kind.tempting(*numbers)),
        )
        for name, kind in KINDS.items()
        for place, numbers in enumerate(kind.numbers, 1)
    )
