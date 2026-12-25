"""Small open models run with transformers. Weights are downloaded once, at a pinned version."""

from __future__ import annotations

import time
from collections.abc import Sequence
from dataclasses import dataclass

from promptlab.models import Answer, Chat, Settings


@dataclass(frozen=True)
class Weights:
    repo: str
    revision: str
    gguf: str | None = None  # name of the file when the weights are in the GGUF format
    tokenizer: tuple[str, str] | None = None  # another repository and version, when the weights come without one


WEIGHTS = {
    "qwen-0.5b": Weights("Qwen/Qwen2.5-0.5B-Instruct", "7ae557604adf67be50417f59c2c2f167def9a775"),
    "qwen-1.5b": Weights("Qwen/Qwen2.5-1.5B-Instruct", "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"),
    "bielik-1.5b": Weights(
        "speakleash/Bielik-1.5B-v3.0-Instruct-GGUF",
        "d3f43577b7b23c3e8a9671e1b35d26d74736277f",
        "Bielik-1.5B-v3.0-Instruct.Q8_0.gguf",
        ("speakleash/Bielik-1.5B-v3.0-Instruct-FP8-Dynamic", "9392d5165c964fa5482abc9e2e60a8bf0d7bc5ce"),
    ),
}


class LocalModel:
    """Answers many chats at once on the processor or on the graphics card of a Mac or a PC."""

    def __init__(self, name: str, device: str | None = None) -> None:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, GenerationConfig, PreTrainedTokenizerFast

        self.name, weights = name, WEIGHTS[name]
        self.device = device or best_device()
        extra = _gguf(weights) if weights.gguf else {}
        source, version = weights.tokenizer or (weights.repo, weights.revision)
        # The general class covers a repository where only the tokenizer files are taken.
        reader = PreTrainedTokenizerFast if weights.tokenizer else AutoTokenizer
        self.tokenizer = reader.from_pretrained(source, revision=version)
        self.tokenizer.padding_side = "left"
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        self.model = AutoModelForCausalLM.from_pretrained(
            weights.repo,
            revision=weights.revision,
            dtype=torch.float32 if self.device == "cpu" else torch.float16,
            **extra,
        )
        self.model.to(self.device).eval()
        # The file shipped with Qwen adds top-k 20, top-p 0.8 and a repetition penalty to every call.
        # An empty configuration leaves only the settings given in `ask`.
        ends = self.model.generation_config.eos_token_id
        ends = ends if isinstance(ends, list) else [ends]
        self.ends = sorted({token for token in [*ends, self.tokenizer.eos_token_id] if token is not None})
        self.model.generation_config = GenerationConfig(
            eos_token_id=self.ends, pad_token_id=self.tokenizer.pad_token_id
        )

    def about(self) -> dict[str, str]:
        """What has to be the same for the same answers."""
        import torch
        import transformers

        weights = WEIGHTS[self.name]
        return {
            "weights": weights.repo + (f"/{weights.gguf}" if weights.gguf else ""),
            "revision": weights.revision,
            "device": self.device,
            "numbers": str(self.model.dtype).removeprefix("torch."),
            "torch": torch.__version__,
            "transformers": transformers.__version__,
        }

    def encode(self, chats: Sequence[Chat]):
        texts = [self.tokenizer.apply_chat_template(c, tokenize=False, add_generation_prompt=True) for c in chats]
        return self.tokenizer(texts, return_tensors="pt", padding=True, add_special_tokens=False).to(self.device)

    def ask(self, chats: Sequence[Chat], settings: Settings) -> list[Answer]:
        import torch
        from transformers import GenerationConfig

        batch = self.encode(chats)
        sampling = {}
        if settings.temperature > 0:
            sampling = {"temperature": settings.temperature, "top_p": settings.top_p, "top_k": settings.top_k}
        config = GenerationConfig(
            max_new_tokens=settings.max_tokens,
            do_sample=settings.temperature > 0,
            repetition_penalty=1.0,
            eos_token_id=self.ends,
            pad_token_id=self.tokenizer.pad_token_id,
            **sampling,
        )
        torch.manual_seed(settings.seed)
        start = time.perf_counter()
        with torch.inference_mode():
            output = self.model.generate(**batch, generation_config=config)
        output = output[:, batch.input_ids.shape[1] :].tolist()
        # Time for one answer means something only when one question was asked.
        seconds = time.perf_counter() - start if len(chats) == 1 else None
        answers = []
        for tokens, mask in zip(output, batch.attention_mask, strict=True):
            end = next((i for i, token in enumerate(tokens) if token in self.ends), None)
            used = tokens if end is None else tokens[: end + 1]
            text = self.tokenizer.decode(used, skip_special_tokens=True).strip()
            answers.append(Answer(text, int(mask.sum()), len(used), end is not None, seconds))
        return answers

    def next_token(self, chat: Chat):
        """Scores (logits) of every possible first token of the answer."""
        import torch

        with torch.inference_mode():
            return self.model(**self.encode([chat])).logits[0, -1].float().cpu().numpy().astype("float64")

    def token_texts(self) -> list[str]:
        """The text of every token, cleaned in the same way as an answer."""
        size = self.model.config.vocab_size
        return [
            text.strip() for text in self.tokenizer.batch_decode([[i] for i in range(size)], skip_special_tokens=True)
        ]


def _gguf(weights: Weights) -> dict:
    """Extra arguments for a GGUF file.

    The Bielik file holds biases in attention and in the feed-forward layers, but its header does not mention them.
    transformers 5.27 then drops them without a word and the model writes random fragments of words.
    """
    from transformers import AutoConfig, GgufConfig

    config = AutoConfig.from_pretrained(weights.repo, revision=weights.revision, gguf_file=weights.gguf)
    config.attention_bias = config.mlp_bias = True
    return {"gguf_file": weights.gguf, "config": config, "quantization_config": GgufConfig(dequantize=True)}


def best_device() -> str:
    import torch

    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"
