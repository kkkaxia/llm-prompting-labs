"""Collecting replies for labs 5 to 12: nothing is asked twice, and the settings arrive as planned."""

import json

import httpx

from promptlab import gather, sampling
from promptlab.__main__ import OLLAMA_PLANS
from promptlab.gather import Request
from promptlab.models import FakeModel, OllamaModel, Settings


def plan(model, folder):
    for number in range(30):
        yield Request({"id": number}, [{"role": "user", "content": str(number)}], Settings(), at_once=1 + number // 20)


def test_an_interrupted_run_ends_with_the_same_file(tmp_path):
    model = FakeModel(lambda chat, settings: f"{chat[0]['content']} {settings.seed}", "fake:1b")
    assert gather.gather("whole", plan, model, tmp_path / "a") == 0
    assert gather.gather("whole", plan, model, tmp_path / "b", minutes=0) == 30
    file = tmp_path / "b" / "whole" / "fake-1b.jsonl"
    lines = (tmp_path / "a" / "whole" / "fake-1b.jsonl").read_text(encoding="utf-8").splitlines(keepends=True)
    file.write_text("".join(lines[:7]) + lines[7][:20], encoding="utf-8")  # the last line is cut
    gather.gather("whole", plan, model, tmp_path / "b")
    assert gather.read("whole", "fake:1b", tmp_path / "a") == gather.read("whole", "fake:1b", tmp_path / "b")
    assert [row["id"] for row in gather.read("whole", "fake:1b", tmp_path / "b")] == list(range(30))


def test_requests_sent_in_different_ways_are_not_mixed():
    chunks = list(gather.chunks(plan("", None), size=6))
    assert [(chunk[0].at_once, len(chunk)) for chunk in chunks] == [(1, 6), (1, 6), (1, 6), (1, 2), (2, 10)]


def test_a_given_seed_is_used_and_a_missing_one_is_made_from_the_name():
    model = FakeModel(lambda chat, settings: str(settings.seed))
    seeds = [
        gather.reply(model, "p", Request({"id": i}, [{"role": "user", "content": "?"}], Settings(), seed))["text"]
        for i, seed in ((1, None), (1, None), (2, None), (1, 7), (2, 7))
    ]
    assert seeds[0] == seeds[1] != seeds[2]
    assert seeds[3:] == ["7", "7"]


def test_ollama_gets_the_schema_the_reasoning_switch_and_the_context():
    seen = []

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        message = {"role": "assistant", "content": "{}", "thinking": "hm"}
        return httpx.Response(200, json={"model": "m", "message": message, "done": True, "done_reason": "length"})

    model = OllamaModel("m", transport=httpx.MockTransport(handle))
    chat = [{"role": "user", "content": "?"}]
    forced = Settings(schema=json.dumps(sampling.SCHEMA), think=True, context=4096)
    answer = [model.ask([chat], settings)[0] for settings in (forced, Settings(schema="json"), Settings())][0]
    assert (answer.thinking, answer.finished) == ("hm", False)
    assert [request.get("format") for request in seen] == [sampling.SCHEMA, "json", None]
    assert [request.get("think") for request in seen] == [True, None, None]
    assert [request["options"].get("num_ctx") for request in seen] == [4096, None, None]


def test_names_in_a_plan_are_unique_and_have_the_same_fields():
    # Plans of repairs and of found prompts are made from saved replies, so the model has to be the one from the lab.
    models = {"05_thinking": "qwen3:1.7b", "07": "qwen2.5-coder:1.5b", "09": "qwen2.5:0.5b"}
    for name, made in OLLAMA_PLANS.items():
        if name[:2] not in ("05", "06", "07", "09"):
            continue
        model = models.get(name) or models.get(name[:2]) or "qwen2.5:1.5b"
        names = [request.name for request in made(model, gather.collect.ANSWERS)]
        assert names
        assert len({json.dumps(found) for found in names}) == len(names), name
        assert len({tuple(found) for found in names}) == 1, name
