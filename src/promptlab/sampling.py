"""Lab 5: limits on the choice of a token, a fixed seed, a budget for reasoning, and replies forced into JSON."""

from __future__ import annotations

import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping
from pathlib import Path

import numpy as np

from promptlab import collect, prompts, tasks
from promptlab.gather import Request, folder_name, line
from promptlab.models import Settings

# Questions with many acceptable first words, so that the limits have something to cut.
ONE_WORD = (
    "Name one fruit. Reply with one word.",
    "Name one animal. Reply with one word.",
    "Name one city in Europe. Reply with one word.",
    "Name one sport. Reply with one word.",
    "Name one vegetable. Reply with one word.",
    "Name one musical instrument. Reply with one word.",
    "Name one tool from a workshop. Reply with one word.",
    "Name one drink. Reply with one word.",
    "Name one piece of furniture. Reply with one word.",
    "Pick a number from 1 to 20. Reply with the number only.",
)
SHOWN = 20  # Ollama shows the chances of at most twenty tokens
DRAWS = 300
FIRST = {
    "no limit": Settings(temperature=1.0),
    "top-k 5": Settings(temperature=1.0, top_k=5),
    "top-p 0.5": Settings(temperature=1.0, top_p=0.5),
    "top-p 0.8": Settings(temperature=1.0, top_p=0.8),
    "top-p 0.8, temperature 0.5": Settings(temperature=0.5, top_p=0.8),
    "top-p 0.8, temperature 1.5": Settings(temperature=1.5, top_p=0.8),
}

Chances = Mapping[str, float]


# What the limits should do, computed from the chances at temperature 1


def kept(chances: Chances, top_p: float = 1.0, top_k: int = 0) -> list[str]:
    """Tokens that stay: the `top_k` likeliest, then the fewest of them that together reach `top_p`."""
    order = sorted(chances, key=chances.get, reverse=True)
    order = order[:top_k] if top_k else order
    if top_p >= 1:
        return order
    share = np.cumsum([chances[token] for token in order]) / (sum(chances[t] for t in order) if top_k else 1)
    return order[: int(np.searchsorted(share, top_p)) + 1]


def heated(chances: Chances, temperature: float) -> dict[str, float]:
    """The same tokens at another temperature. Raising to 1/T is what dividing the scores by T does."""
    weights = {token: chance ** (1 / temperature) for token, chance in chances.items()}
    total = sum(weights.values())
    return {token: weight / total for token, weight in weights.items()}


def limited(chances: Chances, settings: Settings) -> dict[str, float]:
    """Chances after the limits, which are applied first, and the temperature, which comes last."""
    names = kept(chances, settings.top_p, settings.top_k)
    return heated({name: chances[name] for name in names}, settings.temperature)


def distance(expected: Chances, drawn: Mapping[str, int]) -> float:
    """Half of the summed differences between two sets of shares: 0 when equal, 1 when nothing is common."""
    total = sum(drawn.values())
    return sum(abs(expected.get(t, 0) - drawn.get(t, 0) / total) for t in {*expected, *drawn}) / 2


def distance_by_luck(expected: Chances, draws: int, rounds: int = 2000, seed: int = 0) -> tuple[float, float]:
    """The average distance and the one exceeded in 5 rounds of 100 when the tokens really come from `expected`."""
    chances = np.array(list(expected.values()))
    counts = np.random.default_rng(seed).multinomial(draws, chances / chances.sum(), size=rounds)
    found = np.abs(counts / draws - chances / chances.sum()).sum(axis=1) / 2
    return float(found.mean()), float(np.quantile(found, 0.95))


def first_tokens(model, folder: Path = collect.ANSWERS) -> None:
    """Saves the chances of the first token and how often each token was drawn with every limit."""
    options = {"repeat_penalty": 1.0, "num_predict": 1}

    def ask(question: str, settings: Settings, seed: int):
        limits = {"temperature": settings.temperature, "top_p": settings.top_p, "top_k": settings.top_k, "seed": seed}
        reply = model.client.chat(
            model=model.name,
            messages=prompts.ask_plainly(question),
            logprobs=True,
            top_logprobs=SHOWN,
            options=options | limits,
        )
        return reply.logprobs[0] if reply.logprobs else None

    rows = []
    for number, question in enumerate(ONE_WORD):
        # The second time Ollama takes the question from its memory, and the chances change a little. All draws below
        # are made in that way, so they are compared with the second chances.
        new, chances = (
            {token.token: round(float(np.exp(token.logprob)), 6) for token in ask(question, start, 0).top_logprobs}
            for start in (FIRST["no limit"], FIRST["no limit"])
        )
        for name, settings in FIRST.items():
            seeds = [collect._seed("05_first", number, name, i) for i in range(DRAWS)]
            found = [ask(question, settings, seed) for seed in seeds]
            # A piece of a character that is not complete yet comes without a token.
            drawn = Counter(token.token if token else "(no token)" for token in found)
            row = {"question": number, "limits": name, "chances": chances, "chances of a new question": new}
            rows.append(row | {"drawn": dict(drawn.most_common())})
        print(f"05_first {model.name}: question {number + 1} of {len(ONE_WORD)}", flush=True)
    file = collect.path("05_first", folder_name(model.name), folder)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.with_suffix(".about.json").write_text(json.dumps(model.about(), indent=2) + "\n", encoding="utf-8")
    file.write_text("".join(line(row) for row in rows), encoding="utf-8")


