"""Lab 5: what top-p, top-k, a seed, a budget for reasoning and a JSON schema really do.

python labs/05_sampling/run.py      # uses the saved answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import evaluate, gather, report, sampling, stats, tasks
from promptlab import style as kz

HERE = Path(__file__).parent
SMALL, LARGE, THINKER = "qwen2.5:0.5b", "qwen2.5:1.5b", "qwen3:1.7b"
NAMES = {SMALL: "Qwen2.5 0.5B", LARGE: "Qwen2.5 1.5B"}
PROBLEMS = {e.id: e for e in tasks.problems("test")}
COMMANDS = {e.id: e for e in tasks.commands("test", "en")}
BUDGETS = (64, 128, 256, 512, 1024, 2048, sampling.THOUGHT)


def number(row: dict) -> str | None:
    return tasks.read_number(row["text"], row["finished"])


def solved(row: dict) -> bool:
    return number(row) == PROBLEMS[row["id"]].answer


def table(rows: list[dict], value=solved, **fields) -> np.ndarray:
    return evaluate.table([row for row in rows if all(row[k] == v for k, v in fields.items())], value)


def gap(second: np.ndarray, first: np.ndarray) -> dict:
    return stats.difference(second, first).verdict()


def first_tokens() -> dict:
    """Drawn first tokens against the chances computed from the scores of the model."""
    result = {}
    for name, settings in sampling.FIRST.items():
        far, luck, beyond, outside, draws, hot, cold = [], [], 0, 0, 0, [], 0
        for row in (r for r in gather.read("05_first", LARGE) if r["limits"] == name):
            chances, drawn = row["chances"], row["drawn"]
            total = sum(drawn.values())
            expected = sampling.limited(chances, settings)
            if name == "no limit":  # Ollama shows twenty tokens, all others are counted as one
                drawn = {token: count for token, count in drawn.items() if token in chances}
                expected, drawn["others"] = dict(chances), total - sum(drawn.values())
                expected["others"] = max(0.0, 1 - sum(chances.values()))
            usual, limit = sampling.distance_by_luck(expected, total)
            far.append(sampling.distance(expected, drawn))
            luck.append(usual)
            beyond += far[-1] > limit
            draws += total
            outside += sum(count for token, count in drawn.items() if token not in expected)
            if settings.top_p < 1 and settings.temperature != 1:  # the same limits applied after the temperature
                heated = sampling.heated(chances, settings.temperature)
                other = sampling.kept(heated, settings.top_p)
                hot.append(1 - sum(heated[t] for t in other if t in expected) / sum(heated[t] for t in other))
                cold += sum(count for token, count in drawn.items() if token not in other)
        result[name] = {
            "draws": draws,
            "draws outside the limit": outside,
            "distance": float(np.mean(far)),
            "distance by luck": float(np.mean(luck)),
            "questions further than luck allows": beyond,
        }
        if hot:
            result[name]["if the temperature came first"] = {
                "share of draws outside": float(np.mean(hot)),
                "draws outside its own limit": cold,
            }
    rows = [row for row in gather.read("05_first", LARGE) if row["limits"] == "no limit"]
    moved = [abs(chance - row["chances of a new question"].get(token, chance))
             for row in rows for token, chance in row["chances"].items()]  # fmt: skip
    result["comparisons"] = {
        "all": sum(len(rows) for _ in sampling.FIRST),
        "further than luck allows": sum(found["questions further than luck allows"] for found in result.values()),
    }
    return result | {"questions": len(rows), "largest change of a chance when the question is repeated": max(moved)}


def limits() -> dict:
    rows, result = gather.read("05_limits", LARGE), {}
    for name in sampling.LIMITS:
        found = table(rows, limits=name)
        result[name] = {
            "right": stats.interval(found).as_dict(),
            "cut by the limit": float(table(rows, lambda row: not row["finished"], limits=name).mean()),
        }
        base = name.split(",")[0] + ", no limit"
        if name != base:
            result[name]["against no limit"] = gap(found, table(rows, limits=base))
    warm = "0.7, no limit"
    for name in ("1.5, top-p 0.9", "1.5, top-k 40"):
        result[name]["against 0.7"] = gap(table(rows, limits=name), table(rows, limits=warm))
    return result


def seeds() -> dict:
    rows = {(row["way"], row["id"]): row for row in gather.read("05_seed", LARGE)}
    ways = [way for way in dict.fromkeys(way for way, _ in rows) if way != "first"]
    questions = [name for way, name in rows if way == "first"]
    result = {"questions": len(questions), "right at first": sum(solved(rows["first", q]) for q in questions)}
    for way in ways:
        pairs = [(rows[way, q], rows["first", q]) for q in questions]
        result[way] = {
            "same text": sum(a["text"] == b["text"] for a, b in pairs),
            "same answer": sum(number(a) == number(b) for a, b in pairs),
            "right": sum(solved(a) for a, _ in pairs),
        }
    return result


def thinking() -> dict:
    rows = gather.read("05_thinking", THINKER)
    full = [row for row in rows if row["limit"] == sampling.THOUGHT]
    result = {"arms": {}, "budget": {}}
    for arm in sampling.ARMS:
        tokens = [row["out"] for row in full if row["arm"] == arm]
        result["arms"][arm] = {
            "right": stats.interval(table(full, arm=arm)).as_dict(),
            "tokens out": float(np.mean(tokens)),
            "median tokens out": float(np.median(tokens)),
        }
    for arm in list(sampling.ARMS)[1:]:
        base = table(full, arm="no reasoning")
        result["arms"][arm]["against no reasoning"] = gap(table(full, arm=arm), base)
    hidden, steps = (table(full, arm=arm) for arm in ("hidden reasoning", "steps in the reply"))
    result["hidden reasoning against steps"] = gap(hidden, steps)
    for budget in BUDGETS:  # a reply that needs more tokens than the budget would have been cut before its answer
        inside = {arm: table(full, lambda r, b=budget: r["out"] <= b, arm=arm) for arm in sampling.ARMS}
        right = {arm: table(full, lambda r, b=budget: r["out"] <= b and solved(r), arm=arm) for arm in sampling.ARMS}
        result["budget"][budget] = {
            arm: {"finished": float(inside[arm].mean()), "right": stats.interval(right[arm]).as_dict()}
            for arm in sampling.ARMS
        } | {"hidden reasoning against steps": gap(right["hidden reasoning"], right["steps in the reply"])}
    long = {r["id"]: r for r in full if r["arm"] == "hidden reasoning" and r["repeat"] == 0}
    short = [row for row in rows if row["limit"] == sampling.CHECKED]
    result["really asked with a limit"] = {
        "limit": sampling.CHECKED,
        "questions": len(short),
        "finished": sum(row["finished"] for row in short),
        "finished in the count": sum(row["out"] <= sampling.CHECKED for row in long.values()),
        "same outcome": sum(row["finished"] == (long[row["id"]]["out"] <= sampling.CHECKED) for row in short),
        "cut": sum(not row["finished"] for row in short),
        "cut and without any answer": sum(not row["finished"] and not row["text"] for row in short),
        "right": sum(solved(row) for row in short),
    }
    return result


def forms(model: str) -> dict:
    rows, result = gather.read("05_json", model), {}

    def share(form, test) -> np.ndarray:
        return table(rows, lambda row: test(row, sampling.parsed(row["text"], fences=True)), form=form)

    def category(row, value) -> bool:  # judged alone, also when the other field is spoiled
        return isinstance(value, dict) and value.get("category") == COMMANDS[row["id"]].answer

    def words(row, value) -> bool:
        return sampling.fits(value) and value["words"] == len(COMMANDS[row["id"]].text.split())

    for form in sampling.FORMS:
        result[form] = {
            "is JSON": float(table(rows, lambda row: sampling.parsed(row["text"]) is not None, form=form).mean()),
            "is JSON without the code fence": float(share(form, lambda row, value: value is not None).mean()),
            "fits the schema": stats.interval(share(form, lambda row, value: sampling.fits(value))).as_dict(),
            "right category": stats.interval(share(form, category)).as_dict(),
            "right number of words": stats.interval(share(form, words)).as_dict(),
            "both right": stats.interval(share(form, lambda *pair: category(*pair) and words(*pair))).as_dict(),
        }
    result["schema against the prompt, right category"] = gap(
        share("schema", category), share("asked in the prompt", category)
    )
    lengths = [len(COMMANDS[name].text.split()) for name in {row["id"] for row in rows}]
    result["always the most common number of words"] = max(map(lengths.count, lengths)) / len(lengths)
    return result


def main() -> None:
    results = {
        "first token": first_tokens(),
        "limits": limits(),
        "seed": seeds(),
        "reasoning": thinking(),
        "JSON": {model: forms(model) for model in NAMES},
    }
    report.save(HERE, results)
    draw(results)


def draw(results: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.9), gridspec_kw={"wspace": 0.24, "width_ratios": [1.15, 1.1, 1.15]})
    draw_limits(axes[0], results["limits"])
    draw_budget(axes[1], results["reasoning"]["budget"])
    draw_forms(axes[2], results["JSON"][SMALL])
    for ax in axes:
        ax.set(ylim=(0, 108), yticks=range(0, 101, 20))
        ax.grid(axis="y")
    axes[0].set_ylabel("share of replies, %")
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.93)
    kz.save(fig, HERE / "figure.png")


def dot(ax, x: float, found: dict, color: str, **options) -> None:
    ax.plot([x, x], [found["low"] * 100, found["high"] * 100], color=color, linewidth=2.5)
    ax.plot(x, found["value"] * 100, "o", color=color, markersize=8)
    ax.annotate(report.whole(found["value"]), (x, found["high"] * 100), xytext=(0, 4), textcoords="offset points",
                ha="center", fontfamily=kz.MONO, fontsize=9.5)  # fmt: skip


def draw_limits(ax, found: dict) -> None:
    names = ("no limit", "top-p 0.9", "top-k 40")
    for shift, heat, color in ((-0.12, "0.7", kz.SERIES[0]), (0.12, "1.5", kz.SERIES[1])):
        for place, name in enumerate(names):
            dot(ax, place + shift, found[f"{heat}, {name}"]["right"], color)
        ax.text(
            -0.35, 95 if heat == "0.7" else 88, f"temperature {heat}", color=color, fontweight="semibold", va="center"
        )
    ax.set_xticks(range(3), names, color=kz.INK)
    ax.set_xlim(-0.45, 2.45)
    kz.tag(ax, "word problems solved")


def draw_budget(ax, found: dict) -> None:
    looks = {"steps in the reply": (kz.SERIES[0], 64, 95), "hidden reasoning": (kz.SERIES[1], 64, 88)}
    for arm, (color, x, y) in looks.items():
        values = [found[budget][arm]["right"]["value"] * 100 for budget in BUDGETS]
        ax.plot(BUDGETS, values, "o-", color=color, markersize=6)
        ax.text(x, y, arm, color=color, fontweight="semibold", va="center")
    ax.set_xscale("log", base=2)
    ax.set_xticks(BUDGETS[:-1], [str(b) for b in BUDGETS[:-1]], color=kz.INK)
    ax.minorticks_off()
    ax.set_xlabel("limit of tokens for one reply")
    kz.tag(ax, "solved within a limit")


def draw_forms(ax, found: dict) -> None:
    for place, (words, color) in enumerate(
        (("has the asked form", kz.MUTED), ("right category", kz.SERIES[0]), ("right number of words", kz.SERIES[1]))
    ):
        ax.text(-0.42, 95 - 6 * place, words, color=color, fontweight="semibold", va="center")
    looks = {"fits the schema": kz.QUIET, "right category": kz.SERIES[0], "right number of words": kz.SERIES[1]}
    for shift, (what, color) in zip((-0.27, 0, 0.27), looks.items(), strict=True):
        values = [found[form][what]["value"] * 100 for form in sampling.FORMS]
        ax.bar(np.arange(3) + shift, values, 0.25, color=color)
        for place, value in enumerate(values):
            ax.text(
                place + shift, value + 1.5, report.whole(value / 100), ha="center", fontfamily=kz.MONO, fontsize=9.5
            )
    ax.set_xticks(range(3), ["asked in\nthe prompt", "JSON mode", "schema"], color=kz.INK)
    kz.tag(ax, "replies in json")


TITLE = (
    "Top-p repairs a high temperature, reasoning needs room, a schema forces only the form",
    "Ollama. Left: Qwen2.5 1.5B, 95% intervals. Middle: Qwen3 1.7B. Right: Qwen2.5 0.5B, commands in JSON.",
)

if __name__ == "__main__":
    main()
