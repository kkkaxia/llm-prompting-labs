"""Sentences and tables with numbers in both README files and on the lab pages are rebuilt from the saved results."""

import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from promptlab import prompts, report

ROOT = Path(__file__).parents[1]
HEAT, MODELS, TOKENS, WAYS = (report.load(path.parent) for path in sorted((ROOT / "labs").glob("*/results.json")))
SMALL, LARGE, BIELIK, LLAMA = "qwen-0.5b", "qwen-1.5b", "bielik-1.5b", "llama3.1"
CUT = "1.5, Ollama limits"
SETS = ("problems", "commands en", "commands pl")


def text_of(name: str) -> str:
    return re.sub(r"\s+", " ", (ROOT / name).read_text(encoding="utf-8"))


def percent(value: float, digits: int = 0) -> str:
    """0.5605 is 56.1%, although 0.5605 * 100 is a little below 56.05 in the computer."""
    return f"{(Decimal(str(value)) * 100).quantize(Decimal(10) ** -digits, ROUND_HALF_UP)}%"


def points(value: float) -> str:
    return percent(value).removesuffix("%")


def polish(number: str) -> str:
    return number.translate(str.maketrans({".": ",", ",": " "})).replace(" of ", " z ")


def span(found: dict, sign: int = 1) -> str:
    """A 95% interval in points, the smaller number first."""
    return " to ".join(points(sign * found[end]) for end in (("low", "high") if sign > 0 else ("high", "low")))


def main_numbers() -> dict[str, str]:
    """Everything that is quoted in the README files, in the English notation."""
    ways, big = WAYS["results"][SMALL], WAYS["results"][LARGE]
    kinds, large, sizes = HEAT["results"][SMALL], HEAT["results"][LARGE], MODELS["accuracy"]
    zero, load, pair = HEAT["temperature 0"], MODELS["llama3.1 through Ollama"], TOKENS["coursework pair"]
    assert HEAT["repeats"][SMALL] == 10
    assert not any(kinds[kind]["0.7 against 0"]["within noise"] for kind in SETS[:2])
    assert all(large[kind]["0.7 against 0"]["within noise"] for kind in SETS[:2])
    assert large["commands en"]["1.5 against 0"]["within noise"]
    assert not large["problems"]["1.5 against 0"]["within noise"]
    assert zero["asked again"] == {"same text": 100, "same answer": 100, "right": zero["right"]}
    assert all(gap["within noise"] for name in SETS[1:] for gap in against(big[name]))
    assert not any(gap["within noise"] for model in (ways, big) for gap in against(model["problems"])[1:])
    bills = [model["problems"][way]["USD for 1000 right answers"] for model in (ways, big) for way in WAYS_COMPARED]
    assert abs(bills[2] - bills[3]) < 0.02
    questions = (
        ways["problems"]["steps"]["USD for 1000 questions"],
        ways["problems"]["direct"]["USD for 1000 questions"],
    )
    assert round(questions[0] / questions[1]) == 4
    heat = {f"{what.split()[0]}{t.replace('.', '')}": percent(value["value"] if what == "right" else value)
            for t in ("0", "0.7", "1.5") for what in ("same answer", "right")
            for value in [kinds["problems"][t][what]]}  # fmt: skip
    return heat | {
        "direct": percent(ways["problems"]["direct"]["right"]["value"]),
        "steps": percent(ways["problems"]["steps"]["right"]["value"]),
        "big_direct": percent(big["problems"]["direct"]["right"]["value"]),
        "big_steps": percent(big["problems"]["steps"]["right"]["value"]),
        "en": percent(ways["commands en"]["direct"]["right"]["value"]),
        "en_examples": percent(ways["commands en"]["examples"]["right"]["value"]),
        "pl": percent(ways["commands pl"]["direct"]["right"]["value"]),
        "pl_examples": percent(ways["commands pl"]["examples"]["right"]["value"]),
        "big_en": percent(big["commands en"]["direct"]["right"]["value"]),
        "big_pl": percent(big["commands pl"]["direct"]["right"]["value"]),
        "asked": str(WAYS["questions of each kind"][SMALL]),
        "big_asked": str(WAYS["questions of each kind"][LARGE]),
        "bill_steps": f"{bills[1]:.2f}",
        "bill_direct": f"{bills[0]:.2f}",
        "big0": percent(large["problems"]["0"]["right"]["value"]),
        "big07": percent(large["problems"]["0.7"]["right"]["value"]),
        "big15": percent(large["problems"]["1.5"]["right"]["value"]),
        "big_word_cold": percent(large["commands en"]["0"]["right"]["value"]),
        "big_word_hot": percent(large["commands en"]["1.5"]["right"]["value"]),
        "cut": percent(kinds["problems"][CUT]["right"]["value"]),
        "problems": str(HEAT["questions"]["problems"]),
        "all_questions": str(sum(HEAT["questions"].values())),
        "moved_low": str(100 - zero["asked one by one"]["same text"]),
        "moved_high": str(100 - zero["on the processor"]["same text"]),
        "bielik_problems": percent(sizes[BIELIK]["problems"]["value"]),
        "qwen_problems": percent(sizes[LARGE]["problems"]["value"]),
        "bielik_en": percent(sizes[BIELIK]["commands en"]["value"]),
        "qwen_en": percent(sizes[LARGE]["commands en"]["value"]),
        "bielik_kept": percent(MODELS["3-4 sentences"][BIELIK]["pl"]["value"]),
        "qwen_kept": percent(MODELS["3-4 sentences"][LARGE]["pl"]["value"]),
        "loading": f"{load['of that loading']:.1f}",
        "cold_reply": f"{load['seconds, model not loaded']:.1f}",
        "gpt2": f"{TOKENS['ratio']['GPT-2']['news']['value']:.2f}",
        "oss": f"{TOKENS['ratio']['gpt-oss']['news']['value']:.2f}",
        "bielik": f"{TOKENS['ratio']['Bielik v3']['news']['value']:.2f}",
        "pairs": str(TOKENS["pairs"]["news"]),
        "requests": f"{pair['ratio of requests']:.2f}",
        "texts": f"{pair['ratio of texts']:.2f}",
    }


