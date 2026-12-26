"""Slides from a short text: the model writes JSON, a program checks it and builds the PPTX file.

Every number in a source text is known, so it can be counted how many of them reach the slides and how many numbers
on the slides come from nowhere.
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from promptlab import gather, texts
from promptlab.gather import Request
from promptlab.models import Chat, Settings
from promptlab.tasks import DATA

SLIDES, POINTS, WORDS = 5, 3, 10
REPEATS = 4
WAYS = ("described", "schema")
_NUMBER = re.compile(r"\d+(?:[:.,]\d+)*")

SCHEMA = {
    "type": "object",
    "properties": {
        "slides": {
            "type": "array",
            "minItems": SLIDES,
            "maxItems": SLIDES,
            "items": {
                "type": "object",
                "properties": {
                    "title": {"type": "string"},
                    "points": {
                        "type": "array",
                        "minItems": POINTS,
                        "maxItems": POINTS,
                        "items": {"type": "string"},
                    },
                    "note": {"type": "string"},
                },
                "required": ["title", "points", "note"],
            },
        }
    },
    "required": ["slides"],
}

RULES = (
    "Turn the text into slides. Reply with JSON only, in this form: "
    '{"slides": [{"title": "...", "points": ["...", "...", "..."], "note": "..."}]}. '
    f"Make exactly {SLIDES} slides. Every slide has exactly {POINTS} points of at most {WORDS} words. "
    "The note says in one or two sentences what the speaker adds. "
    "Use only facts from the text and keep every number that stands in it, written in digits."
)


class BadDeck(ValueError):
    """The reply cannot be turned into slides at all."""


def briefs() -> dict[str, dict]:
    return {row["id"]: row for row in json.loads((DATA / "briefs.json").read_text(encoding="utf-8"))}


def chat(brief: dict) -> Chat:
    user = f"Title: {brief['title']}\n\n{brief['text']}"
    return [{"role": "system", "content": RULES}, {"role": "user", "content": user}]


def settings(way: str) -> Settings:
    schema = json.dumps(SCHEMA) if way == "schema" else ""
    return Settings(temperature=0.7, max_tokens=1200, schema=schema, context=4096)


def plan(model: str, folder: Path) -> Iterable[Request]:
    for repeat in range(REPEATS):
        for way in WAYS:
            for name, brief in briefs().items():
                yield Request({"brief": name, "way": way, "repeat": repeat}, chat(brief), settings(way))


def repair_plan(model: str, folder: Path) -> Iterable[Request]:
    """One more request for every deck that broke a rule, with the list of what is wrong.

    Only replies with the schema are repaired. A deck with the right form and numbers is not asked about again.
    """
    known = briefs()
    for row in gather.read("08_slides", model, folder):
        if row["way"] != "schema":
            continue
        wrong = complaints(row["text"], known[row["brief"]])
        if wrong:
            asked = [
                *chat(known[row["brief"]]),
                {"role": "assistant", "content": row["text"]},
                {"role": "user", "content": repair_request(wrong)},
            ]
            yield Request({"brief": row["brief"], "repeat": row["repeat"]}, asked, settings("schema"))


def repair_request(wrong: list[str]) -> str:
    listed = "\n".join(f"- {line}" for line in wrong)
    return f"A program checked the slides and found:\n{listed}\nCorrect only this and send all slides again as JSON."


def read(reply: str) -> list[dict]:
    """The slides of a reply. A code fence around the JSON is accepted, anything else around it is not."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", reply.strip())
    try:
        deck = json.loads(text)["slides"]
        slides = [
            {
                "title": _text(slide["title"]),
                "points": [_text(point) for point in slide["points"]],
                "note": _text(slide["note"]),
            }
            for slide in deck
        ]
    except (json.JSONDecodeError, KeyError, TypeError) as error:
        raise BadDeck(f"not the asked JSON: {type(error).__name__}") from error
    if not slides:
        raise BadDeck("no slides")
    return slides


def _text(value) -> str:
    if not isinstance(value, str):
        raise TypeError("text expected")
    return value


def numbers(text: str) -> set[str]:
    """Numbers written in digits. 12,600 and 12600 are one number, and so are 21:00 and 21. 6:30 stays as it is."""
    text = re.sub(r"(?<=\d)[, ](?=\d{3}\b)", "", text)
    return set(_NUMBER.findall(re.sub(r"(?<=\d):00\b", "", text)))


