"""Lab 4: four ways of asking, chosen on one part of the questions and measured on the other.

python labs/04_prompts/run.py      # uses the saved answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import collect, evaluate, prompts, report, stats
from promptlab import style as kz
from promptlab.tokens import PRICES

HERE = Path(__file__).parent
SMALL, LARGE = "qwen-0.5b", "qwen-1.5b"
MODELS = {SMALL: "Qwen2.5 0.5B", LARGE: "Qwen2.5 1.5B"}
SETS = {"problems": "word problems", "commands en": "English commands", "commands pl": "Polish commands"}
BASELINE = prompts.VARIANTS[0]
PRICED = "openai/gpt-oss-120b"  # only an example of a bill: the replies come from the small local models
PRICE = PRICES[PRICED]


def right(rows: list[dict], name: str, variant: str, part: str = "test") -> np.ndarray:
    return evaluate.table(evaluate.select(rows, part, set=name, variant=variant), evaluate.right)


def gap(second: np.ndarray, first: np.ndarray) -> dict:
    found = stats.difference(second, first)
    return found.as_dict() | {"within noise": found.within_noise}


def measure(rows: list[dict], name: str) -> dict:
    """Every variant on the test part, each compared with asking directly."""
    result = {}
    for variant in prompts.VARIANTS:
        table, chosen = right(rows, name, variant), evaluate.select(rows, "test", set=name, variant=variant)
        result[variant] = {
            "right": stats.interval(table).as_dict(),
            "unread": float(np.mean([evaluate.unread(row) for row in chosen])),
            "cut by the limit": float(np.mean([not row["finished"] for row in chosen])),
            "tokens in": float(np.mean([row["in"] for row in chosen])),
            "tokens out": float(np.mean([row["out"] for row in chosen])),
        }
        cost = PRICE.cost(result[variant]["tokens in"], result[variant]["tokens out"]) * 1000
        result[variant]["USD for 1000 questions"] = cost
        result[variant]["USD for 1000 right answers"] = cost / result[variant]["right"]["value"]
        if variant != BASELINE:
            result[variant]["against direct"] = gap(table, right(rows, name, BASELINE))
    return result


def choose(rows: list[dict], name: str) -> dict:
    """The best variant on the dev part, and what is left of its lead over the second one on the test part."""
    dev = {variant: float(right(rows, name, variant, "dev").mean()) for variant in prompts.VARIANTS}
    first, second = sorted(dev, key=dev.get, reverse=True)[:2]
    lead = gap(right(rows, name, first), right(rows, name, second))
    return {"on dev": dev, "chosen": first, "second": second, "lead on test": lead}


def looser_rule(rows: list[dict]) -> dict:
    """The main comparison once more, with the last number in a reply taken for its answer."""
    first, second = (
        evaluate.table(evaluate.select(rows, "test", set="problems", variant=v), evaluate.last_number_right)
        for v in (BASELINE, "steps")
    )
    return {BASELINE: float(first.mean()), "steps": float(second.mean()), "difference": gap(second, first)}


def again() -> dict:
    """Half of the test questions asked on the processor with other random numbers."""
    rows, result = collect.read("again", SMALL), {}
    for name in ("problems", "commands en"):
        first, second = right(rows, name, BASELINE), right(rows, name, "steps")
        result[name] = {
            "questions": len(first),
            BASELINE: float(first.mean()),
            "steps": float(second.mean()),
            "difference": gap(second, first),
        }
    return result


def main() -> None:
    answers = {SMALL: collect.read("prompts", SMALL), LARGE: collect.read("prompts_short", LARGE)}
    results = {model: {name: measure(rows, name) for name in SETS} for model, rows in answers.items()}
    choice = {name: choose(answers[SMALL], name) for name in SETS}
    sizes = {model: right(rows, "problems", BASELINE).shape for model, rows in answers.items()}
    report.save(
        HERE,
        {
            "temperature": collect.EVERYDAY,
            "questions of each kind": {model: size[0] for model, size in sizes.items()},
            "repeats": {model: size[1] for model, size in sizes.items()},
            "prices of": PRICED,
            "guessing one category": 1 / 8,
            "choice": choice,
            "results": results,
            "last number taken for the answer": {model: looser_rule(rows) for model, rows in answers.items()},
            "again on a processor": again(),
        },
    )
    draw(results, choice)


def draw(results: dict, choice: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.6), sharey=True, gridspec_kw={"wspace": 0.08})
    colors = dict(zip(MODELS, kz.SERIES, strict=False))
    for ax, (name, title) in zip(axes, SETS.items(), strict=True):
        for shift, model in ((-0.13, SMALL), (0.13, LARGE)):
            for place, variant in enumerate(prompts.VARIANTS):
                found = results[model][name][variant]["right"]
                filled = choice[name]["chosen"] == variant
                x = place + shift
                ax.plot([x, x], [found["low"] * 100, found["high"] * 100], color=colors[model], linewidth=2.5)
                ax.plot(x, found["value"] * 100, "o", color=colors[model], markersize=9 if filled else 7,
                        markerfacecolor=colors[model] if filled else kz.PAPER, markeredgewidth=2)  # fmt: skip
                ax.annotate(report.whole(found["value"]), (x, found["high"] * 100), xytext=(0, 4),
                            textcoords="offset points", ha="center", fontfamily=kz.MONO, fontsize=9)  # fmt: skip
        ax.set_xticks(range(4), ["direct", "examples", "steps", "examples\nand steps"], color=kz.INK)
        ax.set(xlim=(-0.5, 3.5), ylim=(0, 105), yticks=np.arange(0, 101, 20))
        ax.grid(axis="y")
        kz.tag(ax, title)
    axes[0].set_ylabel("right answers, %")
    for place, (model, label) in enumerate(MODELS.items()):
        axes[0].text(-0.4, 95 - 7 * place, label, color=colors[model], fontweight="semibold", va="center")
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.97)
    kz.save(fig, HERE / "figure.png")


TITLE = (
    "Steps help both models with arithmetic, examples help only the smaller one",
    "Temperature 0.7, 95% intervals. A filled dot marks the way chosen for the smaller model on other questions.",
)

if __name__ == "__main__":
    main()
