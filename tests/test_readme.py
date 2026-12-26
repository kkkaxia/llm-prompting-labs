"""Every number in the README files, the lab pages and the changelog is compared with the saved results.

A file in tests/texts holds the sentences of one page, one in a line, with places instead of numbers:
{4:results/qwen-0.5b/problems/steps/right/value|%} is the share saved by lab 4 under these names. Numbers that are not
results, such as dates and settings, are listed in constants.json, so a change of any number on a page fails a test.
"""

import json
import re
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pytest

from promptlab import collect, gather, optimizer, prompts, report, sampling, sql, voting
from promptlab.local import WEIGHTS

ROOT = Path(__file__).parents[1]
TEXTS = Path(__file__).parent / "texts"
RESULTS = {str(int(path.parent.name[:2])): report.load(path.parent) for path in ROOT.glob("labs/*/results.json")}
RESULTS["plan"] = {name: len(list(plan())) for name, plan in collect.PLANS.items()}
HEAT, MODELS, TOKENS, WAYS = (RESULTS[number] for number in "1234")
SMALL, LARGE, BIELIK = "qwen-0.5b", "qwen-1.5b", "bielik-1.5b"
SETS = ("problems", "commands en", "commands pl")
CUT = "1.5, Ollama limits"
PAGES = {
    "README.md": "README.txt",
    "README.pl.md": "README.pl.txt",
    "CHANGELOG.md": "CHANGELOG.txt",
    "answers/README.md": None,  # no results, only constants
    "labs/01_temperature/README.md": "lab1.txt",
    "labs/02_models/README.md": "lab2.txt",
    "labs/03_tokens/README.md": "lab3.txt",
    "labs/04_prompts/README.md": "lab4.txt",
    "labs/05_sampling/README.md": "lab5.txt",
    "labs/06_voting/README.md": "lab6.txt",
    "labs/07_text_to_sql/README.md": "lab7.txt",
    "labs/09_prompt_optimizer/README.md": "lab9.txt",
}
CONSTANTS = json.loads((TEXTS / "constants.json").read_text(encoding="utf-8"))
NUMBER = re.compile(r"\d(?:[\d.,]*\d)?")


def rounded(value: float, digits: int) -> str:
    """0.5605 is 56.1%, although 0.5605 * 100 is a little below 56.05 in the computer."""
    return f"{Decimal(str(value)).quantize(Decimal(10) ** -digits, ROUND_HALF_UP):,}"


def percent(value: float, digits: int = 0) -> str:
    return rounded(Decimal(str(value)) * 100, digits) + "%"


def written(place: str, polish: bool) -> str:
    """A place such as 4:choice/problems/lead on test|ci1 as it should stand in a text."""
    path, form = place.split("|")
    lab, _, names = path.partition(":")
    value = RESULTS[lab]
    for name in names.split("/"):
        value = value[int(name)] if isinstance(value, list) else value[name]
    digits = int(form[-1]) if form[-1].isdigit() else 0
    kind = form.rstrip("0123456789")
    if kind == "%":
        text = percent(value, digits)
    elif kind == "p":  # percentage points without a sign, the direction is said in words
        text = percent(abs(value), digits)[:-1]
    elif kind == "ci":  # the ends of an interval in points, the smaller one first
        ends = sorted((value["low"], value["high"]), key=abs)
        assert ends[0] * ends[1] >= 0, f"the interval {place} has zero inside, so its ends need signs"
        text = (" do " if polish else " to ").join(percent(abs(end), digits)[:-1] for end in ends)
    elif kind == "n":  # with a mark between thousands
        text = rounded(value, 0)
    elif kind == "s":  # points with a sign
        text = percent(value, digits)[:-1]
    else:
        assert kind == "f", place
        text = rounded(value, digits).replace(",", "")
    return text.translate(str.maketrans({".": ",", ",": " "})) if polish else text


def plain(text: str) -> str:
    """The page in one line, without addresses, code blocks and names of models, which also have digits."""
    text = re.sub(r"```.*?```|\]\([^)]*\)|(?:src|href|id|width)=\"[^\"]*\"|https?://\S+", " ", text, flags=re.S)
    text = re.sub(
        r"(Qwen(2\.5)?|Bielik( v3)?|Llama)( [\d.]+B| 3\.1( 8B)?)?\b|GPT-2|gpt-oss-120b|llama3\.1|GSM8K", "M", text
    )
    return re.sub(r"\s+", " ", text.replace("**", ""))


