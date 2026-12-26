"""Reading and checking of slides on small decks with known mistakes."""

import copy
import json
from pathlib import Path

import pytest
from pptx import Presentation

from promptlab import gather, slides

BRIEF = {"id": "x", "title": "Ten trees", "text": "We plant 12 trees at 6:30. It costs 1500 PLN."}
GOOD = [
    {"title": "Plan", "points": ["We plant 12 trees", "Start at 6:30", "It costs 1500 PLN"], "note": "Bring gloves."},
    *({"title": f"Part {name}", "points": ["a", "b", "c"], "note": "One. Two."} for name in "ABCD"),
]


def reply(deck) -> str:
    return json.dumps({"slides": deck})


def changed(place: int, **fields) -> list[dict]:
    deck = copy.deepcopy(GOOD)
    deck[place].update(fields)
    return deck


def test_a_good_deck_has_no_complaints():
    assert slides.complaints(reply(GOOD), BRIEF) == []
    assert slides.complaints(f"```json\n{reply(GOOD)}\n```", BRIEF) == []


@pytest.mark.parametrize(
    ("deck", "complaint"),
    [
        (GOOD[:4], "there are 4 slides instead of 5"),
        (changed(1, points=["a", "b"]), "slide 2 has 2 points instead of 3"),
        (changed(1, points=["a", "b", " ".join("abcdefghijk")]), "has 11 words, the limit is 10"),
        (changed(2, note="One. Two. Three."), "the note has 3 sentences"),
        (changed(0, points=["We plant trees", "Start at 6:30", "It costs 1500 PLN"]), "are missing: 12"),
        (changed(4, title="Part 4"), "do not stand in the text: 4"),
    ],
)
def test_every_kind_of_mistake_is_named(deck, complaint):
    found = slides.complaints(reply(deck), BRIEF)
    assert len(found) == 1 and complaint in found[0]


@pytest.mark.parametrize("text", ["Sure!", "[]", '{"slides": []}', '{"slides": [{"title": "a"}]}', '{"slides": [1]}'])
def test_replies_that_are_no_deck(text):
    with pytest.raises(slides.BadDeck):
        slides.read(text)


def test_numbers_are_compared_as_numbers():
    assert slides.numbers("1,500 or 1500, 12 600 and 6:30. In 2023, 4.") == {"1500", "12600", "6:30", "2023", "4"}
    assert slides.numbers("closed at 21:00") == slides.numbers("closed at 21") == {"21"}


def test_a_number_written_as_a_word_in_the_text_is_not_invented():
    brief = BRIEF | {"text": BRIEF["text"] + " Two people help until noon."}
    assert slides.invented(changed(1, points=["2 people help", "until 12:00", "c"]), brief) == []
    assert slides.invented(changed(1, points=["3 people help", "b", "c"]), brief) == ["3"]


def test_every_text_has_numbers_to_keep():
    briefs = slides.briefs()
    assert len(briefs) == 10
    assert all(6 <= len(slides.numbers(brief["text"])) <= 7 for brief in briefs.values())


def test_the_file_holds_what_the_deck_says(tmp_path):
    file = tmp_path / "deck.pptx"
    slides.build(GOOD, "Ten trees", {}, file)
    pages = list(Presentation(file).slides)
    assert len(pages) == 6
    texts = [[shape.text_frame.text for shape in page.shapes if shape.has_text_frame] for page in pages]
    assert "Ten trees" in texts[0]
    assert "We plant 12 trees\nStart at 6:30\nIt costs 1500 PLN" in texts[1]
    assert pages[1].notes_slide.notes_text_frame.text == "Bring gloves."


def test_a_repair_shows_the_deck_and_all_complaints(tmp_path):
    folder = tmp_path / "08_slides"
    folder.mkdir()
    bad = {"brief": "garden", "way": "schema", "repeat": 0, "text": reply(GOOD), "in": 1, "out": 1, "finished": True}
    good = dict(bad, brief="robots", way="described")
    (folder / "llama3.1.jsonl").write_text(json.dumps(bad) + "\n" + json.dumps(good) + "\n")
    (request,) = slides.repair_plan("llama3.1", tmp_path)
    assert request.name == {"brief": "garden", "repeat": 0}
    assert request.chat[-2]["content"] == reply(GOOD)
    assert "are missing: 3, 6, 11, 14, 47, 200, 820" in request.chat[-1]["content"]


def test_the_listed_inventions_stand_on_slides_that_passed_the_check():
    """The check compares only the form and the numbers, so these sentences went through. Found by reading."""
    folder = Path(__file__).parents[1] / "labs" / "08_images_and_slides"
    found = json.loads((folder / "made_up.json").read_text(encoding="utf-8"))["found"]
    saved = {(r["brief"], r["repeat"]): r["text"] for r in gather.read("08_slides", "llama3.1") if r["way"] == "schema"}
    briefs = slides.briefs()
    passed = {key: text for key, text in saved.items() if not slides.complaints(text, briefs[key[0]])}
    assert len(passed) == 32 and len({(row["brief"], row["repeat"]) for row in found}) == len(found) == 16
    for row in found:
        assert row["slides"] in slides.shown(slides.read(passed[row["brief"], row["repeat"]]))
        assert row["slides"].lower() not in briefs[row["brief"]]["text"].lower()


def test_the_attached_slides_hold_the_sentences_quoted_on_the_page():
    folder = Path(__file__).parents[1] / "labs" / "08_images_and_slides"
    pages = Presentation(folder / "slides.pptx").slides
    shown = "\n".join(shape.text_frame.text for page in pages for shape in page.shapes if shape.has_text_frame)
    page = " ".join((folder / "README.md").read_text(encoding="utf-8").split())
    for quote in ("Boosts confidence before exams", "Well-rested students perform better"):
        assert quote in shown and f'"{quote}"' in page
