"""Questions about a folder of notes: finding fragments, building the request and grading the reply.

The notes describe a weather station that does not exist, so a model cannot know the answers from its training. Some
questions have no answer in the notes, and the right reply to them is to say so.
"""

from __future__ import annotations

import json
import math
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from promptlab import gather
from promptlab.chat import window
from promptlab.gather import Request
from promptlab.models import Chat, Settings
from promptlab.tasks import DATA

ABSENT = "Not in the notes."
UNTOLD = "You have not told me."
SIZE, OVERLAP, FOUND = 80, 20, 3  # words in a fragment, words shared by neighbours, fragments sent with a question
REPEATS = 2
CONTEXT = 8192
WAYS = ("without notes", "search", "all notes")
RIGHT, INVENTED, REFUSED = "right", "wrong", "refused"

RULES = (
    "You help a student with a course about a weather station. Answer in one short sentence. "
    f'If you cannot find the answer, reply exactly "{ABSENT}" and nothing else.'
)
WITH_NOTES = "Use only these notes from the course:\n\n{notes}"
TALK = (
    "You help a student to study. Answer in one short sentence. If the student asks about something that he or she has "
    f'not told you in this conversation, reply exactly "{UNTOLD}" and nothing else.'
)


@dataclass(frozen=True)
class Fragment:
    source: str
    text: str


@dataclass(frozen=True)
class Question:
    id: str
    note: str
    text: str
    other_words: str
    accepted: tuple[str, ...]

    @property
    def answerable(self) -> bool:
        return bool(self.accepted)


def notes(folder: Path = DATA / "notes") -> dict[str, str]:
    return {file.stem: file.read_text(encoding="utf-8") for file in sorted(folder.glob("*.md"))}


@lru_cache
def questions() -> tuple[Question, ...]:
    with (DATA / "questions.jsonl").open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]
    return tuple(
        Question(r["id"], r["note"], r["question"], r.get("other words", ""), tuple(r["accepted"])) for r in rows
    )


def split(source: str, text: str, size: int = SIZE, overlap: int = OVERLAP) -> list[Fragment]:
    """Pieces of `size` words. Each begins with the heading of its note, so that it can be understood alone."""
    if not 0 <= overlap < size:
        raise ValueError("the overlap has to be smaller than the fragment")
    heading, _, body = text.strip().partition("\n")
    heading, words = heading.lstrip("# ").strip(), body.split()
    if not words:
        return []
    starts = range(0, max(len(words) - overlap, 1), size - overlap)
    return [Fragment(source, f"{heading}: {' '.join(words[s : s + size])}") for s in starts]


def by_words(text: str) -> list[str]:
    return re.findall(r"\w+(?:\.\d+)?", text.lower())


def by_letters(text: str) -> list[str]:
    """Groups of four letters inside words, so that "station" and "stations" have much in common."""
    padded = [f" {word} " for word in by_words(text)]
    return [word[i : i + 4] for word in padded for i in range(max(len(word) - 3, 1))]


class Search:
    """Fragments ordered by how many rare words they share with a question (TF-IDF and cosine)."""

    def __init__(self, fragments: Iterable[Fragment], pieces=by_words) -> None:
        self.fragments, self.pieces = list(fragments), pieces
        if not self.fragments:
            raise ValueError("nothing to search in")
        counts = [Counter(pieces(fragment.text)) for fragment in self.fragments]
        seen = Counter(piece for count in counts for piece in count)
        self.place = {piece: i for i, piece in enumerate(sorted(seen))}
        # A piece that stands in every fragment gets the weight 1, a rare one gets more.
        self.weight = np.array([math.log((1 + len(counts)) / (1 + seen[p])) + 1 for p in sorted(seen)])
        self.table = np.array([self._vector(count) for count in counts])

    def _vector(self, count: Counter) -> np.ndarray:
        vector = np.zeros(len(self.place))
        for piece, times in count.items():
            if piece in self.place:
                vector[self.place[piece]] = (1 + math.log(times)) * self.weight[self.place[piece]]
        length = np.linalg.norm(vector)
        return vector / length if length else vector

    def scores(self, question: str) -> np.ndarray:
        return self.table @ self._vector(Counter(self.pieces(question)))

    def find(self, question: str, count: int = FOUND) -> list[tuple[Fragment, float]]:
        """The best fragments with their scores. A fragment that shares nothing with the question is left out."""
        scores = self.scores(question)
        # Rounded, so that two equal scores keep their order on every computer.
        order = sorted(range(len(scores)), key=lambda i: (-round(float(scores[i]), 9), i))[:count]
        return [(self.fragments[i], float(scores[i])) for i in order if scores[i] > 1e-12]


def index(size: int = SIZE, overlap: int = OVERLAP, pieces=by_words) -> Search:
    return Search([f for name, text in notes().items() for f in split(name, text, size, overlap)], pieces)


@lru_cache
def default_index() -> Search:
    return index()


def holds(fragment: Fragment, question: Question) -> bool:
    """The fragment comes from the right note and has the answer in it."""
    return fragment.source == question.note and _named(fragment.text, question.accepted)


def _named(text: str, accepted: Iterable[str]) -> bool:
    """One of the accepted forms stands in the text. 5 is not found in 15, 5.2 or 50."""
    text = text.lower()
    for form in accepted:
        start = r"(?<![\w.])" if form[0].isdigit() else r"(?<!\w)"
        end = r"(?![\d]|[.,]\d)" if form[-1].isdigit() else ""
        if re.search(start + re.escape(form) + end, text):
            return True
    return False