def sentences(page: str) -> list[str]:
    polish = page.endswith(".pl.md")
    lines = (TEXTS / PAGES[page]).read_text(encoding="utf-8").splitlines() if PAGES[page] else []
    return [plain(re.sub(r"\{([^}]+)\}", lambda m: written(m[1], polish), line)) for line in lines]


def mistakes(page: str, text: str) -> list[str]:
    """Sentences that do not stand on the page, and numbers that are neither results nor listed constants."""
    found, text = [], plain(text)
    for table in TABLES.get(page, []):
        # The first cell of a row is a name and stays in the text, so that its numbers are compared as constants.
        pattern = r"([^|]*\|[^|]*\|)".join(re.escape(f" {' | '.join(row)} |") for row in table)
        text, count = re.subn(pattern, lambda match: " ".join(match.groups()), text)
        found += [] if count else [f"table {table[0]}"]
    for sentence in sentences(page):
        found += [] if sentence in text else [sentence]
        text = text.replace(sentence, " ")
    left = NUMBER.findall(text)
    return found + ([] if left == CONSTANTS[page] else [f"other numbers: {left}"])


# Tables


def heat_rows(model: str) -> list[list[str]]:
    rows = []
    for name in [name for name in ("0", "0.3", "0.7", "1", "1.5", CUT) if name in HEAT["results"][model]["open"]]:
        kinds = [HEAT["results"][model][kind][name] for kind in ("commands en", "problems")]
        words = HEAT["results"][model]["open"][name]["different words"]
        rows.append([percent(k[what]["value"] if what == "right" else k[what])
                     for k in kinds for what in ("same answer", "right", "unread")] + [rounded(words, 0)])  # fmt: skip
    return rows


def zero_rows() -> list[list[str]]:
    ways = ("asked again", "asked one by one", "on the processor")
    return [[str(HEAT["temperature 0"][way][what]) for what in ("same text", "same answer", "right")] for way in ways]


def model_rows() -> list[list[str]]:
    return [
        [percent(found[name]["value"]) for name in SETS]
        + [percent(MODELS["3-4 sentences"][model][language]["value"]) for language in ("pl", "en")]
        for model, found in MODELS["accuracy"].items()
    ]


def token_rows() -> list[list[str]]:
    return [
        [x for part in ("news", "commands") for x in (rounded(found[part]["value"], 2),
         f"{rounded(found[part]['low'], 2)} to {rounded(found[part]['high'], 2)}")]
        for found in TOKENS["ratio"].values()
    ]  # fmt: skip


def way_rows(model: str) -> list[list[str]]:
    found = WAYS["results"][model]
    return [[percent(found[name][variant]["right"]["value"]) for name in SETS] for variant in prompts.VARIANTS]


TABLES = {
    "labs/01_temperature/README.md": [heat_rows(SMALL), heat_rows(LARGE), zero_rows()],
    "labs/02_models/README.md": [model_rows()],
    "labs/03_tokens/README.md": [token_rows()],
    "labs/04_prompts/README.md": [way_rows(SMALL), way_rows(LARGE)],
}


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


# Verdicts given in words


def verdict(found: dict) -> str:
    return "edge" if found["on the edge"] else "noise" if found["within noise"] else "clear"


def test_verdicts_about_temperature():
    small, large = HEAT["results"][SMALL], HEAT["results"][LARGE]
    apart = HEAT["change of the smaller model minus change of the larger one"]
    assert verdict(small["commands en"]["0.7 against 0"]) == "clear"
    assert verdict(small["problems"]["0.7 against 0"]) == "edge"
    assert {verdict(large[kind]["0.7 against 0"]) for kind in SETS[:2]} == {"noise"}
    assert verdict(large["commands en"]["1.5 against 0"]) == "noise"
    assert verdict(large["problems"]["1.5 against 0"]) == "clear"
    assert {verdict(found) for found in apart["commands en"].values()} == {"clear"}
    assert verdict(apart["problems"]["0.7 against 0"]) == "noise"
    assert HEAT["temperature 0"]["asked again"]["same text"] == 100


