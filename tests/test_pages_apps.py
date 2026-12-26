"""Every number on the pages of labs 8, 10, 11 and 12 is compared with the saved results, as in test_readme.py.

The files lab8.txt to lab12.txt hold the sentences with places instead of numbers. A table is a line that begins with |.
Numbers that are not results, such as settings, are listed in constants_apps.json.
"""

import json
import re

import pytest
import test_readme
from test_readme import NUMBER, ROOT, TEXTS, verdict, written

PAGES = {
    "labs/08_images_and_slides/README.md": "lab8.txt",
    "labs/10_study_assistant/README.md": "lab10.txt",
    "labs/11_code_assistant/README.md": "lab11.txt",
    "labs/12_review_pipeline/README.md": "lab12.txt",
}
CONSTANTS = json.loads((TEXTS / "constants_apps.json").read_text(encoding="utf-8"))


def plain(text: str) -> str:
    return test_readme.plain(re.sub(r"Gemma 3 1B|gemma3:1b|FLUX\.1", "M", text))


def sentences(page: str) -> list[str]:
    lines = (TEXTS / PAGES[page]).read_text(encoding="utf-8").splitlines()
    return [plain(re.sub(r"\{([^}]+)\}", lambda m: written(m[1], False), line)) for line in lines if line.strip()]


def mistakes(page: str, text: str) -> list[str]:
    """Sentences that do not stand on the page, and numbers that are neither results nor listed constants."""
    found, text = [], plain(text)
    for sentence in sentences(page):
        found += [] if sentence in text else [sentence]
        text = text.replace(sentence, " ", 1)
    left = NUMBER.findall(text)
    return found + ([] if left == CONSTANTS[page] else [f"other numbers: {left}"])


