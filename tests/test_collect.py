"""Collecting answers: nothing is asked twice, and an interrupted run ends with the same file."""

import numpy as np
import pytest

from promptlab import collect, evaluate, prompts, tasks
from promptlab.models import FakeModel


def fake():
    return FakeModel(lambda chat, settings: f"Answer: {settings.seed % 7}")


@pytest.fixture
def short_plan(monkeypatch):
    jobs = list(collect.prompts_plan())[:25]
    monkeypatch.setitem(collect.PLANS, "short", lambda: iter(jobs))
    return jobs


def test_an_interrupted_run_can_go_on(short_plan, tmp_path):
    whole, broken = tmp_path / "whole", tmp_path / "broken"
    collect.collect("short", fake(), whole, size=10)
    collect.collect("short", fake(), broken, size=10, stop_after=1)
    file = collect.path("short", "fake", broken)
    file.write_text(file.read_text(encoding="utf-8")[:-30], encoding="utf-8")  # the last line is cut
    collect.collect("short", fake(), broken, size=10)
    first, second = (sorted(collect.read("short", "fake", folder), key=str) for folder in (whole, broken))
    assert len(first) == 25
    assert first == second


def test_finished_work_is_not_repeated(short_plan, tmp_path):
    collect.collect("short", fake(), tmp_path, size=10)

    def refuse(chat, settings):
        raise AssertionError("asked again")

    collect.collect("short", FakeModel(refuse), tmp_path, size=10)


def test_a_reply_with_unusual_line_ends_is_read_back_whole(short_plan, tmp_path):
    odd = "one\u2028two\x85three\nfour"
    collect.collect("short", FakeModel(lambda chat, settings: odd), tmp_path)
    rows = collect.read("short", "fake", tmp_path)
    assert len(rows) == 25
    assert {row["text"] for row in rows} == {odd}


@pytest.mark.parametrize("plan", collect.PLANS)
def test_plans_have_no_doubled_jobs(plan):
    jobs = list(collect.PLANS[plan]())
    assert len(jobs) == len(set(jobs))


def test_every_way_of_asking_gets_the_same_token_limit():
    for name in collect.SETS:
        limits = {collect.Job(name, v, "x", 0, 0.7).settings().max_tokens for v in prompts.VARIANTS}
        assert len(limits) == 1


def test_the_answer_is_never_inside_the_question():
    """A worked example may show its own answer, but the last message must not give away the asked one."""
    example = tasks.commands("test", "en")[0]
    chat = prompts.build("commands", "examples and steps", example, tasks.commands("shots", "en"))
    assert len(chat) == 2 + 2 * len(tasks.LABELS)
    assert chat[-1]["content"].count(example.text) == 1
    assert f"Answer: {example.answer}" not in chat[-1]["content"]
    assert "<<" not in "".join(
        message["content"]
        for message in prompts.build(
            "problems", "examples and steps", tasks.problems("test")[0], tasks.problems("shots")
        )
    )


def test_a_table_needs_every_answer():
    rows = [{"id": q, "repeat": r, "value": q == "b"} for q in "ba" for r in (1, 0)]
    assert np.array_equal(evaluate.table(rows, lambda row: row["value"]), [[0, 0], [1, 1]])
    with pytest.raises(ValueError, match="incomplete"):
        evaluate.table(rows[:-1], lambda row: row["value"])
    with pytest.raises(ValueError, match="incomplete"):
        evaluate.table([*rows, rows[0]], lambda row: row["value"])
