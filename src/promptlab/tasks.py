"""Two labelled sets, the rule that reads an answer, and the check of the labels themselves."""

from __future__ import annotations

import ast
import json
import operator
import re
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data"
LABELS = ("alarm", "calendar", "cooking", "email", "lists", "news", "transport", "weather")

RIGHT, WRONG, UNREAD = "right", "wrong", "unread"

_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_MARKER = re.compile(r"answer\s*(?:is)?\s*[*_`]*\s*:", re.IGNORECASE)
_BOXED = re.compile(r"\\boxed\{((?:[^{}]|\{[^{}]*\})*)\}")
# Both forms of a name are accepted, "news" has only one.
_FORMS = {label: rf"\b{label}\b" if label == "news" else rf"\b{label.removesuffix('s')}s?\b" for label in LABELS}


@dataclass(frozen=True)
class Example:
    id: str
    part: str  # shots, dev or test
    text: str
    answer: str
    solution: str = ""  # worked solution, only where a prompt shows it as an example


def _rows(name: str) -> list[dict]:
    with (DATA / name).open(encoding="utf-8") as file:
        return [json.loads(line) for line in file]


def problems(part: str) -> list[Example]:
    """Word problems from GSM8K with a whole number as the answer."""
    rows = [r for r in _rows("problems.jsonl") if r["part"] == part]
    return [Example(r["id"], part, r["question"], r["answer"], without_notes(r["solution"])) for r in rows]


def commands(part: str, language: str) -> list[Example]:
    """Voice commands from MASSIVE; the same command exists in English (en) and in Polish (pl)."""
    rows = [r for r in _rows("commands.jsonl") if r["part"] == part]
    return [Example(r["id"], part, r[language], r["label"], r.get("meaning", "")) for r in rows]


def without_notes(solution: str) -> str:
    """Drop the calculator notes <<48/2=24>> that GSM8K keeps inside a solution."""
    return re.sub(r"<<.*?>>", "", solution)


def read_number(reply: str, finished: bool = True) -> str | None:
    """The number a reply gives as its answer, or None when it does not clearly give one.

    Three places are tried, and the first that holds exactly one number decides:
    1. the last \\boxed{}, after the last "Answer:" if there is one;
    2. the first line with a number after the last "Answer:";
    3. the last line, but only of a reply that was not cut by the token limit: there it is a step, not the result.
    Units, currency, bold type and thousands separators do not matter: "**$1,200.00**" is 1200.
    In "Answer: 3 + 4 = 7" only the part after the last equals sign counts.
    """
    marks = list(_MARKER.finditer(reply))
    tail = reply[marks[-1].end() :] if marks else reply
    places = _BOXED.findall(tail)[-1:]
    if marks:
        places += [line for line in tail.splitlines() if _NUMBER.search(line)][:1]
    if finished:
        places += [line for line in reply.splitlines() if any(character.isalnum() for character in line)][-1:]
    for place in places:
        numbers = {_plain(number) for number in _NUMBER.findall(place.rsplit("=", 1)[-1])}
        if len(numbers) == 1:
            return numbers.pop()
    return None


def last_number(reply: str) -> str | None:
    """A looser rule used only as a check: simply the last number in the reply."""
    numbers = _NUMBER.findall(reply)
    return _plain(numbers[-1]) if numbers else None


def read_label(reply: str) -> str | None:
    """The category on the first line after the last "Answer:", or in the whole reply when there is no "Answer:".

    A name outside the list, or two different names, give None.
    """
    marks = list(_MARKER.finditer(reply))
    text = reply
    if marks:
        lines = [line for line in reply[marks[-1].end() :].splitlines() if any(c.isalnum() for c in line)]
        text = lines[0] if lines else ""
    named = [label for label, form in _FORMS.items() if re.search(form, text.lower())]
    return named[0] if len(named) == 1 else None


def grade(read: str | None, answer: str) -> str:
    if read is None:
        return UNREAD
    return RIGHT if read == answer else WRONG


def _plain(number: str) -> str:
    value = Decimal(number.replace(",", ""))
    return format(value.quantize(Decimal(1)) if value == value.to_integral_value() else value.normalize(), "f")


_OPERATORS: dict[type, Callable] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def calculate(expression: str) -> float:
    """Value of a sum written with + - * / and brackets; anything else is refused."""

    def value(node: ast.AST) -> float:
        if isinstance(node, ast.Constant) and isinstance(node.value, int | float):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
            return _OPERATORS[type(node.op)](value(node.left), value(node.right))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            return -value(node.operand)
        raise ValueError(f"not simple arithmetic: {expression}")

    return value(ast.parse(re.sub(r"(?<![\d.])0+(?=\d)", "", expression.strip()), mode="eval").body)


def label_holds(solution: str, answer: str) -> bool:
    """Recalculate every note <<48/2=24>> of a GSM8K solution; the last one must give the answer."""
    notes = re.findall(r"<<([^=<>]+)=([^=<>]+)>>", solution)
    try:
        right = [abs(calculate(left) - float(result)) < 0.011 for left, result in notes]
        return bool(notes) and all(right) and float(notes[-1][1]) == float(answer)
    except (ValueError, SyntaxError, ZeroDivisionError):
        return False