def test_verdicts_about_models():
    same, sizes = MODELS["Bielik against Qwen2.5 1.5B"], MODELS["accuracy"]
    assert {name: verdict(found) for name, found in same.items()} == {
        "problems": "clear",
        "commands en": "clear",
        "commands pl": "noise",
        "3-4 sentences in Polish": "clear",
        "3-4 sentences in English": "noise",
    }
    assert [verdict(found["Polish against English"]) for found in sizes.values()] == ["clear"] * 2 + ["noise"] * 2


def test_verdicts_about_ways_of_asking():
    ways, big = WAYS["results"][SMALL], WAYS["results"][LARGE]
    verdicts = {
        (model, name): [verdict(found[name][variant]["against direct"]) for variant in prompts.VARIANTS[1:]]
        for model, found in ((SMALL, ways), (LARGE, big))
        for name in SETS
    }
    assert verdicts == {
        (SMALL, "problems"): ["edge", "clear", "clear"],
        (SMALL, "commands en"): ["clear"] * 3,
        (SMALL, "commands pl"): ["clear"] * 3,
        (LARGE, "problems"): ["noise", "clear", "clear"],
        (LARGE, "commands en"): ["edge"] * 3,
        (LARGE, "commands pl"): ["noise", "noise", "edge"],
    }
    assert ways["problems"]["examples"]["against direct"]["within noise"]
    # "No other way helps the larger model with commands."
    gains = [big[name][variant]["against direct"]["value"] for name in SETS[1:] for variant in prompts.VARIANTS[1:]]
    assert (percent(min(gains)), percent(max(gains))) == ("-9%", "1%")
    assert [verdict(WAYS["choice"][name]["lead on test"]) for name in SETS] == ["edge", "noise", "edge"]
    assert [WAYS["choice"][name]["chosen"] for name in SETS] == ["steps"] + ["examples and steps"] * 2
    repeated = WAYS["again on a processor"]
    assert [verdict(repeated[name]["difference"]) for name in SETS[:2]] == ["clear", "edge"]


def test_verdicts_about_sampling():
    limits, reasoning, forms = (RESULTS["5"][name] for name in ("limits", "reasoning", "JSON"))
    assert [verdict(limits[f"0.7, {name}"]["against no limit"]) for name in ("top-p 0.9", "top-k 40")] == ["noise"] * 2
    assert verdict(limits["1.5, top-p 0.9"]["against 0.7"]) == "noise"
    assert {verdict(limits[f"1.5, {name}"]["against no limit"]) for name in ("top-p 0.9", "top-k 40")} == {"clear"}
    assert verdict(reasoning["hidden reasoning against steps"]) == "clear"
    assert verdict(reasoning["budget"]["256"]["hidden reasoning against steps"]) == "clear"
    schema = "schema against the prompt, right category"
    assert verdict(forms["qwen2.5:0.5b"][schema]) == "clear"
    assert forms["qwen2.5:1.5b"][schema]["within noise"]
    for found in forms.values():
        constant = found["always the most common number of words"]
        assert all(found[form]["right number of words"]["high"] < constant for form in sampling.FORMS)


def test_verdicts_about_voting():
    qwen, llama = RESULTS["6"]["results"]["qwen2.5:1.5b"], RESULTS["6"]["results"]["llama3.1"]["traps"]
    assert [verdict(qwen[name]["five against one"]) for name in qwen] == ["clear", "edge", "clear"]
    assert [verdict(qwen[name]["fifteen against five"]) for name in ("problems", "traps")] == ["edge", "noise"]
    assert verdict(llama["five against one"]) == "clear"
    mostly_wrong = {name: verdict(found["by first replies"]["mostly wrong"]["change"]) for name, found in qwen.items()}
    assert mostly_wrong == {"problems": "clear", "commands pl": "noise", "traps": "noise"}
    assert verdict(RESULTS["6"]["a larger model instead"]["larger model against five votes"]) == "noise"
    tokens = RESULTS["6"]["a larger model instead"]
    assert 9.5 < 5 * tokens["tokens for one small reply"] / tokens["tokens for one large reply"] < 10.5
    for model in ("qwen2.5:1.5b", "llama3.1"):
        rows = [row for row in gather.read("06_traps", model) if row["id"].startswith("sisters") and row["temperature"]]
        for trap in (trap for trap in voting.questions("traps") if trap.kind == "sisters"):
            replies = [voting.read(row) for row in rows if row["id"] == trap.id]
            assert voting.chance(replies, trap.tempting, 5) > 0.9


