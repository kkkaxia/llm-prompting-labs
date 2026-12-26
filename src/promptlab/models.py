"""One interface for every model: a list of chats goes in, a list of answers with token counts comes out."""

from __future__ import annotations

import json
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from typing import Protocol

Chat = list[dict[str, str]]


class MissingKey(RuntimeError):
    """No key for a cloud model."""


@dataclass(frozen=True)
class Settings:
    """Everything that changes an answer. All models get all of it, so nothing is left to a hidden default."""

    temperature: float = 0.0
    max_tokens: int = 320
    top_p: float = 1.0
    top_k: int = 0  # 0 means no limit
    seed: int = 0
    schema: str = ""  # only Ollama: "json", or a JSON schema as text, that the reply is forced to follow
    think: bool | None = None  # only for models that can reason before the answer
    context: int = 0  # only Ollama: tokens for the question and the reply together, 0 leaves its own default


# What Ollama uses when a script sets nothing: https://docs.ollama.com/modelfile, read on 2026-12-24.
OLLAMA_DEFAULTS = Settings(temperature=0.8, top_p=0.9, top_k=40)


@dataclass(frozen=True)
class Answer:
    text: str
    input_tokens: int
    output_tokens: int
    finished: bool  # False when the token limit cut the answer
    seconds: float | None = None
    load_seconds: float = 0.0  # part of `seconds` spent on putting the weights into memory
    thinking: str = ""  # reasoning that the program keeps apart from the answer


class Model(Protocol):
    name: str

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]: ...


class FakeModel:
    """Answers from a function, for tests and for trying a prompt without any model."""

    def __init__(self, reply: Callable[[Chat, Settings], str], name: str = "fake") -> None:
        self.name, self.reply = name, reply

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]:
        answers = []
        for i, chat in enumerate(chats):
            text = self.reply(chat, replace(settings, seed=settings.seed + i))
            words = sum(len(message["content"].split()) for message in chat)
            answers.append(Answer(text, words, len(text.split()), True, 0.0))
        return answers


class GroqModel:
    """Cloud model behind the Groq API. The key is read only from GROQ_API_KEY."""

    def __init__(self, name: str = "openai/gpt-oss-120b", http_client=None) -> None:
        from groq import Groq

        key = os.environ.get("GROQ_API_KEY")
        if not key:
            raise MissingKey("Groq needs a key. Set it first: export GROQ_API_KEY=...")
        self.name = name
        self.client = Groq(api_key=key, http_client=http_client)

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]:
        if settings.top_k:
            raise ValueError("Groq has no top_k setting, so an answer with it could not be compared.")
        answers = []
        for i, chat in enumerate(chats):
            start = time.perf_counter()
            reply = self.client.chat.completions.create(
                model=self.name,
                messages=chat,
                temperature=settings.temperature,
                top_p=settings.top_p,
                seed=settings.seed + i,
                max_completion_tokens=settings.max_tokens,
                reasoning_effort="low",
                include_reasoning=False,
            )
            choice, usage = reply.choices[0], reply.usage
            answers.append(
                Answer(
                    choice.message.content or "",
                    usage.prompt_tokens,
                    usage.completion_tokens,  # hidden reasoning is billed too, and it is counted here
                    choice.finish_reason != "length",
                    time.perf_counter() - start,
                )
            )
        return answers


class OllamaModel:
    """Model served by Ollama on this computer. Loading time is kept apart from answering time."""

    def __init__(self, name: str = "llama3.1", host: str | None = None, **client_options) -> None:
        from ollama import Client

        self.name = name
        self.client = Client(host=host, **client_options)

    def about(self) -> dict[str, str]:
        found = next(model for model in self.client.list().models if model.model.split(":latest")[0] == self.name)
        return {"weights": f"ollama {self.name}", "revision": found.digest, "numbers": found.details.quantization_level}

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]:
        answers = []
        for i, chat in enumerate(chats):
            start = time.perf_counter()
            reply = self.client.chat(
                model=self.name,
                messages=chat,
                format=json.loads(settings.schema) if settings.schema.startswith("{") else settings.schema or None,
                think=settings.think,
                options={
                    "temperature": settings.temperature,
                    "top_p": settings.top_p,
                    "top_k": settings.top_k,
                    "repeat_penalty": 1.0,
                    "seed": settings.seed + i,
                    "num_predict": settings.max_tokens,
                }
                | ({"num_ctx": settings.context} if settings.context else {}),
            )
            answers.append(
                Answer(
                    reply.message.content or "",
                    reply.prompt_eval_count or 0,
                    reply.eval_count or 0,
                    reply.done_reason != "length",
                    time.perf_counter() - start,
                    (reply.load_duration or 0) / 1e9,
                    reply.message.thinking or "",
                )
            )
        return answers
