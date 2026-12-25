"""Four ways to ask the same question: with or without worked examples, with or without steps."""

from __future__ import annotations

from promptlab.models import Chat
from promptlab.tasks import LABELS, Example

SYSTEM = "You are a helpful assistant."  # said openly, because Qwen adds its own sentence when this one is missing
VARIANTS = ("direct", "examples", "steps", "examples and steps")

PROBLEM = {
    False: "{text}\n\nReply with one line only, in this form:\nAnswer: <number>",
    True: "{text}\n\nSolve it step by step, one short line for each step. Then write the last line in this form:\n"
    "Answer: <number>",
}
_COMMAND = (
    "Which category does this voice command belong to?\nCategories: " + ", ".join(LABELS) + ".\nCommand: {text}\n\n"
)
COMMAND = {
    False: _COMMAND + "Reply with one line only, in this form:\nAnswer: <category>",
    True: _COMMAND + "First say in one short sentence what the user wants. Then write the last line in this form:\n"
    "Answer: <category>",
}


def build(kind: str, variant: str, example: Example, shots: list[Example]) -> Chat:
    """A chat for one example; `kind` is "problems" or "commands"."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant: {variant}")
    steps = "steps" in variant
    template = {"problems": PROBLEM, "commands": COMMAND}[kind][steps]
    chat = [{"role": "system", "content": SYSTEM}]
    for shot in shots if "examples" in variant else []:
        chat.append({"role": "user", "content": template.format(text=shot.text)})
        thinking = f"{shot.solution}\n" if steps else ""
        chat.append({"role": "assistant", "content": f"{thinking}Answer: {shot.answer}"})
    chat.append({"role": "user", "content": template.format(text=example.text)})
    return chat


# Open questions without one right answer. The first one comes from the coursework script of lab 1.
OPEN = {
    "slogan pl": "Wymyśl krótkie hasło reklamowe i dwuzdaniowy opis dla nowej kawiarni dla programistów.",
    "trip pl": "Zaproponuj plan jednodniowej wycieczki dla rodziny z dwójką dzieci. Napisz trzy zdania.",
    "robot pl": "Napisz początek opowiadania o robocie, który uczy się gotować. Trzy zdania.",
    "gift pl": "Wymyśl niedrogi prezent dla kogoś, kto lubi rośliny, i uzasadnij wybór w trzech zdaniach.",
    "slogan en": "Invent a short slogan and a two-sentence description for a new cafe for programmers.",
    "trip en": "Suggest a plan of a one-day trip for a family with two children. Write three sentences.",
    "robot en": "Write the beginning of a story about a robot that learns to cook. Three sentences.",
    "gift en": "Think of an inexpensive gift for somebody who likes plants and explain the choice in three sentences.",
}

# The instruction of the coursework comparison, with other terms in place of the transformer.
EXPLAIN = {
    "pl": "Wyjaśnij w 3-4 zdaniach, czym jest {term}. Użyj prostego języka, zrozumiałego dla studenta pierwszego roku "
    "informatyki.",
    "en": "Explain in 3-4 sentences what {term} is. Use simple language that a first-year computer science student "
    "understands.",
}
TERMS = {
    "pl": ["transformer w modelach językowych", "baza danych", "rekurencja", "system operacyjny", "sieć neuronowa",
           "szyfrowanie", "kompilator", "protokół HTTP", "wyszukiwanie binarne", "chmura obliczeniowa"],
    "en": ["a transformer in language models", "a database", "recursion", "an operating system", "a neural network",
           "encryption", "a compiler", "the HTTP protocol", "binary search", "cloud computing"],
}  # fmt: skip


def ask_plainly(text: str) -> Chat:
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}]
