"""Found prompts: no test command inside, replies read by one rule, and the price of choosing the best of many."""

import json

import numpy as np
import pytest

from promptlab import optimizer, stats, tasks

MODEL = "qwen2.5:0.5b"


def test_divisions_do_not_overlap_and_never_touch_the_test_part():
    test = {example.text for example in tasks.commands("test", "pl")}
    for number in range(optimizer.SPLITS):
        shown, compared = ({example.text for example in half} for half in optimizer.split(number))
        assert len(shown) == len(compared) == 48
        assert not shown & compared and not (shown | compared) & test
    assert optimizer.split(0) != optimizer.split(1)


@pytest.mark.parametrize(
    ("reply", "label"),
    [
        ("[[ ## category ## ]]\nalarm\n\n[[ ## completed ## ]]", "alarm"),
        ("The user asks about news.\n[[ ## category ## ]]\nweather", "weather"),
        ("[[ ## category ## ]]\nalarm\n[[ ## command ## ]]\nnews", "alarm"),
        ("Answer: email", "email"),
        ("[[ ## category ## ]]\n\n[[ ## completed ## ]]", None),
        ("[[ ## category ## ]]\nmusic", None),
        ("alarm or calendar", None),
    ],
)
def test_reading_a_reply(reply, label):
    assert optimizer.read(reply) == label


def test_the_search_reads_replies_by_the_same_rule():
    for reply in ("email", "[[ ## news ## ]]", "[[ ## category ## ]]\nalarm", "music"):
        assert optimizer.read(optimizer.tidy(reply)) == optimizer.read(reply)
    assert optimizer.tidy("email") == "[[ ## category ## ]]\nemail\n\n[[ ## completed ## ]]"


def test_every_saved_prompt_has_one_place_for_the_command_and_no_test_command():
    test = [example.text for example in tasks.commands("test", "pl")]
    found = optimizer.programs(MODEL)
    assert len(found) == 2 * optimizer.SPLITS * optimizer.TRIED
    for program in found:
        text = json.dumps(program["chat"], ensure_ascii=False)
        assert text.count(optimizer.PLACE) == 1
        assert program["chat"][-1]["content"].count(optimizer.PLACE) == 1
        questions = {m["content"].split("\n")[1] for m in program["chat"][1:-1] if m["role"] == "user"}
        assert not questions & set(test)
        allowed = {example.text for example in optimizer.split(program["split"])[0]}
        assert questions <= allowed
    for optimiser in ("random search", "MIPROv2"):
        for number in range(optimizer.SPLITS):
            own = [p for p in found if (p["optimizer"], p["split"]) == (optimiser, number)]
            (chosen,) = [p for p in own if p["chosen"]]
            assert chosen["score"] == max(p["score"] for p in own)


def test_the_command_is_put_in_its_place():
    chat = [{"role": "user", "content": f"a {optimizer.PLACE} b"}]
    assert optimizer.filled(chat, "x") == [{"role": "user", "content": "a x b"}]
    assert chat[0]["content"] == f"a {optimizer.PLACE} b"


def test_the_best_of_equal_prompts_looks_better_than_it_is():
    """Twelve prompts that are all right in 70% of cases, compared on 48 questions as in the lab."""
    rng = np.random.default_rng(0)
    scores = rng.binomial(48, 0.7, size=(4000, optimizer.TRIED)) / 48
    lead = float((scores.max(axis=1) - scores.mean(axis=1)).mean())
    assert 0.09 < lead < 0.12


def test_dspy_sends_the_messages_that_were_saved(tmp_path):
    """Runs only where DSPy is installed. A stand-in model is asked, so nothing leaves the computer."""
    pytest.importorskip("dspy")
    from promptlab.models import FakeModel

    asked = []

    def reply(chat, settings):
        asked.append(json.dumps(chat))
        return f"{optimizer.FIELD}\n{tasks.LABELS[settings.seed % 8]}\n\n[[ ## completed ## ]]"

    writer = FakeModel(lambda chat, settings: "[[ ## proposed_instruction ## ]]\nSort.\n\n[[ ## completed ## ]]", "w")
    optimizer.search(FakeModel(reply, "sorter"), writer, tmp_path)
    program = optimizer.programs("sorter", tmp_path)[1]
    example = optimizer.split(0)[1][0]
    assert json.dumps(optimizer.filled(program["chat"], example.text)) in asked


def test_ratio_covers_the_truth():
    rng, caught, rounds = np.random.default_rng(5), 0, 1000
    for i in range(rounds):
        whole = rng.integers(0, 12, size=40)
        part = rng.binomial(whole, rng.beta(3, 3, size=40))
        found = stats.ratio(part, whole, draws=300, seed=i)
        caught += found.low <= 0.5 <= found.high
    assert 0.915 <= caught / rounds <= 0.97
    assert stats.ratio(np.array([1, 0]), np.array([2, 0])).value == 0.5
