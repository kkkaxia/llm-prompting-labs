"""Lab 2: comparing models on many questions, with the same settings, instead of one question and one reply.

python labs/02_models/run.py      # uses the saved answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import collect, evaluate, report, stats, texts
from promptlab import style as kz

HERE = Path(__file__).parent
SMALL, LARGE, BIELIK = "qwen-0.5b", "qwen-1.5b", "bielik-1.5b"
MODELS = {SMALL: "Qwen2.5 0.5B", LARGE: "Qwen2.5 1.5B", BIELIK: "Bielik v3 1.5B", "llama3.1": "Llama 3.1 8B"}
TASKS = {
    "problems": ("word problems", "steps"),
    "commands en": ("English commands", "direct"),
    "commands pl": ("Polish commands", "direct"),
}
PLANS = {SMALL: "prompts", LARGE: "prompts_short"}  # answers of lab 4, used again
LIMIT = (3, 4)  # sentences asked for


def answers(model: str, name: str) -> list[dict]:
    """The same 100 test questions for every model, three replies from the smallest one and two from the others."""
    rows = evaluate.select(collect.read(PLANS.get(model, "others"), model), "test", set=name, variant=TASKS[name][1])
    asked = {job.id for job in collect.others_plan() if job.set == name}
    return [row for row in rows if row["id"] in asked]


def accuracy(model: str) -> dict:
    result = {}
    for name in TASKS:
        rows = answers(model, name)
        right = stats.interval(evaluate.table(rows, evaluate.right)).as_dict()
        result[name] = right | {
            "unread": float(evaluate.table(rows, evaluate.unread).mean()),
            "tokens in": float(np.mean([row["in"] for row in rows])),
        }
    polish, english = (evaluate.table(answers(model, f"commands {k}"), evaluate.right) for k in ("pl", "en"))
    gap = stats.difference(polish, english)
    result["Polish against English"] = gap.as_dict() | {"within noise": gap.within_noise}
    return result


def one_question(name: str) -> dict:
    """What a comparison by one question and one reply would say about the small and the larger model."""
    first, second = (evaluate.table(answers(model, name), evaluate.right) for model in (SMALL, LARGE))
    gap = stats.difference(second, first)
    small, large = first.mean(axis=1), second.mean(axis=1)
    better, worse = float((large * (1 - small)).mean()), float((small * (1 - large)).mean())
    return {
        "larger model better": better,
        "both the same": 1 - better - worse,
        "smaller model better": worse,
        "difference on all questions": gap.as_dict() | {"within noise": gap.within_noise},
    }


def same_size() -> dict:
    """Bielik minus the Qwen model with as many parameters."""
    pairs = {name: [evaluate.table(answers(m, name), evaluate.right) for m in (BIELIK, LARGE)] for name in TASKS}
    pairs["3-4 sentences in Polish"] = [kept(m, "pl") for m in (BIELIK, LARGE)]
    gaps = {name: stats.difference(*pair) for name, pair in pairs.items()}
    return {name: gap.as_dict() | {"within noise": gap.within_noise} for name, gap in gaps.items()}


def sentences(model: str, language: str) -> np.ndarray:
    rows = evaluate.select(collect.read("explain", model), set=f"explain {language}")
    return evaluate.table(rows, lambda row: texts.sentences(row["text"]))


def kept(model: str, language: str) -> np.ndarray:
    counts = sentences(model, language)
    return (counts >= LIMIT[0]) & (counts <= LIMIT[1])


def length(model: str) -> dict:
    """Share of explanations that keep to 3-4 sentences, counted by code."""
    return {
        language: stats.interval(kept(model, language)).as_dict()
        | {"average": float(sentences(model, language).mean())}
        for language in ("pl", "en")
    }


def loading() -> dict:
    rows = collect.read("timing", "llama3.1")
    cold, warm = ([row for row in rows if row["loaded before"] is loaded] for loaded in (False, True))
    return {
        "rounds": len(cold),
        "seconds, model not loaded": float(np.median([row["seconds"] for row in cold])),
        "of that loading": float(np.median([row["loading"] for row in cold])),
        "seconds, model loaded": float(np.median([row["seconds"] for row in warm])),
        "range, not loaded": [min(row["seconds"] for row in cold), max(row["seconds"] for row in cold)],
        "range, loaded": [min(row["seconds"] for row in warm), max(row["seconds"] for row in warm)],
    }


def main() -> None:
    results = {model: accuracy(model) for model in MODELS}
    lengths = {model: length(model) for model in MODELS}
    report.save(
        HERE,
        {
            "questions of each kind": 100,
            "temperature": collect.EVERYDAY,
            "accuracy": results,
            "one question, one reply": {name: one_question(name) for name in TASKS},
            "Bielik against Qwen2.5 1.5B": same_size(),
            "3-4 sentences": lengths,
            "llama3.1 through Ollama": loading(),
        },
    )
    draw(results, lengths)


def draw(results: dict, lengths: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(1, 4, figsize=(13, 4.2), sharey=True, gridspec_kw={"wspace": 0.1})
    names = list(MODELS)
    panels = [(title, {m: results[m][name] for m in names}) for name, (title, _) in TASKS.items()]
    panels.append(("3-4 sentences kept", {m: lengths[m]["pl"] for m in names}))
    for ax, (title, found) in zip(axes, panels, strict=True):
        for place, model in enumerate(names):
            low, value, high = (found[model][k] * 100 for k in ("low", "value", "high"))
            label = report.whole(found[model]["value"])
            ax.barh(place, value, 0.56, color=kz.SERIES[0])
            ax.plot([low, high], [place, place], color=kz.INK, linewidth=1.2)
            ax.text(high + 3, place, label, va="center_baseline", fontfamily=kz.MONO, fontsize=10)
        ax.set(xlim=(0, 112), ylim=(len(names) - 0.5, -0.6), xticks=[0, 50, 100])
        ax.spines["left"].set_visible(False)
        kz.tag(ax, title)
    axes[0].set_yticks(range(len(names)), MODELS.values(), color=kz.INK, va="center_baseline")
    fig.text(0.5, -0.02, "share of replies, %", ha="center", color=kz.MUTED)
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.98)
    kz.save(fig, HERE / "figure.png")


TITLE = (
    "Of two models of the same size, each is better at something else",
    "100 questions of each kind and 10 explanations in Polish, temperature 0.7, 95% intervals.",
)

if __name__ == "__main__":
    main()