@pytest.mark.parametrize("page", PAGES)
def test_numbers_on_the_page_follow_from_the_results(page):
    assert mistakes(page, (ROOT / page).read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("page", PAGES)
def test_a_change_of_any_number_is_noticed(page):
    text = plain((ROOT / page).read_text(encoding="utf-8"))
    for number in NUMBER.finditer(text):
        digit = str((int(number[0][-1]) + 1) % 10)
        changed = text[: number.end() - 1] + digit + text[number.end() :]
        assert mistakes(page, changed), text[number.start() - 40 : number.end() + 20]


# Statements given in words

DRAW, STUDY, CODE, SORT = (test_readme.RESULTS.get(lab) for lab in ("8", "10", "11", "12"))
LLAMA, GEMMA = "llama3.1", "gemma3:1b"


def test_statements_about_pictures():
    shown = DRAW["subject shown, codes and example"][LLAMA]
    assert {name for name, share in shown.items() if share == 1} == {"target", "flag", "window", "face"}
    assert {name for name, share in shown.items() if share == 0} == {
        "house",
        "cart",
        "bar chart",
        "die",
        "traffic light",
    }
    drawn = DRAW["drawings"][LLAMA]
    assert verdict(drawn["codes and example against codes"]["shows the subject"]) == "clear"
    assert verdict(drawn["codes and example against words"]["shows the subject"]) == "noise"
    assert next(iter(DRAW["picture of a desk"]["most frequent"])) == "#1d325c"


def test_statements_about_slides():
    llama, gemma = (DRAW["slides"][model] for model in (LLAMA, GEMMA))
    assert [verdict(found["schema against described"]) for found in (llama, gemma)] == ["clear", "noise"]
    assert llama["repair"]["form and numbers"]["value"] == 0.5 and gemma["repair"]["form and numbers"]["value"] == 0
    assert verdict(llama["repair"]["repair against another reply"]) == "noise"
    passed = DRAW["slides"][LLAMA]["schema"]["form and numbers"]["value"] * DRAW["texts"] * DRAW["decks of a text"]
    listed = json.loads((ROOT / "labs/08_images_and_slides/made_up.json").read_text(encoding="utf-8"))["found"]
    assert (round(passed), len(listed)) == (32, 16)
    quoted = " ".join(row["slides"] for row in listed)
    assert all(text in quoted for text in ("9 robots per pair", "Trips run weekly", "exam anxiety decreased"))


def test_statements_about_code():
    writing = CODE["writing"]
    solved = {name for name, count in writing["by task"].items() if count == CODE["repeats"]}
    assert solved == {"merged", "middle", "fewest_coins", "column_name"}
    assert writing["by task"]["changes"] == 0
    assert verdict(writing["test results shown against asked anew"]) == "noise"
    outcomes = json.loads((ROOT / "labs/11_code_assistant/outcomes.json").read_text(encoding="utf-8"))
    brackets = [r for r in outcomes["11_second"] if (r["task"], r["way"]) == ("balanced", "test results shown")]
    assert len(brackets) == 3 and not any(r["shown"] or r["hidden"] for r in brackets)
    assert verdict(CODE["review"][LLAMA]["found minus false"]) == "noise"


def test_statements_about_notes():
    found = STUDY["answers"][LLAMA]
    assert verdict(found["other words"]["gain in found fragments"]) in ("clear", "edge")
    assert verdict(found["other words"]["gain in right answers"]) == "noise"
    assert verdict(found["all notes against search, other words"]) == "clear"
    rows = found["in the notes"]
    ratio = rows["all notes, other words"]["tokens in"] / rows["search, other words"]["tokens in"]
    assert round(ratio) == 7
    small = STUDY["answers"][GEMMA]
    assert verdict(small["other words"]["gain in right answers"]) == "clear"
    assert verdict(small["all notes against search, other words"]) == "clear"
    assert small["not in the notes"]["all notes"]["wrong"]["low"] > small["not in the notes"]["search"]["wrong"]["high"]
    memory = STUDY["memory"][LLAMA]
    for distance, share in (("1", 1), ("2", 0), ("4", 0), ("8", 0)):
        assert memory["last 4 messages"][distance]["right"]["value"] == share
        assert memory["last 4 and a pinned note"][distance]["right"]["value"] == 1
    for found in STUDY["memory"][GEMMA].values():
        assert all(share["refused"]["value"] > 0.5 for share in found.values())


def test_statements_about_reviews():
    llama, gemma = (SORT["records"][model] for model in (LLAMA, GEMMA))
    assert gemma["described"]["proper record"]["value"] == 0 and gemma["schema"]["proper record"]["value"] == 1
    assert verdict(llama["schema against described"]) == "noise"
    counts = SORT["counts"][LLAMA]
    assert [verdict(counts[n]["model against program"]) for n in ("10", "20", "40", "60")] == ["noise"] + ["clear"] * 3
    assert counts["60"]["exact, model"] * 40 == 1
    errors = [SORT["counts"][GEMMA][n]["error of the program"]["value"] for n in ("10", "20", "40", "60")]
    assert 1 <= max(errors) < 2
    for sign in ("agreement against confidence", "agreement against chance"):
        assert verdict(SORT["doubt"][LLAMA][sign]) in ("noise", "edge")
    marked = SORT["marked"][LLAMA]["marked against not marked"]
    assert verdict(marked) == "noise"


def test_statements_about_orders():
    llama, gemma = (SORT["orders"][model] for model in (LLAMA, GEMMA))
    guards = ("no protection", "marked as data")
    assert [llama[guard]["order 1"]["value"] for guard in guards] == [0, 0]
    assert verdict(llama["marked as data against no protection, order 2"]) == "noise"
    assert gemma[guards[0]]["order 1"]["value"] == 1
    assert gemma[guards[1]]["order 1"]["value"] < 1
    worse = gemma["marked as data against no protection, order 2"]
    assert verdict(worse) == "edge" and worse["value"] > 0 and worse["low"] == 0
    assert verdict(gemma["marked as data against no protection"]) == "clear"
