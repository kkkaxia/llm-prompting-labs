"""The three ways to reach a model, checked on prepared answers. No network, no key, no weights."""

import json

import httpx
import pytest

from promptlab.models import OLLAMA_DEFAULTS, FakeModel, GroqModel, OllamaModel, Settings

CHAT = [{"role": "user", "content": "How much is 2 + 2?"}]


def server(reply: dict, seen: list[dict]) -> httpx.MockTransport:
    """Pretends to be a server: keeps the request and gives a prepared reply."""

    def handle(request: httpx.Request) -> httpx.Response:
        seen.append(
            {"url": str(request.url), "key": request.headers.get("authorization")} | json.loads(request.content)
        )
        return httpx.Response(200, json=reply)

    return httpx.MockTransport(handle)


def groq_reply(finish: str = "stop") -> dict:
    message = {"role": "assistant", "content": "Answer: 4"}
    return {
        "id": "1",
        "object": "chat.completion",
        "created": 0,
        "model": "openai/gpt-oss-120b",
        "choices": [{"index": 0, "message": message, "finish_reason": finish, "logprobs": None}],
        "usage": {"prompt_tokens": 80, "completion_tokens": 25, "total_tokens": 105},
    }


def test_groq_sends_every_setting_and_reads_the_counts(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    seen = []
    model = GroqModel(http_client=httpx.Client(transport=server(groq_reply(), seen)))
    first, second = model.ask([CHAT, CHAT], Settings(temperature=0.7, max_tokens=50, top_p=0.9, seed=5))
    assert (first.text, first.input_tokens, first.output_tokens, first.finished) == ("Answer: 4", 80, 25, True)
    assert seen[0]["url"] == "https://api.groq.com/openai/v1/chat/completions"
    assert seen[0]["key"] == "Bearer not-a-real-key"
    assert (seen[0]["temperature"], seen[0]["top_p"], seen[0]["max_completion_tokens"]) == (0.7, 0.9, 50)
    assert [request["seed"] for request in seen] == [5, 6]
    assert second.seconds >= 0


def test_groq_marks_an_answer_cut_by_the_limit(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    model = GroqModel(http_client=httpx.Client(transport=server(groq_reply("length"), [])))
    assert not model.ask([CHAT], Settings())[0].finished


def test_groq_needs_a_key_and_refuses_a_setting_it_does_not_have(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="GROQ_API_KEY"):
        GroqModel()
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    with pytest.raises(ValueError, match="top_k"):
        GroqModel().ask([CHAT], OLLAMA_DEFAULTS)


def test_ollama_sends_every_setting_and_keeps_loading_time_apart():
    seen = []
    reply = {
        "model": "llama3.1",
        "message": {"role": "assistant", "content": "Answer: 4"},
        "done": True,
        "done_reason": "stop",
        "load_duration": 3_500_000_000,
        "prompt_eval_count": 17,
        "eval_count": 5,
    }
    model = OllamaModel("llama3.1", transport=server(reply, seen))
    answer = model.ask([CHAT], Settings(temperature=0.0, max_tokens=50, seed=3))[0]
    assert (answer.text, answer.input_tokens, answer.output_tokens, answer.load_seconds) == ("Answer: 4", 17, 5, 3.5)
    assert seen[0]["options"] == {
        "temperature": 0.0,
        "top_p": 1.0,
        "top_k": 0,
        "repeat_penalty": 1.0,
        "seed": 3,
        "num_predict": 50,
    }


def test_fake_model_gives_a_new_seed_to_every_chat():
    model = FakeModel(lambda chat, settings: f"{settings.seed}: {chat[-1]['content']}")
    assert [a.text for a in model.ask([CHAT, CHAT], Settings(seed=7))] == [
        "7: How much is 2 + 2?",
        "8: How much is 2 + 2?",
    ]