WAYS_COMPARED = ("direct", "steps")


def against(ways: dict) -> list[dict]:
    return [ways[variant]["against direct"] for variant in prompts.VARIANTS[1:]]


# Sentences from the README files with names in place of numbers, one in a line.
ENGLISH, POLISH = ((ROOT / "tests" / f"readme_{language}.txt").read_text(encoding="utf-8") for language in ("en", "pl"))


def missing(sentences: str, numbers: dict[str, str], page: str) -> list[str]:
    text = text_of(page)
    expected = [sentence.format(**numbers) for sentence in sentences.splitlines()]
    return [sentence for sentence in expected if sentence not in text]


def test_the_english_readme_quotes_the_saved_numbers():
    assert missing(ENGLISH, main_numbers(), "README.md") == []


def test_the_polish_readme_quotes_the_saved_numbers():
    assert missing(POLISH, {name: polish(value) for name, value in main_numbers().items()}, "README.pl.md") == []


@pytest.mark.parametrize("page", ["README.md", "README.pl.md"])
def test_a_changed_number_would_be_noticed(page):
    sentences, numbers = (ENGLISH, main_numbers()) if page == "README.md" else (POLISH, main_numbers())
    if page != "README.md":
        numbers = {name: polish(value) for name, value in numbers.items()}
    for name in numbers:
        assert missing(sentences, numbers | {name: "77.7"}, page), name


# Tables on the lab pages


def cells(page: str) -> list[list[str]]:
    """Every table row of a page as a list of cells, without bold type."""
    lines = (ROOT / page).read_text(encoding="utf-8").replace("**", "").splitlines()
    return [[cell.strip() for cell in line.strip("| ").split("|")] for line in lines if line.startswith("|")]


def heat_rows(model: str) -> list[list[str]]:
    rows = []
    for name in [name for name in ("0", "0.3", "0.7", "1", "1.5", CUT) if name in HEAT["results"][model]["open"]]:
        kinds = [HEAT["results"][model][kind][name] for kind in ("commands en", "problems")]
        words = HEAT["results"][model]["open"][name]["different words"]
        rows.append([percent(k[what]["value"] if what == "right" else k[what])
                     for k in kinds for what in ("same answer", "right", "unread")] + [f"{words:.0f}"])  # fmt: skip
    return rows


def zero_rows() -> list[list[str]]:
    ways = ("asked again", "asked one by one", "on the processor")
    return [[str(HEAT["temperature 0"][way][what]) for what in ("same text", "same answer", "right")] for way in ways]


def model_rows() -> list[list[str]]:
    return [
        [percent(found[name]["value"]) for name in SETS] + [percent(MODELS["3-4 sentences"][model]["pl"]["value"])]
        for model, found in MODELS["accuracy"].items()
    ]


def token_rows() -> list[list[str]]:
    return [
        [x for part in ("news", "commands") for x in (f"{found[part]['value']:.2f}",
         f"{found[part]['low']:.2f} to {found[part]['high']:.2f}")]
        for found in TOKENS["ratio"].values()
    ]  # fmt: skip


def way_rows(model: str) -> list[list[str]]:
    found = WAYS["results"][model]
    return [[percent(found[name][variant]["right"]["value"]) for name in SETS] for variant in prompts.VARIANTS]


TABLES = {
    "01_temperature": [heat_rows(SMALL), heat_rows(LARGE), zero_rows()],
    "02_models": [model_rows()],
    "03_tokens": [token_rows()],
    "04_prompts": [way_rows(SMALL), way_rows(LARGE)],
}


def bills(what: str, ways: dict) -> list[float]:
    return [ways["problems"][variant][what] for variant in ("steps", "direct")]


