"""Labs 8, 10, 11 and 12: the saved numbers follow from the saved replies and the code."""

import importlib.util
import runpy

import pytest
from test_results import LABS, flat, same

from promptlab import report

NAMES = ["08_images_and_slides", "10_study_assistant", "11_code_assistant", "12_review_pipeline"]


@pytest.mark.parametrize("lab", NAMES)
def test_running_a_lab_again_gives_the_saved_numbers(lab, tmp_path):
    (tmp_path / "run.py").write_bytes((LABS / lab / "run.py").read_bytes())
    runpy.run_path(str(tmp_path / "run.py"), run_name="__main__")
    assert (tmp_path / "figure.png").stat().st_size > 10_000
    saved, found = flat(report.load(LABS / lab)), flat(report.load(tmp_path))
    assert saved.keys() == found.keys()
    assert {name: (saved[name], found[name]) for name in saved if not same(saved[name], found[name])} == {}


def test_the_written_functions_fail_the_same_tests_again():
    """Every function was read before it came into this repository. Each one runs in its own process with limits."""
    place = LABS / "11_code_assistant" / "check.py"
    spec = importlib.util.spec_from_file_location("check", place)
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    assert check.outcomes() == report.json.loads(check.FILE.read_text(encoding="utf-8"))
