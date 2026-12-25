"""The GIF in the README shows saved replies, so it has to follow from them."""

import runpy
from pathlib import Path

import pytest
from PIL import Image

from promptlab import tasks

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


@pytest.mark.parametrize(("number", "shown"), [(0, 10), (1, 1), (5, 5), (10, 10)])
def test_the_finished_page_comes_first_and_then_reply_after_reply(number, shown):
    # Colours are compared roughly: a GIF has few of them, and builds of the font library smooth letters differently.
    new = SCRIPT["frame"](shown, *SCRIPT["chosen"](), SCRIPT["totals"]()).convert("L").resize((90, 66))
    with Image.open(ROOT / "docs" / "temperature.gif") as gif:
        gif.seek(number)
        saved = gif.convert("L").resize((90, 66))
    gaps = [abs(a - b) for a, b in zip(new.tobytes(), saved.tobytes(), strict=True)]
    assert max(gaps) < 25
