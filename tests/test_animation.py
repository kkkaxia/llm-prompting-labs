"""The GIF in the README shows saved replies, so it has to follow from them."""

import math
import runpy
from pathlib import Path

import pytest
from PIL import Image, ImageChops, ImageColor, ImageFont, ImageSequence, ImageStat

from promptlab import evaluate, report, tasks
from promptlab import style as kz

ROOT = Path(__file__).parents[1]
SCRIPT = runpy.run_path(str(ROOT / "labs" / "01_temperature" / "animation.py"))


def test_the_question_is_the_first_one_of_the_test_part():
    question, columns = SCRIPT["chosen"]()
    assert question == tasks.problems("test")[0]
    for name, rows in columns.items():
        assert {row["temperature"] for row in rows} == {float(name)}
        assert [row["repeat"] for row in rows] == list(range(SCRIPT["REPEATS"]))


def test_last_line_is_copied_letter_for_letter():
    assert SCRIPT["last_line"]("First.\n\\[ \\boxed{144} \\]\n---\n") == "\\[ \\boxed{144} \\]"
    assert SCRIPT["last_line"]("\n") == ""


def test_saved_animation_is_short_small_and_stops_on_the_last_frame():
    with Image.open(ROOT / "docs" / "temperature.gif") as gif:
        times = []
        for number in range(gif.n_frames):
            gif.seek(number)
            times.append(gif.info["duration"])
        assert gif.size[0] == 900
    assert 8000 <= sum(times) <= 12000
    assert 800 <= times[0] <= 1200
    assert times[-1] >= 3000
    assert (ROOT / "docs" / "temperature.gif").stat().st_size < 2_000_000


# The GIF is read back: which replies stand on a frame, which numbers, and whether every area looks like a new drawing.

QUESTION, COLUMNS = SCRIPT["chosen"]()
TOTALS = SCRIPT["totals"]()
ORDER = [SCRIPT["REPEATS"], *range(1, SCRIPT["REPEATS"] + 1)]  # replies in a column, frame after frame
EDGE, TOP, ROW = SCRIPT["EDGE"], SCRIPT["TOP"], SCRIPT["ROW"]
COLUMN = (SCRIPT["WIDTH"] - 2 * EDGE - 2 * SCRIPT["GAP"]) / 3
NUMBERS = TOP + ROW * SCRIPT["REPEATS"] + 14 + 26  # top of the line with the large percentages
KINDS = {None: kz.PAPER} | SCRIPT["COLORS"]
LIMIT = 8  # grey levels out of 255, averaged over an area


def page(shown: int, results: dict | None = None, columns: dict | None = None) -> Image.Image:
    """A frame drawn now, in the few colours of the GIF."""
    picture = SCRIPT["frame"](shown, QUESTION, columns or COLUMNS, results or TOTALS)
    return picture.quantize(palette=SCRIPT["palette"](), dither=Image.Dither.NONE).convert("RGB")


@pytest.fixture(scope="module")
def saved() -> list[Image.Image]:
    with Image.open(ROOT / "docs" / "temperature.gif") as gif:
        return [picture.convert("RGB") for picture in ImageSequence.Iterator(gif)]


@pytest.fixture(scope="module")
def pages() -> dict[int, Image.Image]:
    """New drawings with 0 to 10 replies in a column."""
    return {shown: page(shown) for shown in range(SCRIPT["REPEATS"] + 1)}


@pytest.fixture(scope="module")
def digits() -> list[Image.Image]:
    """The line with percentages drawn for every value from 0 to 100."""
    drawn = []
    for value in range(101):
        same = {"same answer": value / 100, "right": {"value": value / 100}}
        drawn.append(page(0, dict.fromkeys(SCRIPT["TEMPERATURES"], same)))
    return drawn


def distance(first: Image.Image, second: Image.Image, box: tuple[int, int, int, int]) -> float:
    gap = ImageChops.difference(first.crop(box).convert("L"), second.crop(box).convert("L"))
    return ImageStat.Stat(gap).mean[0]


