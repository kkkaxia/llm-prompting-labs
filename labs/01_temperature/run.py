"""Lab 1: what temperature does to the sameness, the vocabulary and the correctness of answers.

python labs/01_temperature/run.py      # uses the saved answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import ListedColormap

from promptlab import collect, evaluate, prompts, report, stats, tasks, texts
from promptlab import style as kz

HERE = Path(__file__).parent
MODELS = {"qwen-0.5b": "temperature", "qwen-1.5b": "temperature_short"}  # ten and four repeats
MAIN = "qwen-0.5b"
KINDS = ("commands en", "problems", "open")  # one-word answer, worked solution, no single right answer
WORDS = 100  # drawn from all replies to a question before counting different words
CUT = "1.5, Ollama limits"


def sameness(rows: list[dict], value) -> float:
    """Average chance that two repeats of a question are the same."""
    by_question: dict[str, list] = {}
    for row in rows:
        by_question.setdefault(row["id"], []).append(value(row))
    return float(np.mean([stats.agreement(found) for found in by_question.values()]))


def measure(rows: list[dict], kind: str) -> dict:
    """Everything about one kind of question at one temperature."""
    result = {"same text": sameness(rows, lambda row: row["text"])}
    if kind != "open":
        found = evaluate.table(rows, evaluate.right)
        result["right"] = stats.interval(found).as_dict()
        result["unread"] = float(evaluate.table(rows, evaluate.unread).mean())
        result["cut by the limit"] = float(np.mean([not row["finished"] for row in rows]))
        # Two replies without a readable answer count as the same only when their texts are the same.
        result["same answer"] = sameness(rows, lambda row: evaluate.read(row) or ("unread", row["text"]))
        return result
    replies = {name: [row["text"] for row in rows if row["id"] == name] for name in prompts.OPEN}
    result["different words"] = float(np.mean([texts.distinct_words(found, WORDS) for found in replies.values()]))
    return result


def one_model(model: str) -> dict:
    rows = collect.read(MODELS[model], model)
    settings = {f"{t:g}": {"temperature": t, "sampling": collect.OPEN_SAMPLING} for t in (0.0, *collect.TEMPERATURES)}
    if evaluate.select(rows, sampling=collect.CUT_SAMPLING):
        settings[CUT] = {"temperature": 1.5, "sampling": collect.CUT_SAMPLING}
    result = {
        kind: {name: measure(evaluate.select(rows, set=kind, **chosen), kind) for name, chosen in settings.items()}
        for kind in KINDS
    }
    for kind in ("commands en", "problems"):
        right = {
            name: evaluate.table(evaluate.select(rows, set=kind, **chosen), evaluate.right)
            for name, chosen in settings.items()
        }
        pairs = {
            "0.7 against 0": ("0.7", "0"),
            "1.5 against 0": ("1.5", "0"),
            "limits against none at 1.5": (CUT, "1.5"),
        }
        for name, (second, first) in pairs.items():
            if second not in right:
                continue
            gap = stats.difference(right[second], right[first])
            result[kind][name] = gap.verdict()
    return result


def falls() -> dict:
    """Does the smaller model lose more than the larger one? The loss of both on the same questions, subtracted."""
    result = {}
    for kind in ("commands en", "problems"):
        change = {}
        for model, plan in MODELS.items():
            rows = evaluate.select(collect.read(plan, model), set=kind, sampling=collect.OPEN_SAMPLING)
            means = {
                t: evaluate.table(evaluate.select(rows, temperature=t), evaluate.right).mean(axis=1, keepdims=True)
                for t in (0.0, 0.7, 1.5)
            }
            change[model] = {t: means[t] - means[0.0] for t in (0.7, 1.5)}
        small, large = change.values()
        gaps = {f"{t:g} against 0": stats.difference(small[t], large[t]) for t in small}
        result[kind] = {name: gap.verdict() for name, gap in gaps.items()}
    return result


def first_tokens(model: str) -> dict:
    """Chance of two equal first tokens: computed from the scores and counted in 200 drawn answers."""
    rows = collect.read("first_tokens", model)
    drawn = np.array([stats.agreement(row["drawn"]) for row in rows])
    expected = np.array([row["expected"] for row in rows])
    temperatures = np.array([row["temperature"] for row in rows])
    return {
        "questions": len({row["question"] for row in rows}),
        "draws": len(rows[0]["drawn"]),
        "largest gap": float(np.abs(drawn - expected).max()),
        "mean gap": float(np.abs(drawn - expected).mean()),
        "expected": {f"{t:g}": float(expected[temperatures == t].mean()) for t in collect.TEMPERATURES},
        "drawn": {f"{t:g}": float(drawn[temperatures == t].mean()) for t in collect.TEMPERATURES},
    }


def temperature_zero() -> dict:
    """Is an answer at temperature 0 always the same? One hundred problems asked in four ways."""
    usual = {row["id"]: row for row in collect.read("greedy", "qwen-0.5b")}
    result = {"problems": len(usual)}
    for folder, name in (("twice", "asked again"), ("alone", "asked one by one"), ("cpu", "on the processor")):
        other = {row["id"]: row for row in collect.read("greedy", "qwen-0.5b", collect.ANSWERS / folder)}
        assert other.keys() == usual.keys()
        result[name] = {
            "same text": sum(usual[key]["text"] == other[key]["text"] for key in usual),
            "changed text": sum(usual[key]["text"] != other[key]["text"] for key in usual),
            "same answer": sum(evaluate.read(usual[key]) == evaluate.read(other[key]) for key in usual),
            "right": sum(evaluate.right(row) for row in other.values()),
        }
    result["right"] = sum(evaluate.right(row) for row in usual.values())
    return result


def main() -> None:
    results = {model: one_model(model) for model in MODELS}
    report.save(
        HERE,
        {
            "questions": {
                kind: len({r["id"] for r in evaluate.select(collect.read("temperature", MAIN), set=kind)})
                for kind in KINDS
            },
            "all questions": len({r["id"] for r in collect.read("temperature", MAIN)}),
            "repeats": {model: 4 if plan.endswith("short") else 10 for model, plan in MODELS.items()},
            "words drawn for a question": WORDS,
            "first token": first_tokens(MAIN),
            "temperature 0": temperature_zero(),
            "change of the smaller model minus change of the larger one": falls(),
            "results": results,
        },
    )
    draw(results)
    draw_replies()


def draw(results: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(
        2, 2, figsize=(12.5, 7.2), sharex=True, sharey=True, gridspec_kw={"wspace": 0.07, "hspace": 0.28}
    )
    heat = (0.0, *collect.TEMPERATURES)
    for column, (kind, title) in enumerate((("commands en", "one-word answer"), ("problems", "worked solution"))):
        above, below = axes[:, column]
        for model, color in zip(MODELS, kz.SERIES, strict=False):
            found = [results[model][kind][f"{t:g}"] for t in heat]
            above.plot(heat, [f["same answer"] * 100 for f in found], "o-", color=color)
            low, middle, high = ([f["right"][end] * 100 for f in found] for end in ("low", "value", "high"))
            below.fill_between(heat, low, high, color=color, alpha=0.15, linewidth=0)
            below.plot(heat, middle, "o-", color=color)
        cut = results[MAIN][kind][CUT]["right"]["value"] * 100
        below.plot(1.5, cut, "o", color=kz.SERIES[0], markerfacecolor=kz.PAPER, markeredgewidth=2)
        kz.tag(above, f"{title}: same")
        kz.tag(below, f"{title}: right")
        below.set_xlabel("temperature")
        for ax in (above, below):
            ax.set(xticks=heat, xlim=(-0.05, 1.58), ylim=(-3, 105), yticks=[0, 25, 50, 75, 100])
            ax.set_xticklabels(["0", "0.3", "0.7", "1.0", "1.5"])
            ax.grid(axis="y")
    axes[0, 0].set_ylabel("two replies agree, %")
    axes[1, 0].set_ylabel("right answers, %")
    for place, (label, color) in enumerate(zip(("Qwen2.5 0.5B", "Qwen2.5 1.5B"), kz.SERIES, strict=False)):
        axes[0, 0].text(0.02, 22 - 13 * place, label, color=color, fontweight="semibold", va="center")
    kz.heading(fig, *TITLE, x=axes[0, 0].get_position().x0, y=0.93)
    kz.save(fig, HERE / "figure.png")


def draw_replies() -> None:
    """Every reply to a problem as one square: a column of 40 problems for each of the ten repeats."""
    rows = evaluate.select(collect.read(MODELS[MAIN], MAIN), set="problems", sampling=collect.OPEN_SAMPLING)
    grades = [tasks.RIGHT, tasks.WRONG, tasks.UNREAD]
    colors = [kz.SERIES[2], kz.SERIES[1], kz.QUIET]
    fig, axes = plt.subplots(1, 5, figsize=(12.5, 7.4), gridspec_kw={"wspace": 0.12})
    for ax, heat in zip(axes, (0.0, *collect.TEMPERATURES), strict=True):
        found = evaluate.select(rows, temperature=heat)
        table = evaluate.table(found, lambda row: grades.index(evaluate.grade(row)))
        # The same order of problems in every panel: most often solved at temperature 0 on top.
        if heat == 0:
            order = np.argsort([(line > 0).sum() for line in table], kind="stable")
        ax.pcolormesh(table[order], cmap=ListedColormap(colors), vmin=-0.5, vmax=2.5, edgecolor=kz.PAPER, linewidth=1.5)
        ax.set(ylim=(len(table), 0), xticks=[], yticks=[])
        for side in ("left", "bottom"):
            ax.spines[side].set_visible(False)
        kz.tag(ax, f"temperature {heat:g}")
    for x, grade, color in zip((0.125, 0.2, 0.285), ("right", "wrong", "no clear answer"), colors, strict=True):
        fig.text(x, 0.07, "■", color=color, fontsize=14, va="center", fontfamily="DejaVu Sans")
        fig.text(x + 0.015, 0.07, grade, color=kz.INK, va="center")
    title = "A higher temperature mixes right and wrong replies to the same problem"
    kz.heading(
        fig, title, "Qwen2.5 0.5B, 40 problems from top to bottom, ten replies to each side by side.", x=0.125, y=0.95
    )
    kz.save(fig, HERE / "replies.png")


TITLE = (
    "The smaller model sorts worse already at 0.7, long solutions of both fail at 1.5",
    "95% intervals. Open dots: the smaller model with the limits that Ollama adds by itself.",
)

if __name__ == "__main__":
    main()
