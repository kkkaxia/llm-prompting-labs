"""Lab 10: does an assistant answer from the notes, does it admit a gap in them, and what does it remember.

python labs/10_study_assistant/run.py      # uses the saved replies, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import collect, gather, groups, notes, report
from promptlab import style as kz

HERE = Path(__file__).parent
MODELS = {"llama3.1": "Llama 3.1 8B", "gemma3:1b": "Gemma 3 1B"}
QUESTIONS = {question.id: question for question in notes.questions()}
FACTS = {fact["id"]: fact for fact in notes.conversations()["facts"]}
SIZES = ((40, 10), (80, 20), (160, 40))
ADDED = "search with added words"


def answerable(rows: list[dict], yes: bool = True) -> list[dict]:
    return [row for row in rows if QUESTIONS[row["id"]].answerable == yes]


def outcome(row: dict) -> str:
    return notes.grade(row["text"], QUESTIONS[row["id"]].accepted)


def is_(result: str):
    return lambda row: outcome(row) == result


def measure_search() -> dict:
    """How often a fragment with the answer is among the first ones. No model takes part in this."""
    known, result = answerable([{"id": name} for name in QUESTIONS]), {}
    for label, pieces in (("whole words", notes.by_words), ("groups of four letters", notes.by_letters)):
        result[label] = {}
        for size, overlap in SIZES:
            index = notes.index(size, overlap, pieces)
            result[label][str(size)] = {"fragments": len(index.fragments)} | {
                form: {
                    str(count): float(
                        np.mean([_hit(index.find(_text(QUESTIONS[r["id"]], form), count), r) for r in known])
                    )
                    for count in (1, 3, 5)
                }
                for form in ("same words", "other words")
            }
    return result


def _text(question: notes.Question, form: str) -> str:
    return question.text if form == "same words" else question.other_words


def _hit(found: list, row: dict) -> bool:
    return any(notes.holds(fragment, QUESTIONS[row["id"]]) for fragment, _ in found)


def measure_answers(rows: list[dict], words: list[dict], widened: list[dict]) -> dict:
    groups_of_rows = {
        (way, form): [row for row in rows if row["way"] == way and row["form"] == form]
        for way in notes.WAYS
        for form in ("same words", "other words")
        if not (way == "without notes" and form == "other words")
    }
    result, found = {"in the notes": {}, "not in the notes": {}}, {}
    for (way, form), chosen in groups_of_rows.items():
        inside, name = answerable(chosen), f"{way}, {form}"
        result["in the notes"][name] = _outcomes(inside)
        found[name] = groups.means(inside, "id", is_(notes.RIGHT))
        if form == "same words":
            result["not in the notes"][way] = _outcomes(answerable(chosen, False))
    result["in the notes"][f"{ADDED}, other words"] = _outcomes(widened)
    found[ADDED] = groups.means(widened, "id", is_(notes.RIGHT))

    default = notes.default_index()
    hits = {name: _hit(default.find(QUESTIONS[name].other_words), {"id": name}) for name in found[ADDED]}
    wider = groups.means(
        words, "id", lambda row: _hit(notes.widened(_text(QUESTIONS[row["id"]], ""), row["text"]), row)
    )
    asked = groups_of_rows["search", "other words"]
    result["other words"] = {
        "fragment found": float(np.mean(list(hits.values()))),
        "fragment found with added words": float(np.mean(list(wider.values()))),
        "gain in found fragments": groups.difference(wider, {k: float(v) for k, v in hits.items()}).verdict(),
        "gain in right answers": groups.difference(found[ADDED], found["search, other words"]).verdict(),
        "when found": _outcomes([row for row in asked if hits[row["id"]]]),
        "when not found": _outcomes([row for row in asked if not hits[row["id"]]]),
    }
    result["all notes against search, same words"] = groups.difference(
        found["all notes, same words"], found["search, same words"]
    ).verdict()
    result["all notes against search, other words"] = groups.difference(
        found["all notes, other words"], found["search, other words"]
    ).verdict()
    return result


def _outcomes(rows: list[dict]) -> dict:
    results = (notes.RIGHT, notes.INVENTED, notes.REFUSED)
    return {name: groups.interval(rows, "id", is_(name)).as_dict() for name in results} | {
        "questions": len({row["id"] for row in rows}),
        "tokens in": float(np.mean([row["in"] for row in rows])),
    }


def recall(row: dict) -> str:
    return notes.grade(row["text"], FACTS[row["id"]]["accepted"], notes.UNTOLD)


def measure_memory(rows: list[dict]) -> dict:
    result = {}
    for memory in notes.MEMORIES:
        result[memory] = {}
        for distance in notes.DISTANCES:
            chosen = [row for row in rows if row["memory"] == memory and row["distance"] == distance]
            result[memory][str(distance)] = {
                name: groups.interval(chosen, "id", lambda row, name=name: recall(row) == name).as_dict()
                for name in (notes.RIGHT, notes.INVENTED, notes.REFUSED)
            } | {"tokens in": float(np.mean([row["in"] for row in chosen]))}
    return result


def measure_stream() -> dict:
    rows = collect.read("10_stream", "llama3.1")
    first, whole = (np.array([row[name] for row in rows]) for name in ("first", "seconds"))
    return {
        "replies": len(rows),
        "first words, median": float(np.median(first)),
        "whole reply, median": float(np.median(whole)),
        "first words, slowest": float(first.max()),
        "tokens in a reply": float(np.mean([row["out"] for row in rows])),
    }


def main() -> None:
    answers = {
        model: measure_answers(*(gather.read(plan, model) for plan in ("10_questions", "10_words", "10_widened")))
        for model in MODELS
    }
    results = {
        "questions in the notes": sum(q.answerable for q in QUESTIONS.values()),
        "questions not in the notes": sum(not q.answerable for q in QUESTIONS.values()),
        "repeats": notes.REPEATS,
        "words in the notes": sum(len(text.split()) for text in notes.notes().values()),
        "search": measure_search(),
        "answers": answers,
        "facts": len(FACTS),
        "memory": {model: measure_memory(gather.read("10_memory", model)) for model in MODELS},
        "stream": measure_stream(),
    }
    report.save(HERE, results)
    draw(results)


ROWS = {
    "without notes, same words": "no notes",
    "search, same words": "search,\nwords of the notes",
    "search, other words": "search,\nother words",
    f"{ADDED}, other words": "other words,\nmodel adds some",
    "all notes, other words": "other words,\nall notes sent",
}


def draw(results: dict) -> None:
    kz.use()
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 5), gridspec_kw={"wspace": 0.12, "width_ratios": [1.25, 1]})
    for shift, (model, label), color in zip((-0.14, 0.14), MODELS.items(), kz.SERIES, strict=False):
        for place, row in enumerate(ROWS):
            found = results["answers"][model]["in the notes"][row]["right"]
            left.plot([place + shift] * 2, [found["low"] * 100, found["high"] * 100], color=color, linewidth=3)
            left.plot(place + shift, found["value"] * 100, "o", color=color, markersize=9)
            left.annotate(report.whole(found["value"]), (place + shift, found["high"] * 100), xytext=(0, 5),
                          textcoords="offset points", ha="center", fontfamily=kz.MONO, fontsize=9.5)  # fmt: skip
        left.text(-0.4, 103 - 7 * list(MODELS).index(model), label, color=color, fontweight="semibold", va="center")
    left.set_xticks(range(len(ROWS)), ROWS.values(), color=kz.INK, fontsize=10)
    left.set(xlim=(-0.5, len(ROWS) - 0.5), ylim=(-4, 110), yticks=range(0, 101, 20), ylabel="%")
    left.grid(axis="y")
    kz.tag(left, "right answers from the notes")

    colors = dict(zip(notes.MEMORIES, (kz.SERIES[1], kz.SERIES[2], kz.SERIES[0]), strict=True))
    places = range(len(notes.DISTANCES))
    for memory, color in colors.items():
        found = results["memory"]["llama3.1"][memory]
        right.plot(places, [found[str(d)]["right"]["value"] * 100 for d in notes.DISTANCES], "o-", color=color)
    sent = {memory: results["memory"]["llama3.1"][memory]["8"]["tokens in"] for memory in notes.MEMORIES}
    for memory, height in zip(notes.MEMORIES, LABELS, strict=True):
        right.text(4, height, f"{memory}: {sent[memory]:.0f} tokens", color=colors[memory], ha="right", fontsize=10.5)
    right.set_xticks(places, notes.DISTANCES, color=kz.INK)
    right.set(ylim=(-4, 110), yticks=range(0, 101, 20), xlabel="exchanges between the fact and the question")
    right.grid(axis="y")
    kz.tag(right, "facts remembered, Llama 3.1 8B")
    kz.heading(fig, *TITLE, x=left.get_position().x0, y=0.97)
    kz.save(fig, HERE / "figure.png")


LABELS = (6, 82, 90)
TITLE = (
    "Search misses most answers when the question uses other words than the notes",
    "Temperature 0.7, 95% intervals. Tokens: sent after eight exchanges. "
    "The lines of the pinned note and the whole conversation overlap.",
)

if __name__ == "__main__":
    main()
