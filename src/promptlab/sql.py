"""Lab 7: from a question to SQL, to a result and to a sentence, and what a message from the database repairs."""

from __future__ import annotations

import re
import sqlite3
from calendar import month_name
from collections import Counter
from collections.abc import Iterator
from functools import cache, lru_cache
from itertools import permutations
from pathlib import Path
from statistics import median

from promptlab import prompts
from promptlab.gather import Request, read
from promptlab.models import Chat, Settings
from promptlab.toolshare import QUESTIONS, SCHEMA, SEEDS, Question, database

RIGHT, WRONG, REFUSED = "right", "wrong", "refused"
WARM = 0.7
REPEATS = 5
ASK = (
    "This is a SQLite database:\n\n{schema}\n\nWrite one SQL query that answers the question.\n"
    "Question: {question}\n\nReply with the query only, inside a ```sql block."
)
# Three ways to go on after an error. The first two are the control: without them any gain could come from asking twice.
ARMS = {
    "asked again": None,
    "told that it failed": "The database refused this query. Write a corrected query inside a ```sql block.",
    "shown the message": 'The database refused this query with the message: "{error}". '
    "Write a corrected query inside a ```sql block.",
}
WORDS = (
    "Question: {question}\nThe database gave this result:\n{result}\n\n"
    "Answer the question in one short sentence. Use the value from the result."
)
KNOWN = {question.id: question for question in QUESTIONS}
NUMBERS = [
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen", "twenty",
]  # fmt: skip
_BLOCK = re.compile(r"```(?:sql|sqlite)?\s*\n?(.*?)(?:```|\Z)", re.DOTALL | re.IGNORECASE)
_START = re.compile(r"\b(?:SELECT|WITH)\b", re.IGNORECASE)


def find_query(reply: str) -> str:
    """The query in the last block of code, or everything from the first SELECT when there is no block."""
    blocks = [block.strip() for block in _BLOCK.findall(reply) if block.strip()]
    if blocks:
        return blocks[-1]
    start = _START.search(reply)
    return reply[start.start() :].strip() if start else ""


def _only_reading(action: int, *_) -> int:
    allowed = (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE)
    return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY


class Median:
    """median() as in SQLite 3.51 and newer. With an older one the same query would be refused."""

    def __init__(self) -> None:
        self.values: list[float] = []

    def step(self, value: float | None) -> None:
        if value is not None:
            self.values.append(value)

    def finalize(self) -> float | None:
        return float(median(self.values)) if self.values else None


@lru_cache
def _guarded(seed: int) -> sqlite3.Connection:
    connection = database(seed)
    connection.create_aggregate("median", 1, Median)
    connection.set_authorizer(_only_reading)
    return connection


def run(query: str, seed: int = SEEDS[0], steps: int = 200) -> tuple[list[tuple] | None, str]:
    """Rows and an empty message, or None and the message of the database.

    The query comes from a model, so the connection may only read, and a query that never ends is stopped.
    """
    if not query:
        return None, "there is no query in the reply"
    connection, left = _guarded(seed), iter(range(steps))
    connection.set_progress_handler(lambda: next(left, None) is None, 100_000)
    try:
        return connection.execute(query).fetchmany(1000), ""
    except (sqlite3.Error, sqlite3.Warning, UnicodeError) as error:
        return None, str(error)
    finally:
        connection.set_progress_handler(None, 0)


def _cell(value):
    """2024 and '2024', 10 and 10.0, 14.4583 and 14.46 are the same value for a reader."""
    try:
        return round(float(value), 1)
    except (TypeError, ValueError):
        return value


def same(rows: list[tuple] | None, wanted: list[tuple]) -> bool:
    """The same rows in any order. More columns than the question asks for are accepted, more rows are not."""
    if rows is None or len(rows) != len(wanted):
        return False
    target = Counter(tuple(_cell(value) for value in row) for row in wanted)
    found = [tuple(_cell(value) for value in row) for row in rows]
    if not found or len(found[0]) > 8:
        return False
    choices = permutations(range(len(found[0])), len(wanted[0]))
    return any(Counter(tuple(row[i] for i in choice) for row in found) == target for choice in choices)


@cache
def grade(question: str, query: str) -> str:
    """Right means: the wanted rows in every database. Refused means: the first database gave a message instead."""
    if run(query)[0] is None:
        return REFUSED
    right = all(same(run(query, seed)[0], run(KNOWN[question].sql, seed)[0]) for seed in SEEDS)
    return RIGHT if right else WRONG


def right_by_luck(question: str, query: str) -> bool:
    """The first database gives the wanted rows, and another one does not."""
    return grade(question, query) == WRONG and same(run(query)[0], run(KNOWN[question].sql)[0])


# Plans


def first_chat(question: Question) -> Chat:
    return prompts.ask_plainly(ASK.format(schema=SCHEMA, question=question.text))


def sql_plan(model: str, folder: Path) -> Iterator[Request]:
    settings = Settings(temperature=WARM, max_tokens=400)
    for question in QUESTIONS:
        for repeat in range(REPEATS):
            yield Request({"id": question.id, "repeat": repeat}, first_chat(question), settings)


def refused(model: str, folder: Path) -> Iterator[tuple[dict, str]]:
    for row in read("07_sql", model, folder):
        _, error = run(find_query(row["text"]))
        if error:
            yield row, error


def repair_plan(model: str, folder: Path) -> Iterator[Request]:
    """One more attempt for every refused query, in three ways and three times each."""
    settings = Settings(temperature=WARM, max_tokens=400)
    for arm, text in ARMS.items():
        for row, error in refused(model, folder):
            chat = first_chat(KNOWN[row["id"]])
            if text:
                follow = {"role": "user", "content": text.format(error=error)}
                chat = [*chat, {"role": "assistant", "content": row["text"]}, follow]
            for attempt in range(3):
                name = {"arm": arm, "id": row["id"], "repeat": row["repeat"], "attempt": attempt, "error": error}
                yield Request(name, chat, settings)


def single() -> list[Question]:
    """Questions whose answer is one value."""
    return [q for q in QUESTIONS if len(rows := run(q.sql)[0]) == 1 and len(rows[0]) == 1]


def words_plan(model: str, folder: Path) -> Iterator[Request]:
    """The last step alone: the right result is given, and the model only has to say it."""
    settings = Settings(temperature=WARM, max_tokens=120)
    for question in single():
        text = WORDS.format(question=question.text, result=run(question.sql)[0][0][0])
        for repeat in range(REPEATS):
            yield Request({"id": question.id, "repeat": repeat}, prompts.ask_plainly(text), settings)


def says(reply: str, value) -> bool:
    """Does the sentence hold the value? A number may be rounded or written as a word, a month may have its name."""
    if isinstance(value, str) and (month := re.fullmatch(r"(\d{4})-(\d\d)", value)):
        named = rf"{month_name[int(month[2])]},? {month[1]}"
        return re.search(rf"(?<!\w)(?:{value}|{named})(?!\w)", reply, re.IGNORECASE) is not None
    if isinstance(value, str) and not value.isdigit():
        return re.search(rf"(?<!\w){re.escape(value)}(?!\w)", reply, re.IGNORECASE) is not None
    found = [number.replace(",", "") for number in re.findall(r"\d[\d,]*(?:\.\d+)?", reply)]
    found += [str(NUMBERS.index(word)) for word in re.findall(r"[a-z]+", reply.lower()) if word in NUMBERS]
    return any(round(float(value), len(number.partition(".")[2])) == float(number) for number in found)


PLANS = {"07_sql": sql_plan, "07_repair": repair_plan, "07_words": words_plan}
