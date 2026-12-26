"""Lab 6: several replies to one question and the answer that most of them give."""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterator, Sequence
from functools import cache
from itertools import combinations
from math import comb
from pathlib import Path

from promptlab import prompts, tasks, traps
from promptlab.gather import Request
from promptlab.models import Settings

REPLIES = 15
WARM = 0.7


def questions(name: str) -> list[tasks.Example]:
    if name == "traps":
        return list(traps.traps())
    if name == "problems":
        return tasks.problems("test")[:100]
    return tasks.commands("test", name.split()[1])[:100]


def _plan(names: Sequence[str]) -> Iterator[Request]:
    for name in names:
        kind, variant = ("commands", "direct") if name.startswith("commands") else ("problems", "steps")
        for example in questions(name):
            chat = prompts.build(kind, variant, example, [])
            for temperature, repeats in ((WARM, REPLIES), (0.0, 1)):
                for repeat in range(repeats):
                    settings = Settings(temperature=temperature, max_tokens=60 if kind == "commands" else 400)
                    key = {"set": name, "id": example.id, "temperature": temperature, "repeat": repeat}
                    yield Request(key, chat, settings)


def votes_plan(model: str, folder: Path) -> Iterator[Request]:
    return _plan(("problems", "commands pl"))


def traps_plan(model: str, folder: Path) -> Iterator[Request]:
    return _plan(("traps",))


PLANS = {"06_votes": votes_plan, "06_traps": traps_plan}


def read(row: dict) -> str | None:
    """The answer in a reply, by the same rules as in the other labs."""
    if row["set"].startswith("commands"):
        return tasks.read_label(row["text"])
    return tasks.read_number(row["text"], row["finished"])


def winners(answers: Sequence[str | None]) -> list[str]:
    """The answers with the most votes. Replies without a clear answer do not vote."""
    counts = Counter(answer for answer in answers if answer is not None)
    most = max(counts.values(), default=0)
    return [answer for answer, count in counts.items() if count == most]


def vote(answers: Sequence[str | None], wanted: str) -> float:
    """1 when `wanted` wins and 0 when it loses. In a tie the winner is drawn, so its chance is counted."""
    won = winners(answers)
    return (wanted in won) / len(won) if won else 0.0


def chance(answers: Sequence[str | None], wanted: str, voters: int) -> float:
    """Chance that `voters` replies drawn from the saved ones elect `wanted`, counted over every possible draw."""
    # Only the pattern matters, not the names, and many questions share it.
    names = {wanted: 0}
    pattern = [-1 if answer is None else names.setdefault(answer, len(names)) for answer in answers]
    return _chance(tuple(sorted(pattern)), voters)


@cache
def _chance(pattern: tuple[int, ...], voters: int) -> float:
    draws = (vote([None if x < 0 else str(x) for x in draw], "0") for draw in combinations(pattern, voters))
    return sum(draws) / comb(len(pattern), voters)


def unanimous(answers: Sequence[str | None], voters: int) -> dict[str, float]:
    """For every answer, the chance that all drawn replies give it."""
    counts = Counter(answer for answer in answers if answer is not None)
    return {answer: comb(count, voters) / comb(len(answers), voters) for answer, count in counts.items()}


def jury(right: float, voters: int) -> float:
    """Condorcet's formula: the chance that most of `voters` independent voters are right."""
    return sum(comb(voters, k) * right**k * (1 - right) ** (voters - k) for k in range(voters // 2 + 1, voters + 1))