def marks(picture: Image.Image) -> list[list[str | None]]:
    """The colour of the bar beside every reply, as a grade. None stands for a reply that is not there yet."""

    def grade(x: int, y: int) -> str | None:
        found = picture.getpixel((x, y))
        return min(KINDS, key=lambda k: math.dist(ImageColor.getrgb(KINDS[k]), found))

    left = [round(EDGE + i * (COLUMN + SCRIPT["GAP"])) + 1 for i in range(3)]
    return [[grade(x, TOP + ROW * row + ROW // 2) for row in range(SCRIPT["REPEATS"])] for x in left]


def boxes() -> list[tuple[int, int, int, int]]:
    """Places of the six percentages."""
    lefts = [EDGE + i * (COLUMN + SCRIPT["GAP"]) + half * COLUMN / 2 for i in range(3) for half in (0, 1)]
    return [(int(x), NUMBERS, int(x) + 70, NUMBERS + 26) for x in lefts]


def percentages(picture: Image.Image, digits: list[Image.Image]) -> list[int]:
    return [min(range(101), key=lambda value: distance(picture, digits[value], box)) for box in boxes()]


def expected(results: dict) -> list[int]:
    kinds = [results[name] for name in SCRIPT["TEMPERATURES"]]
    return [int(report.whole(value)) for kind in kinds for value in (kind["same answer"], kind["right"]["value"])]


def farthest(first: Image.Image, second: Image.Image) -> float:
    """The largest distance over the areas of the page: the question, every reply, every percentage."""
    lefts = [int(EDGE + i * (COLUMN + SCRIPT["GAP"])) for i in range(3)]
    replies = [(x, TOP + ROW * i, int(x + COLUMN), TOP + ROW * i + 38) for x in lefts for i in range(SCRIPT["REPEATS"])]
    question = (EDGE, 20, SCRIPT["WIDTH"] - EDGE, 96)
    return max(distance(first, second, box) for box in [question, *replies, *boxes()])


def test_letters_are_placed_the_same_way_on_every_computer():
    assert SCRIPT["font"]("Archivo-Regular", 15).layout_engine == ImageFont.Layout.BASIC


def test_the_finished_page_comes_first_and_then_reply_after_reply(saved):
    grades = [[evaluate.grade(row) for row in COLUMNS[name]] for name in SCRIPT["TEMPERATURES"]]
    assert len(saved) == len(ORDER)
    for shown, picture in zip(ORDER, saved, strict=True):
        assert marks(picture) == [column[:shown] + [None] * (SCRIPT["REPEATS"] - shown) for column in grades]


def test_percentages_on_every_frame_are_the_saved_ones(saved, digits):
    for picture in saved:
        assert percentages(picture, digits) == expected(TOTALS)


def test_every_area_looks_like_a_new_drawing(saved, pages):
    assert max(farthest(pages[shown], picture) for shown, picture in zip(ORDER, saved, strict=True)) < LIMIT


def test_a_frame_with_one_reply_more_or_less_is_noticed(saved, pages):
    for shown, picture in zip(ORDER, saved, strict=True):
        for other in {shown - 1, shown + 1} & pages.keys():
            assert marks(pages[other]) != marks(picture)
            assert farthest(pages[other], picture) > LIMIT


def test_another_reply_is_noticed(saved):
    """The replies of a column in reversed order: other texts in the same places."""
    for name in ("0.7", "1.5"):
        assert farthest(page(10, columns=COLUMNS | {name: COLUMNS[name][::-1]}), saved[-1]) > LIMIT


def test_percentages_one_point_away_are_read_as_other_numbers(digits):
    for step in (-0.01, 0.01):
        old = {
            name: {"same answer": kind["same answer"] + step, "right": {"value": kind["right"]["value"] + step}}
            for name, kind in TOTALS.items()
            if name in SCRIPT["TEMPERATURES"] and min(kind["same answer"], kind["right"]["value"]) + step >= 0
        }
        now = TOTALS | old
        assert percentages(page(10, now), digits) == expected(now) != expected(TOTALS)
