"""The saved numbers of every lab must follow from the saved answers and the code."""

import runpy
from pathlib import Path

import pytest

from promptlab import report

LABS = Path(__file__).parents[1] / "labs"
NAMES = [
    "01_temperature",
    "02_models",
    "03_tokens",
    "04_prompts",
    "05_sampling",
    "06_voting",
    "07_text_to_sql",
    "09_prompt_optimizer",
]


@pytest.mark.parametrize("lab", NAMES)
def test_running_a_lab_again_gives_the_saved_numbers(lab, tmp_path):
    for file in [LABS / lab / "run.py", *(LABS / lab).glob("*.csv")]:
        (tmp_path / file.name).write_bytes(file.read_bytes())
    runpy.run_path(str(tmp_path / "run.py"), run_name="__main__")
    assert (tmp_path / "figure.png").stat().st_size > 10_000
    saved, found = flat(report.load(LABS / lab)), flat(report.load(tmp_path))
    assert saved.keys() == found.keys()
    assert {name: (saved[name], found[name]) for name in saved if not same(saved[name], found[name])} == {}


@pytest.mark.parametrize("lab", NAMES)
def test_the_comparison_notices_every_changed_number(lab):
    for name, value in flat(report.load(LABS / lab)).items():
        if not isinstance(value, bool | str):
            assert not same(value, value + (1 if isinstance(value, int) else 0.001)), name


def same(saved, found) -> bool:
    """Counts must be equal. Decimals are saved with four places, so the last one may differ."""
    if type(saved) is not type(found):
        return False
    if isinstance(saved, float):
        return found == pytest.approx(saved, rel=0, abs=0.0002)
    return saved == found


def flat(value, name="") -> dict:
    if isinstance(value, dict):
        return {k: v for key, item in value.items() for k, v in flat(item, f"{name}/{key}").items()}
    if isinstance(value, list):
        return {k: v for i, item in enumerate(value) for k, v in flat(item, f"{name}/{i}").items()}
    return {name: value}
