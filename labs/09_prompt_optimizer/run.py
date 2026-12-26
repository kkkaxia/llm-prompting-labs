"""Lab 9: is a prompt found by DSPy better than eight examples taken without any search?

python labs/09_prompt_optimizer/run.py      # uses the saved prompts and answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import evaluate, gather, optimizer, report, stats, tasks
from promptlab import style as kz

HERE = Path(__file__).parent
MODEL = "qwen2.5:0.5b"
KNOWN = {example.id: example.answer for example in tasks.commands("test", optimizer.LANGUAGE)}
SEARCHES = ("random search", "MIPROv2")
EXAMPLES = "8 random examples"
PLAIN, ONE_OF_EACH = "plain instruction", "plain, 1 example of each"
SAVED = {"by hand": PLAIN, "by hand, 8 examples": ONE_OF_EACH}  # how these prompts are called in the saved replies
FAMILIES = (PLAIN, "DSPy, no examples", ONE_OF_EACH, EXAMPLES, *SEARCHES)


def right(row: dict) -> bool:
    return optimizer.read(row["text"]) == KNOWN[row["id"]]


def replies() -> list[dict]:
    return [row | {"arm": SAVED.get(row["arm"], row["arm"])} for row in gather.read("09_test", MODEL)]


def tables() -> dict[str, np.ndarray]:
    """Questions x repeats for every arm. The order of the questions is the same in all of them."""
    rows = replies()
    names = dict.fromkeys(row["arm"] for row in rows)
    return {name: evaluate.table([row for row in rows if row["arm"] == name], right) for name in names}


def family(found: dict[str, np.ndarray], name: str) -> np.ndarray:
    """All four divisions of the examples side by side, or the one table when there was nothing to divide."""
    if name in found:
        return found[name]
    return np.hstack([found[f"{name} {number}"] for number in range(optimizer.SPLITS)])


def divisions(found: dict[str, np.ndarray]) -> dict:
    """What each single search adds to random examples from the same half of the labelled commands."""
    gains = {
        name: [float(found[f"{name} {n}"].mean() - found[f"{EXAMPLES} {n}"].mean()) for n in range(optimizer.SPLITS)]
        for name in SEARCHES
    }
    return {name: {"gains": gain, "smallest": min(gain), "largest": max(gain)} for name, gain in gains.items()}


def shown() -> dict[str, int]:
    """How many of the eight categories appear among the examples in each prompt."""
    chats = optimizer.arms(MODEL)
    return {
        SAVED.get(name, name): len(
            {optimizer.read(message["content"]) for message in chat if message["role"] == "assistant"}
        )
        for name, chat in chats.items()
    }


def searches() -> tuple[dict, list]:
    """Every tried prompt: its score during the search and its share of right answers on the test commands."""
    rows = gather.read("09_tried", MODEL)
    fresh: dict[tuple, list[bool]] = {}
    for row in rows:
        fresh.setdefault((row["optimizer"], row["split"], row["candidate"]), []).append(right(row))
    result, points = {}, []
    for name in SEARCHES:
        for number in range(optimizer.SPLITS):
            tried = [p for p in optimizer.programs(MODEL) if (p["optimizer"], p["split"]) == (name, number)]
            scores = [p["score"] for p in tried]
            test = [float(np.mean(fresh[name, number, p["candidate"]])) for p in tried]
            best = next(i for i, p in enumerate(tried) if p["chosen"])
            points.append((name, scores, test, best))
            result[f"{name} {number}"] = {
                "prompts": len(tried),
                "score of the chosen one": scores[best],
                "chosen one on test": test[best],
                "lead in the search": scores[best] - float(np.mean(scores)),
                "lead on test": test[best] - float(np.mean(test)),
                "place on test": 1 + sum(value > test[best] for value in test),
            }
    leads = [(found["lead in the search"], found["lead on test"]) for found in result.values()]
    return {
        "questions in the search": len(optimizer.split(0)[1]),
        "questions on test": len(next(iter(fresh.values()))),
        "searches": result,
        "average lead in the search": float(np.mean([lead for lead, _ in leads])),
        "average lead on test": float(np.mean([lead for _, lead in leads])),
        "average score of the chosen one": float(np.mean([f["score of the chosen one"] for f in result.values()])),
        "average of the chosen one on test": float(np.mean([f["chosen one on test"] for f in result.values()])),
    }, points


def main() -> None:
    found = tables()
    families = {name: family(found, name) for name in FAMILIES}
    rows = replies()
    tokens = {}
    for name in FAMILIES:
        arms = {name, *(f"{name} {number}" for number in range(optimizer.SPLITS))}
        tokens[name] = float(np.mean([row["in"] for row in rows if row["arm"] in arms]))
    pairs = [
        (ONE_OF_EACH, PLAIN),
        (EXAMPLES, "DSPy, no examples"),
        ("random search", EXAMPLES),
        ("MIPROv2", EXAMPLES),
        ("MIPROv2", "random search"),
        ("random search", ONE_OF_EACH),
        ("MIPROv2", ONE_OF_EACH),
        ("DSPy, no examples", PLAIN),
        (ONE_OF_EACH, EXAMPLES),
    ]
    tried, points = searches()
    results = {
        "questions": len(KNOWN),
        "temperature": optimizer.SETTINGS.temperature,
        "families": {
            name: {"right": stats.interval(table).as_dict(), "tokens in": tokens[name]}
            for name, table in families.items()
        },
        "arms": {name: stats.interval(table).as_dict() for name, table in found.items()},
        "differences": {
            f"{second} against {first}": stats.difference(families[second], families[first]).verdict()
            for second, first in pairs
        },
        "by division, against 8 random examples": divisions(found),
        "categories among the examples": shown(),
        f"one search against {ONE_OF_EACH}": {
            name: stats.difference(table, found[ONE_OF_EACH]).verdict()
            for name, table in found.items()
            if name.startswith(SEARCHES)
        },
        "tried": tried,
    }
    report.save(HERE, results)
    draw(results, points)


def draw(results: dict, points: list) -> None:
    kz.use()
    fig, (left, right_) = plt.subplots(1, 2, figsize=(12.5, 4.9), gridspec_kw={"wspace": 0.2, "width_ratios": [1.1, 1]})
    names = list(FAMILIES)
    colors = [kz.MUTED, kz.MUTED, kz.MUTED, kz.MUTED, kz.SERIES[0], kz.SERIES[1]]
    for place, (name, color) in enumerate(zip(names, colors, strict=True)):
        found = results["families"][name]["right"]
        left.plot([found["low"] * 100, found["high"] * 100], [place, place], color=color, linewidth=3)
        left.plot(found["value"] * 100, place, "o", color=color, markersize=9)
        left.annotate(report.whole(found["value"]), (found["high"] * 100, place), xytext=(7, 0),
                      textcoords="offset points", va="center", fontfamily=kz.MONO)  # fmt: skip
        for number in range(optimizer.SPLITS):
            one = results["arms"].get(f"{name} {number}")
            if one:
                left.plot(one["value"] * 100, place + 0.24, "|", color=color, markersize=9)
    labels = [name if name.startswith(("plain", "DSPy")) else f"DSPy, {name}" for name in names]
    labels[names.index(ONE_OF_EACH)] = "plain, 1 random example\nof each category"
    left.set_yticks(range(len(names)), labels, color=kz.INK)
    left.set(xlim=(20, 75), ylim=(len(names) - 0.4, -0.6), xlabel="right answers on test commands, %")
    left.grid(axis="x")
    kz.tag(left, "200 polish commands")
    for (_, scores, test, best), color in zip(points, [kz.SERIES[0]] * 4 + [kz.SERIES[1]] * 4, strict=True):
        right_.scatter(np.array(scores) * 100, np.array(test) * 100, s=22, color=color, alpha=0.35, linewidth=0)
        right_.plot(scores[best] * 100, test[best] * 100, "o", color=color, markersize=9, markeredgecolor=kz.PAPER)
    ends = [min(min(s + t) for _, s, t, _ in points) * 100 - 3, max(max(s + t) for _, s, t, _ in points) * 100 + 3]
    right_.plot(ends, ends, color=kz.MUTED, linewidth=1)
    right_.set(xlim=ends, ylim=ends, xlabel="score during the search, %", ylabel="right on test commands, %")
    right_.grid()
    kz.tag(right_, "every prompt that was tried")
    kz.heading(fig, *TITLE, x=left.get_position().x0 - 0.1, y=0.93)
    kz.save(fig, HERE / "figure.png")


TITLE = (
    "Eight examples give most of the gain, a search adds little and not every time",
    "Qwen2.5 0.5B, 95% intervals. Thin marks: the four searches one by one. Large dots: the chosen prompts.",
)

if __name__ == "__main__":
    main()