def test_verdicts_about_sql():
    found = RESULTS["7"]["results"]
    small, large = (found[model]["after an error"]["arms"] for model in ("qwen2.5-coder:1.5b", "llama3.1"))
    assert [verdict(small[arm]["the message adds"]) for arm in list(sql.ARMS)[:2]] == ["noise", "clear"]
    assert small["asked again"]["the message adds"]["value"] < 0
    assert {verdict(large[arm]["the message adds"]) for arm in list(sql.ARMS)[:2]} == {"clear"}
    # The examples in the text were really written by the models.
    median, wrong = sql.KNOWN["q16"].sql, "SELECT AVG(price) FROM tools"
    queries = [sql.find_query(row["text"]) for row in gather.read("07_sql", "qwen2.5-coder:1.5b") if row["id"] == "q16"]
    assert wrong in [query.rstrip("; ") for query in queries]
    assert [f"{sql.run(query)[0][0][0]:.2f}" for query in (wrong, median)] == ["467.88", "455.50"]
    said = {(row["id"], row["text"][:7]) for row in gather.read("07_words", "qwen2.5-coder:1.5b")}
    assert {("q43", "7 loans"), ("q39", "1743")} <= said
    assert [sql.run(sql.KNOWN[q].sql)[0][0][0] for q in ("q43", "q39", "q18")] == [37, "2023", "Ladder 4"]


def test_verdicts_about_the_optimizer():
    found, optimised = RESULTS["9"], ("random search", "MIPROv2")
    verdicts = {name: verdict(gap) for name, gap in found["differences"].items()}
    assert verdicts["8 random examples against DSPy, no examples"] == "clear"
    assert verdicts["plain, 1 example of each against 8 random examples"] == "clear"
    for name in optimised:
        assert verdicts[f"{name} against plain, 1 example of each"] == "noise"
        assert found["differences"][f"{name} against plain, 1 example of each"]["value"] < 0
        gains = found["by division, against 8 random examples"][name]
        assert gains["smallest"] < 0 < gains["largest"]
    places = [search["place on test"] for search in found["tried"]["searches"].values()]
    assert (places.count(1), max(places)) == (3, 4)
    shown = {name: count for name, count in found["categories among the examples"].items() if name[-1].isdigit()}
    assert (min(shown.values()), max(shown.values())) == (4, 7)
    right = {name: arm["value"] for name, arm in found["arms"].items() if name.startswith(optimised)}
    assert min(right, key=right.get) == "MIPROv2 0"
    chosen = {p["split"]: p["chat"][0]["content"] for p in optimizer.programs("qwen2.5:0.5b")
              if p["chosen"] and p["optimizer"] == "MIPROv2"}  # fmt: skip
    assert "respond with the correct category (email, lists, or news)" in chosen[0]
    assert "Given the {dataset_description} and the module {module}, construct an instruction" in chosen[2]


def test_versions_in_the_table_of_models_are_the_ones_that_answered():
    text = (ROOT / "answers" / "README.md").read_text(encoding="utf-8")
    for name, weights in WEIGHTS.items():
        plan = "others" if name == BIELIK else "explain"
        about = json.loads((ROOT / "answers" / plan / f"{name}.about.json").read_text(encoding="utf-8"))
        assert about["revision"] == weights.revision
        assert f"huggingface.co/{weights.repo}) | `{weights.revision[:7]}`" in text
    abouts = [json.loads(path.read_text(encoding="utf-8")) for path in ROOT.glob("answers/*/*.about.json")]
    served = {about["weights"]: about["revision"] for about in abouts if about["weights"].startswith("ollama")}
    assert len(served) == 6  # Bielik is the seventh model, it was asked only with transformers
    for about in abouts:
        if about["weights"] in served:
            assert about["revision"] == served[about["weights"]]
            assert f"`{about['revision'][:16]}`, 4-bit" in text
    for page in ("README.md", "README.pl.md", "answers/README.md"):
        assert "Built with Llama" in (ROOT / page).read_text(encoding="utf-8")
