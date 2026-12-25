"""How a reply is read, on easy and awkward replies, and whether the labels themselves are right."""

import json

import pytest

from promptlab import tasks


@pytest.mark.parametrize(
    ("reply", "number"),
    [
        ("Answer: 18", "18"),
        ("ANSWER : 18 eggs", "18"),
        ("**Answer:** $1,200.00", "1200"),
        ("Answer: **7**.", "7"),
        ("She has 3 + 4 = 7 apples.\nAnswer: 3 + 4 = 7", "7"),
        ("Answer:\n\n42", "42"),
        ("Answer: 5\nWait, one more step.\nAnswer: 6", "6"),
        ("The final answer is: 12 dollars", "12"),
        (r"So the total is \boxed{36}", "36"),
        (r"Answer: \(\boxed{36}\)", "36"),
        ("55", "55"),
        ("Answer: -3", "-3"),
        ("Answer: 2.50", "2.5"),
        ("Answer: 40%", "40"),
        ("Answer: <number>", None),
        ("Answer:", None),
        ("Cost: 10 / 4 = 2.5\nTherefore, each pack costs $2.5.", "2.5"),
        ("Thus, the answer is:\n\\[\n\\boxed{144}\n\\]", "144"),
        ("The final answer:\n- The cost for all 6 dogs is:\n\\[ \\boxed{144.00} \\]", "144"),
        (r"It is \boxed{\$36 \text{ dollars}}", "36"),
        ("So:\n\\[ 12 \\times 12 = 144 \\]\n", "144"),
        ("Answer: 6 dogs and 144 dollars", None),
        ("The answer: 800 + 2400\nSo it is 3200.", "3200"),
        (r"\boxed{\frac{17}{3}}", None),
        ("Answer: 7 or 7.00", "7"),
        ("First 3, then 4.", None),
        ("I do not know.", None),
        ("", None),
    ],
)
def test_reading_a_number(reply, number):
    assert tasks.read_number(reply) == number


@pytest.mark.parametrize(
    ("reply", "label"),
    [
        ("Answer: weather", "weather"),
        ("answer: **Weather**.", "weather"),
        ("Email", "email"),
        ("Answer: emails", "email"),
        ("Answer: list", "lists"),
        ("The user asks about the weather, not the news.\nAnswer: news", "news"),
        ("Answer: weather or news", None),
        ("Answer: email\nIt is not about news or weather.", "email"),
        ("Answer:\n**transport**", "transport"),
        ("Answer: music", None),
        ("Answer: new", None),
        ("newsletter", None),
        ("Answer: <category>", None),
        ("", None),
    ],
)
def test_reading_a_label(reply, label):
    assert tasks.read_label(reply) == label


def test_the_last_line_of_a_cut_reply_is_not_an_answer():
    assert tasks.read_number("Monday: 25 shells.\nTuesday: 50") == "50"
    assert tasks.read_number("Monday: 25 shells.\nTuesday: 50", finished=False) is None
    assert tasks.read_number("Answer: 50\nNow let us check", finished=False) == "50"


def test_an_unread_reply_is_not_counted_as_wrong():
    assert tasks.grade(None, "5") == "unread"
    assert tasks.grade("6", "5") == "wrong"
    assert tasks.grade("5", "5") == "right"


@pytest.mark.parametrize(
    ("expression", "value"), [("48/2", 24), ("3*(4+5)", 27), ("-2+5", 3), (".5*6", 3), ("007+1", 8), ("2*0.05", 0.1)]
)
def test_calculator(expression, value):
    assert tasks.calculate(expression) == pytest.approx(value)


def test_calculator_refuses_everything_but_arithmetic():
    with pytest.raises(ValueError):
        tasks.calculate("__import__('os')")
    with pytest.raises(ValueError):
        tasks.calculate("2**9")


def test_a_wrong_label_would_be_noticed():
    assert tasks.label_holds("She sold 48/2=<<48/2=24>>24.", "24")
    assert not tasks.label_holds("She sold 48/2=<<48/2=24>>24.", "25")
    assert not tasks.label_holds("She sold 48/2=<<48/2=23>>23.", "23")
    assert not tasks.label_holds("No notes here, 24.", "24")


def test_every_problem_has_a_label_that_can_be_recalculated():
    rows = [json.loads(line) for line in (tasks.DATA / "problems.jsonl").open(encoding="utf-8")]
    assert len(rows) == 264
    assert all(tasks.label_holds(row["solution"], row["answer"]) for row in rows)


def test_the_sets_have_no_overlap_and_equal_categories():
    for load in (tasks.problems, lambda part: tasks.commands(part, "pl"), lambda part: tasks.commands(part, "en")):
        texts = [example.text for part in ("shots", "dev", "test") for example in load(part)]
        assert len(texts) == len(set(texts))
    for part, number in (("shots", 1), ("dev", 12), ("test", 25)):
        found = [example.answer for example in tasks.commands(part, "en")]
        assert {label: found.count(label) for label in tasks.LABELS} == dict.fromkeys(tasks.LABELS, number)
