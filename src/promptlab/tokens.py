"""Token counts from the real tokenizers, the hidden part added by a chat template, and the price of a request."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path

from promptlab.models import Chat

# Repository and version of tokenizer.json. All of them can be downloaded without an account.
TOKENIZERS = {
    "GPT-2": ("openai-community/gpt2", "607a30d783dfa663caf39e06633721c8d4cfcd7e"),
    "Qwen2.5": ("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775"),
    "gpt-oss": ("openai/gpt-oss-120b", "b5c939de8f754692c1647ca79fbf85e8c1e70f8a"),
    "Mistral Nemo": ("mistralai/Mistral-Nemo-Instruct-2407", "04d8a90549d23fc6bd7f642064003592df51e9b3"),
    "Bielik v3": ("speakleash/Bielik-1.5B-v3.0-Instruct-FP8-Dynamic", "9392d5165c964fa5482abc9e2e60a8bf0d7bc5ce"),
}


@dataclass(frozen=True)
class Price:
    """US dollars for a million tokens."""

    input: float
    output: float

    def cost(self, input_tokens: float, output_tokens: float) -> float:
        return (input_tokens * self.input + output_tokens * self.output) / 1_000_000


PRICES_READ = date(2026, 12, 24)
PRICES_SOURCE = "https://console.groq.com/docs/models"
PRICES = {
    "openai/gpt-oss-120b": Price(0.33, 0.71),
    "openai/gpt-oss-20b": Price(0.17, 0.36),
    "qwen/qwen3.8-27b": Price(0.80, 4.00),
}
COURSEWORK_PRICE = Price(0.15, 0.60)  # openai/gpt-oss-120b in the script from 2 December 2026


def load(name: str):
    """Tokenizer by its short name. Downloads one file on the first use."""
    from huggingface_hub import hf_hub_download
    from tokenizers import Tokenizer

    repo, revision = TOKENIZERS[name]
    return Tokenizer.from_file(hf_hub_download(repo, "tokenizer.json", revision=revision))


def count(tokenizer, texts: Sequence[str]) -> list[int]:
    """Tokens of the bare texts, without markers that a tokenizer may add at the start."""
    return [len(item.ids) for item in tokenizer.encode_batch(list(texts), add_special_tokens=False)]


@lru_cache
def _gpt_oss_template():
    from huggingface_hub import hf_hub_download
    from jinja2.sandbox import ImmutableSandboxedEnvironment

    repo, revision = TOKENIZERS["gpt-oss"]
    environment = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True)
    path = hf_hub_download(repo, "chat_template.jinja", revision=revision)
    return environment.from_string(Path(path).read_text(encoding="utf-8"))


def gpt_oss_request(chat: Chat, reasoning: str = "low", today: date = PRICES_READ) -> str:
    """The full text that gpt-oss receives for a chat, built with its published template."""
    return _gpt_oss_template().render(
        messages=chat, add_generation_prompt=True, reasoning_effort=reasoning, strftime_now=today.strftime
    )
