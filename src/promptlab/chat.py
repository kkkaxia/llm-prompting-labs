"""What an application needs from a model: replies that come in pieces, and a memory of a limited length."""

from __future__ import annotations

import re
import time
from collections.abc import Callable, Iterator, Sequence

from promptlab.models import Answer, Chat, FakeModel, OllamaModel, Settings


class ChatModel(OllamaModel):
    """Ollama that also gives a reply piece by piece. After the last piece `last` holds the counts."""

    last: Answer | None = None
    first_piece: float | None = None  # seconds until something could be shown

    def stream(self, chat: Chat, settings: Settings) -> Iterator[str]:
        self.last = self.first_piece = None
        start, text = time.perf_counter(), ""
        options = {
            "temperature": settings.temperature,
            "top_p": settings.top_p,
            "top_k": settings.top_k,
            "repeat_penalty": 1.0,
            "seed": settings.seed,
            "num_predict": settings.max_tokens,
        }
        if settings.context:
            options["num_ctx"] = settings.context
        for piece in self.client.chat(model=self.name, messages=chat, stream=True, options=options):
            if piece.message.content:
                if self.first_piece is None:
                    self.first_piece = time.perf_counter() - start
                text += piece.message.content
                yield piece.message.content
            if piece.done:
                self.last = Answer(
                    text,
                    piece.prompt_eval_count or 0,
                    piece.eval_count or 0,
                    piece.done_reason != "length",
                    time.perf_counter() - start,
                    (piece.load_duration or 0) / 1e9,
                )


class FakeChatModel(FakeModel):
    """The same for tests: replies come from a function and are cut into words."""

    last: Answer | None = None
    first_piece: float | None = None

    def __init__(self, reply: Callable[[Chat, Settings], str], name: str = "fake") -> None:
        super().__init__(reply, name)
        self.asked: list[Chat] = []

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]:
        self.asked += chats
        return super().ask(chats, settings)

    def stream(self, chat: Chat, settings: Settings) -> Iterator[str]:
        answer = self.ask([chat], settings)[0]
        yield from re.findall(r"\S+\s*|\s+", answer.text)
        self.last, self.first_piece = answer, 0.0


def window(history: Chat, last: int | None) -> Chat:
    """The messages that are sent again with a new question: all of them, or only the last few.

    The history begins with a question, so a window that begins with a reply loses it.
    """
    if last is None:
        return list(history)
    cut = history[len(history) - last :] if 0 < last < len(history) else history if last else []
    return list(cut[1:] if cut and cut[0]["role"] == "assistant" else cut)


def installed() -> list[str]:
    """Names of the models that a running Ollama has. An empty list means that Ollama does not answer."""
    from ollama import Client

    try:
        return sorted(model.model.removesuffix(":latest") for model in Client().list().models)
    except Exception:  # no program at that address, or an answer that is not from Ollama
        return []