WORDS_FOR = {
    "one": 1, "once": 1, "two": 2, "twice": 2, "pair": 2, "pairs": 2, "three": 3, "four": 4, "five": 5, "six": 6,
    "seven": 7, "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "noon": 12,
}  # fmt: skip


def in_words(text: str) -> set[str]:
    """Numbers written as words. "Two students help" may stand on a slide as "2 students"."""
    return {str(WORDS_FOR[word]) for word in re.findall(r"[a-z]+", text.lower()) if word in WORDS_FOR}


def shown(slides: list[dict]) -> str:
    """What the audience sees and hears: titles, points and notes."""
    return "\n".join(line for slide in slides for line in (slide["title"], *slide["points"], slide["note"]))


def _size(number: str) -> tuple[float, str]:
    return float(re.sub(r"[:,]", ".", number).split(".")[0]), number


def missing(slides: list[dict], brief: dict) -> list[str]:
    return sorted(numbers(brief["text"]) - numbers(shown(slides)), key=_size)


def invented(slides: list[dict], brief: dict) -> list[str]:
    """Numbers on the slides that stand neither in the text nor in its title."""
    source = brief["title"] + " " + brief["text"]
    return sorted(numbers(shown(slides)) - numbers(source) - in_words(source), key=_size)


def form_errors(slides: list[dict]) -> list[str]:
    """Broken rules about the number of slides and points and about their length."""
    wrong = [] if len(slides) == SLIDES else [f"there are {len(slides)} slides instead of {SLIDES}"]
    for place, slide in enumerate(slides, 1):
        if len(slide["points"]) != POINTS:
            wrong.append(f"slide {place} has {len(slide['points'])} points instead of {POINTS}")
        for point in slide["points"]:
            if len(point.split()) > WORDS:
                wrong.append(f'slide {place}: the point "{point}" has {len(point.split())} words, the limit is {WORDS}')
        if not 1 <= texts.sentences(slide["note"]) <= 2:
            wrong.append(f"slide {place}: the note has {texts.sentences(slide['note'])} sentences instead of 1 or 2")
    return wrong


def complaints(reply: str, brief: dict) -> list[str]:
    """Everything that is wrong with a reply, in words that can be sent back to the model."""
    try:
        slides = read(reply)
    except BadDeck as error:
        return [str(error)]
    wrong = form_errors(slides)
    if lost := missing(slides, brief):
        wrong.append("these numbers from the text are missing: " + ", ".join(lost))
    if extra := invented(slides, brief):
        wrong.append("these numbers do not stand in the text: " + ", ".join(extra))
    return wrong


def build(slides: list[dict], title: str, pictures: dict[int, Path], file: Path) -> None:
    """Write a PPTX file: one slide for the title and one for every slide of the deck.

    `pictures` gives a picture to some of the slides, counted from 1.
    """
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt

    navy, cream, orange = (RGBColor.from_string(code) for code in ("1F3A5F", "FFF6E5", "F28C28"))
    deck = Presentation()
    deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)

    def page():
        slide = deck.slides.add_slide(deck.slide_layouts[6])
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = cream
        bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.35), deck.slide_height)
        bar.fill.solid()
        bar.fill.fore_color.rgb = orange
        bar.line.fill.background()
        return slide

    def write(slide, lines, left, top, width, height, size, bold=False, space=0):
        frame = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height)).text_frame
        frame.word_wrap = True
        for i, line in enumerate(lines):
            paragraph = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            paragraph.space_after = Pt(space)
            run = paragraph.add_run()
            run.text = line
            run.font.size, run.font.bold, run.font.name = Pt(size), bold, "Arial"
            run.font.color.rgb = navy

    write(page(), [title], 1.0, 2.8, 11, 2, 48, bold=True)
    for place, content in enumerate(slides, 1):
        slide = page()
        wide = 6.9 if place in pictures else 11.2
        write(slide, [content["title"]], 1.0, 0.6, 11.2, 1.2, 36, bold=True)
        write(slide, content["points"], 1.0, 2.2, wide, 4.5, 26, space=18)
        if place in pictures:
            slide.shapes.add_picture(str(pictures[place]), Inches(8.5), Inches(2.2), height=Inches(4))
        slide.notes_slide.notes_text_frame.text = content["note"]
    file.parent.mkdir(parents=True, exist_ok=True)
    deck.save(file)