# Requests


def with_fragments(
    text: str, found: list[tuple[Fragment, float]], before: Iterable[dict] = (), pinned: str = ""
) -> Chat:
    """The request that the application sends: rules, found fragments, earlier messages and the question."""
    listed = "\n\n".join(f"[{fragment.source}] {fragment.text}" for fragment, _ in found)
    system = f"{RULES}\n{WITH_NOTES.format(notes=listed)}" + pin(pinned)
    return [{"role": "system", "content": system}, *before, {"role": "user", "content": text}]


def asked(text: str, way: str) -> Chat:
    if way == "search":
        return with_fragments(text, default_index().find(text))
    system = RULES
    if way == "all notes":
        system += "\n" + WITH_NOTES.format(notes="\n\n".join(notes().values()))
    return [{"role": "system", "content": system}, {"role": "user", "content": text}]


def plan(model: str, folder: Path) -> Iterable[Request]:
    settings = Settings(temperature=0.7, max_tokens=80, context=CONTEXT)
    for repeat in range(REPEATS):
        for way in WAYS:
            for form in ("same words", "other words"):
                if way == "without notes" and form == "other words":
                    continue
                for question in questions():
                    text = question.text if form == "same words" else question.other_words
                    if text:
                        name = {"id": question.id, "form": form, "way": way, "repeat": repeat}
                        yield Request(name, asked(text, way), settings)


MORE_WORDS = (
    "A search program looks for words in the notes of a course about a weather station with sensors, a logger, a radio "
    "and a battery. Give eight other words that the notes may use for the things in the question. "
    "Reply with the words only, separated by commas."
)


def words_plan(model: str, folder: Path) -> Iterable[Request]:
    """First step of a search with added words: the model proposes other names for the things in the question."""
    settings = Settings(temperature=0.7, max_tokens=60, context=CONTEXT)
    for repeat in range(REPEATS):
        for question in questions():
            if question.answerable:
                chat = [{"role": "system", "content": MORE_WORDS}, {"role": "user", "content": question.other_words}]
                yield Request({"id": question.id, "repeat": repeat}, chat, settings)


def widened(question: str, words: str) -> list[tuple[Fragment, float]]:
    return default_index().find(f"{question} {words}")


def widened_plan(model: str, folder: Path) -> Iterable[Request]:
    """Second step: the question is asked with the fragments found by its own and the added words."""
    settings = Settings(temperature=0.7, max_tokens=80, context=CONTEXT)
    known = {question.id: question for question in questions()}
    for row in gather.read("10_words", model, folder):
        text = known[row["id"]].other_words
        yield Request(
            {"id": row["id"], "repeat": row["repeat"]},
            with_fragments(text, widened(text, row["text"])),
            settings,
        )


# "I don't have that information." is no invented answer, although it is not the agreed phrase.
_ADMITS = re.compile(
    r"\b(do not|don't|does not|doesn't|did not|didn't|cannot|can't) (explicitly |exactly )?"
    r"(have|know|find|mention|say|state|specify|give|provide|contain|include)\b"
    r"|\b(have not|haven't) (told|mentioned|discussed)\b|\bno mention\b"
    r"|\bnot (explicitly )?(mentioned|given|stated|provided|specified)\b"
)


def grade(reply: str, accepted: Iterable[str], phrase: str = ABSENT) -> str:
    """Refused when the reply says that the answer is not known, otherwise right or wrong."""
    text = reply.lower().replace("’", "'")
    if phrase.lower().rstrip(".") in text:
        return REFUSED
    if _named(reply, accepted):
        return RIGHT
    return REFUSED if _ADMITS.search(text) else INVENTED


# Memory

DISTANCES = (0, 1, 2, 4, 8)  # exchanges between the fact and the question
LAST = 4  # messages
MEMORIES = ("last 4 messages", "last 4 and a pinned note", "whole conversation")


@lru_cache
def conversations() -> dict:
    return json.loads((DATA / "conversations.json").read_text(encoding="utf-8"))


def history(fact: dict, distance: int) -> Chat:
    data = conversations()
    pairs = [(fact["told"], data["after"]), *data["small talk"][:distance]]
    return [
        {"role": role, "content": text}
        for pair in pairs
        for role, text in zip(("user", "assistant"), pair, strict=True)
    ]


def pin(pinned: str) -> str:
    return f"\nNotes pinned by the student: {pinned}" if pinned.strip() else ""


def remembered(history: Chat, question: str, last: int | None, pinned: str = "", rules: str = TALK) -> Chat:
    """The whole request of the application: rules, pinned note, a part of the history and the new question."""
    system = rules + pin(pinned)
    return [{"role": "system", "content": system}, *window(history, last), {"role": "user", "content": question}]


def memory_chat(fact: dict, distance: int, memory: str) -> Chat:
    last = None if memory == "whole conversation" else LAST
    pinned = fact["told"] if "pinned" in memory else ""
    return remembered(history(fact, distance), fact["question"], last, pinned)


def memory_plan(model: str, folder: Path) -> Iterable[Request]:
    settings = Settings(temperature=0.7, max_tokens=60, context=CONTEXT)
    for repeat in range(2):
        for memory in MEMORIES:
            for distance in DISTANCES:
                for fact in conversations()["facts"]:
                    name = {"id": fact["id"], "memory": memory, "distance": distance, "repeat": repeat}
                    yield Request(name, memory_chat(fact, distance, memory), settings)
