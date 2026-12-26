"""The process that runs written code, and the tasks themselves."""

import time

import pytest

from promptlab import coding, sandbox
from promptlab.functions import TASKS


@pytest.mark.parametrize("task", TASKS, ids=lambda task: task.name)
def test_the_solution_passes_and_the_planted_mistake_is_caught(task):
    assert sandbox.failures(task.solution, task.name, task.cases) == []
    assert sandbox.failures(task.wrong, task.name, task.hidden)


def test_results_and_errors():
    code = "def f(a, b=2):\n    return [a / b, (1, 2)]"
    assert sandbox.run(code, "f", [[4], [1, 0]]) == [
        ("value", [2.0, [1, 2]]),
        ("error", "ZeroDivisionError: division by zero"),
    ]


def test_an_endless_loop_is_stopped():
    start = time.monotonic()
    results = sandbox.run("def f():\n    while True:\n        pass", "f", [[]], seconds=1)
    assert results == [("error", "no result after 1 seconds")]
    assert time.monotonic() - start < 5


def test_an_endless_call_does_not_spoil_the_others():
    code = "def f(x):\n    while x == 2:\n        pass\n    return x"
    assert sandbox.run(code, "f", [[1], [2], [3]], seconds=1) == [
        ("value", 1),
        ("error", "no result after 1 seconds"),
        ("value", 3),
    ]


@pytest.mark.parametrize(
    ("code", "reason"),
    [
        ("import os\ndef f(): return 1", "module os"),
        ("from subprocess import run\ndef f(): return 1", "module subprocess"),
        ("def f(): return open('x').read()", "open"),
        ("def f(): return eval('1')", "eval"),
        ("def f(): return ().__class__", "__class__"),
        ("import statistics\ndef f(): return statistics.sys.modules['os'].getcwd()", "attribute"),
        ("from statistics import sys\ndef f(): return sys.path", "module sys"),
        ("def f(): return __builtins__['open']", "__builtins__"),
        ("def f(:", "SyntaxError"),
        ("def g(): return 1", "no function f"),
        ("x = 1", "no function f"),
    ],
)
def test_code_that_is_not_run(code, reason):
    ((kind, text),) = sandbox.run(code, "f", [[]])
    assert kind == "error" and reason in text


def test_examples_under_a_function_are_not_run():
    code = "def f(): return 1\nprint(f())\nfor i in range(3):\n    f()\nLIMIT = 3"
    assert "print" not in sandbox.without_calls(code) and "LIMIT = 3" in sandbox.without_calls(code)
    assert sandbox.run(code, "f", [[]]) == [("value", 1)]


def test_code_is_taken_from_the_longest_block():
    assert sandbox.code_of("Use `x`.\n```python\na = 1\nb = 2\n```\nor\n```\na\n```") == "a = 1\nb = 2"
    assert sandbox.code_of("def f(): pass") == "def f(): pass"


@pytest.mark.parametrize(
    ("value", "expected", "equal"),
    [
        (1, 1, True),
        (True, 1, False),
        (0.1 + 0.2, 0.3, True),
        ([1, [2]], [1, [2]], True),
        ("1", 1, False),
        (None, None, True),
    ],
)
def test_equal_results(value, expected, equal):
    assert sandbox.same(value, expected) is equal


def test_verdicts_and_values():
    assert coding.verdict("Verdict: correct? No.\n**Verdict:** mistake") == "mistake"
    assert coding.verdict("It looks fine.") is None
    assert coding.grade_value("Step 1\nAnswer: **23**", 23) == coding.RIGHT
    assert coding.grade_value("Answer: 24", 23) == coding.WRONG
    assert coding.grade_value("Answer: unknown", 23) == coding.UNKNOWN
    assert coding.grade_value("Answer: '***AET'", "***AET") == coding.RIGHT
    assert coding.grade_value("I think 23", 23) == coding.WRONG


def test_every_question_about_a_file_needs_the_rest_of_the_file():
    """The function alone fails, because it uses names that are defined elsewhere in the file."""
    for file in coding.files():
        coding.expected(file)
        ((kind, text),) = sandbox.run(coding.function_alone(file), file["function"], [_arguments(file)])
        assert kind == "error" and "NameError" in text, file["id"]


def _arguments(file: dict) -> list:
    import ast

    return [ast.literal_eval(argument) for argument in ast.parse(file["call"], mode="eval").body.args]


def test_a_repair_names_the_failed_tests_and_keeps_the_hidden_ones_back():
    task = TASKS[0]
    failed = sandbox.failures(task.wrong, task.name, task.shown)
    message = coding.repair_request(failed)
    assert "ranges([7, 6]) should be '6,7', but it gave '6-7'" in message
    assert not any(repr(arguments[0]) in message for arguments, _ in task.hidden)