# Limits on long replies

LIMITS = {
    "0.7, no limit": Settings(temperature=0.7),
    "0.7, top-p 0.9": Settings(temperature=0.7, top_p=0.9),
    "0.7, top-k 40": Settings(temperature=0.7, top_k=40),
    "1.5, no limit": Settings(temperature=1.5),
    "1.5, top-p 0.9": Settings(temperature=1.5, top_p=0.9),
    "1.5, top-k 40": Settings(temperature=1.5, top_k=40),
}
LONGEST = 400


def problem_chat(example: tasks.Example, variant: str = "steps"):
    return prompts.build("problems", variant, example, [])


def _limit(settings: Settings, tokens: int) -> Settings:
    return Settings(settings.temperature, tokens, settings.top_p, settings.top_k)


def limits_plan(model: str, folder: Path) -> Iterator[Request]:
    for name, settings in LIMITS.items():
        for example in tasks.problems("test")[:100]:
            for repeat in range(2):
                key = {"limits": name, "id": example.id, "repeat": repeat}
                yield Request(key, problem_chat(example), _limit(settings, LONGEST))


# A fixed seed

SEED = 7


def seed_plan(model: str, folder: Path) -> Iterator[Request]:
    """The same question with the same seed in four situations, and with another seed for comparison."""
    settings, examples = Settings(temperature=0.7, max_tokens=LONGEST), tasks.problems("test")[:100]
    for example in examples:
        for way in ("first", "again at once"):
            yield Request({"way": way, "id": example.id}, problem_chat(example), settings, SEED, 1)
    for way, seed, at_once in (("again later", SEED, 1), ("four at a time", SEED, 4), ("another seed", SEED + 1, 1)):
        for example in examples:
            yield Request({"way": way, "id": example.id}, problem_chat(example), settings, seed, at_once)


# A budget for reasoning

THOUGHT = 3000  # tokens for the reasoning and the answer together
CHECKED = 512
ARMS = {"no reasoning": ("direct", False), "steps in the reply": ("steps", False), "hidden reasoning": ("direct", True)}


def thinking_plan(model: str, folder: Path) -> Iterator[Request]:
    for arm, (variant, think) in ARMS.items():
        for example in tasks.problems("test")[:60]:
            for repeat in range(2):
                settings = Settings(temperature=0.7, max_tokens=THOUGHT, think=think)
                # The seed comes from the question and the repeat, so the shorter run below begins in the same way.
                seed = collect._seed("05_thinking", arm, example.id, repeat)
                key = {"arm": arm, "limit": THOUGHT, "id": example.id, "repeat": repeat}
                yield Request(key, problem_chat(example, variant), settings, seed)
    for example in tasks.problems("test")[:60]:
        seed = collect._seed("05_thinking", "hidden reasoning", example.id, 0)
        settings = Settings(temperature=0.7, max_tokens=CHECKED, think=True)
        key = {"arm": "hidden reasoning", "limit": CHECKED, "id": example.id, "repeat": 0}
        yield Request(key, problem_chat(example, "direct"), settings, seed)


# Replies in JSON

JSON_PROMPT = (
    "Describe the voice command below as JSON with two fields.\n"
    '"category": one of ' + ", ".join(tasks.LABELS) + ".\n"
    '"words": the number of words in the command, a whole number. Words are separated by spaces.\n'
    "Command: {text}\n\nReply with the JSON only."
)
SCHEMA = {
    "type": "object",
    "properties": {"category": {"type": "string", "enum": list(tasks.LABELS)}, "words": {"type": "integer"}},
    "required": ["category", "words"],
    "additionalProperties": False,
}
FORMS = {"asked in the prompt": "", "JSON mode": "json", "schema": json.dumps(SCHEMA)}
_FENCE = re.compile(r"^\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*$", re.DOTALL)


def json_plan(model: str, folder: Path) -> Iterator[Request]:
    for form, schema in FORMS.items():
        for example in tasks.commands("test", "en")[:100]:
            for repeat in range(3):
                settings = Settings(temperature=0.7, max_tokens=120, schema=schema)
                chat = prompts.ask_plainly(JSON_PROMPT.format(text=example.text))
                yield Request({"form": form, "id": example.id, "repeat": repeat}, chat, settings)


def parsed(reply: str, fences: bool = False):
    """The value written in JSON, or None. With `fences` a reply inside a Markdown code block is accepted too."""
    found = _FENCE.match(reply) if fences else None
    try:
        return json.loads(found[1] if found else reply)
    except ValueError:
        return None


def fits(value) -> bool:
    """Does it follow SCHEMA? Written out by hand, so that the check does not rely on what is being checked."""
    return (
        isinstance(value, dict)
        and value.keys() == {"category", "words"}
        and value["category"] in tasks.LABELS
        and type(value["words"]) is int
    )


PLANS = {
    "05_limits": limits_plan,
    "05_seed": seed_plan,
    "05_thinking": thinking_plan,
    "05_json": json_plan,
}