def differences() -> dict[str, list[str]]:
    """Sentences of the lab pages in which a difference is given with its interval."""
    warm, hot = (HEAT["results"][SMALL][kind]["0.7 against 0"] for kind in ("commands en", "problems"))
    fallen = HEAT["results"][LARGE]["problems"]["1.5 against 0"]
    same, sizes = MODELS["Bielik against Qwen2.5 1.5B"], MODELS["accuracy"]
    polish_small, polish_large = (sizes[model]["Polish against English"] for model in (SMALL, LARGE))
    ways, big = WAYS["results"][SMALL], WAYS["results"][LARGE]
    steps, large_steps = (model["problems"]["steps"]["against direct"] for model in (ways, big))
    english, polish_ones = (ways[name]["examples"]["against direct"] for name in SETS[1:])
    one = MODELS["one question, one reply"]["problems"]
    gap = one["difference on all questions"]
    leads = [WAYS["choice"][name]["lead on test"] for name in SETS]
    again = WAYS["again on a processor"]
    repeated = again["problems"]["difference"]
    assert again["commands en"]["difference"]["within noise"] and not repeated["within noise"]
    looser = WAYS["last number taken for the answer"][SMALL]["difference"]
    english_ways = [ways["commands en"][variant] for variant in ("direct", "examples", "steps")]
    wrong = [percent(1 - way["right"]["value"] - way["unread"]) for way in english_ways]
    assert ways["problems"]["examples"]["against direct"]["within noise"]
    assert all(lead["within noise"] for lead in leads)
    assert same["commands pl"]["within noise"]
    assert sizes[BIELIK]["Polish against English"]["within noise"]
    return {
        "01_temperature": [
            f"loses {points(-warm['value'])} points on commands (95% interval {span(warm, -1)}) and "
            f"{points(-hot['value'])} points on problems ({span(hot, -1)})",
            f"costs {points(-fallen['value'])} points (95% interval {span(fallen, -1)})",
            f"average difference is {HEAT['first token']['mean gap']:.3f} and the largest "
            f"{HEAT['first token']['largest gap']:.2f}",
        ],
        "02_models": [
            f"Bielik solves {points(same['problems']['value'])} points more word problems "
            f"(95% interval {span(same['problems'])})",
            f"better by {points(-same['commands en']['value'])} points ({span(same['commands en'], -1)})",
            f"lose {points(-polish_small['value'])} points ({span(polish_small, -1)}) and "
            f"{points(-polish_large['value'])} points ({span(polish_large, -1)}) on Polish",
            f"In {percent(one['both the same'])} of such trials both are right or both are wrong, in "
            f"{percent(one['larger model better'], 1)} the larger model wins and in "
            f"{percent(one['smaller model better'], 1)} the smaller one does",
            f"ahead by {points(gap['value'])} points (95% interval {span(gap)})",
        ],
        "04_prompts": [
            f"with word problems by {points(steps['value'])} points (95% interval {span(steps)})",
            f"by {points(english['value'])} points in English ({span(english)}) and "
            f"{points(polish_ones['value'])} in Polish ({span(polish_ones)})",
            f"by {points(large_steps['value'])} points ({span(large_steps)})",
            "second best by {}, {} and {} points".format(*(points(lead["value"]) for lead in leads)),
            f"wrong categories fall from {wrong[0]} to {wrong[1]} of replies, while replies without a clear category "
            f"stay at {percent(english_ways[0]['unread'])} and {percent(english_ways[1]['unread'])}",
            "{:.2f} USD instead of {:.2f} for a thousand".format(*bills("USD for 1000 questions", ways)),
            "{:.2f} USD instead of {:.2f}. For the larger".format(*bills("USD for 1000 right answers", ways)),
            "about the same, {:.2f} and {:.2f}".format(*bills("USD for 1000 right answers", big)),
            f"cost the smaller model {english_ways[1]['USD for 1000 questions']:.2f} USD instead of "
            f"{english_ways[0]['USD for 1000 questions']:.2f}",
            f"Steps raise word problems from {percent(again['problems']['direct'])} to "
            f"{percent(again['problems']['steps'])}, which is {points(repeated['value'])} points (95% interval "
            f"{span(repeated)}). On English commands the gain is "
            f"{points(again['commands en']['difference']['value'])} points and within noise, against "
            f"{points(english_ways[2]['against direct']['value'])} on all questions",
            f"the gain from steps stays at {points(looser['value'])} points",
        ],
    }


@pytest.mark.parametrize("lab", ["01_temperature", "02_models", "04_prompts"])
def test_differences_on_the_lab_pages_follow_from_the_results(lab):
    text = text_of(f"labs/{lab}/README.md")
    assert [sentence for sentence in differences()[lab] if sentence not in text] == []


@pytest.mark.parametrize("lab", TABLES)
def test_tables_on_the_lab_pages_follow_from_the_results(lab):
    rows = cells(f"labs/{lab}/README.md")
    for table in TABLES[lab]:
        width, height = len(table[0]), len(table)
        blocks = [[row[-width:] for row in rows[start : start + height]] for start in range(len(rows) - height + 1)]
        assert table in blocks
