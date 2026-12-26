"""Lab 11: written functions checked by tests, a second try, planted mistakes, and questions about a file.

python labs/11_code_assistant/run.py      # uses the saved replies and test results, runs no code of a model
"""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import coding, gather, groups, report
from promptlab import style as kz
from promptlab.functions import SHOWN, TASKS

HERE = Path(__file__).parent
WRITER = "llama3.1"
MODELS = {"llama3.1": "Llama 3.1 8B", "gemma3:1b": "Gemma 3 1B"}
SAVED = coding.DATA.parent / "labs" / "11_code_assistant" / "outcomes.json"


def good(row: dict) -> bool:
    return row["shown"] == 0 and row["hidden"] == 0


def measure_writing(first: list[dict], second: list[dict]) -> dict:
    failed = [row for row in first if row["shown"]]
    by_task = {name: round(share * coding.REPEATS) for name, share in groups.means(first, "task", good).items()}
    result = {
        "functions": len(first),
        "all tests passed": groups.interval(first, "task", good).as_dict(),
        "shown tests passed": len(first) - len(failed),
        "all tests passed, functions": sum(map(good, first)),
        "shown tests passed, hidden failed": sum(row["shown"] == 0 and row["hidden"] > 0 for row in first),
        "by task": by_task,
        "tasks always solved": sum(count == coding.REPEATS for count in by_task.values()),
        "tasks never solved": sum(count == 0 for count in by_task.values()),
        "second tries": len(failed),
        "tasks with a second try": len({row["task"] for row in failed}),
    }
    found = {way: [row for row in second if row["way"] == way] for way in coding.SECOND_TRIES}
    assert all(len(rows) == len(failed) for rows in found.values())
    shares = {way: groups.means(rows, "task", good) for way, rows in found.items()}
    for way, rows in found.items():
        result[way] = groups.interval(rows, "task", good).as_dict() | {"functions": sum(map(good, rows))}
    shown, told, anew = coding.SECOND_TRIES
    result["test results shown against asked anew"] = groups.difference(shares[shown], shares[anew]).verdict()
    result["test results shown against only told"] = groups.difference(shares[shown], shares[told]).verdict()
    repaired = {(row["task"], row["repeat"]): row for row in found[shown]}
    final = [repaired.get((row["task"], row["repeat"]), row) for row in first]
    result["all tests passed after one repair"] = groups.interval(final, "task", good).as_dict()
    return result


def measure_reviews(rows: list[dict]) -> dict:
    """How often a planted mistake is reported, and how often one is reported where there is none."""
    said = {
        version: groups.means(
            [row for row in rows if row["version"] == version],
            "task",
            lambda row: coding.verdict(row["text"]) == "mistake",
        )
        for version in ("mistake", "right")
    }
    return {
        "mistakes found": groups.interval([r for r in rows if r["version"] == "mistake"], "task", _reported).as_dict(),
        "false alarms": groups.interval([r for r in rows if r["version"] == "right"], "task", _reported).as_dict(),
        "found minus false": groups.difference(said["mistake"], said["right"]).verdict(),
        "without a verdict": float(np.mean([coding.verdict(row["text"]) is None for row in rows])),
    }


def _reported(row: dict) -> bool:
    return coding.verdict(row["text"]) == "mistake"


def measure_files(rows: list[dict]) -> dict:
    known = {file["id"]: coding.expected(file) for file in coding.files()}
    result = {}
    for part in coding.PARTS:
        chosen = [row for row in rows if row["part"] == part]
        result[part] = {
            grade: groups.interval(
                chosen, "file", lambda row, grade=grade: coding.grade_value(row["text"], known[row["file"]]) == grade
            ).as_dict()
            for grade in (coding.RIGHT, coding.WRONG, coding.UNKNOWN)
        }
    return result


def main() -> None:
    saved = json.loads(SAVED.read_text(encoding="utf-8"))
    results = {
        "tasks": len(TASKS),
        "repeats": coding.REPEATS,
        "tests": sum(len(task.cases) for task in TASKS),
        "tests shown for a task": SHOWN,
        "writing": measure_writing(saved["11_write"], saved["11_second"]),
        "review": {model: measure_reviews(gather.read("11_review", model)) for model in MODELS},
        "files": len(coding.files()),
        "values": {model: measure_files(gather.read("11_files", model)) for model in MODELS},
    }
    report.save(HERE, results)
    draw(results)


def draw(results: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.8), gridspec_kw={"wspace": 0.42, "width_ratios": [1, 1, 1.05]})
    writing = results["writing"]
    names = {
        "asked anew": "asked\nanew",
        "only told that it fails": "told that\nit fails",
        "test results shown": "test results\nshown",
    }
    ax = axes[0]
    for place, way in enumerate(names):
        found = writing[way]
        color = kz.SERIES[1] if way == "test results shown" else kz.SERIES[0]
        ax.bar(place, found["value"] * 100, 0.56, color=color)
        ax.plot([place] * 2, [found["low"] * 100, found["high"] * 100], color=kz.INK, linewidth=1.5)
        ax.text(
            place + 0.06, found["value"] * 100 + 2, f"{report.whole(found['value'])}%", ha="left", fontfamily=kz.MONO
        )
    ax.set_xticks(range(3), names.values(), color=kz.INK)
    ax.set(ylim=(0, 100), yticks=range(0, 101, 20), ylabel="%")
    ax.grid(axis="y")
    kz.tag(ax, "failed functions repaired")

    ax = axes[1]
    for (model, label), color in zip(MODELS.items(), kz.SERIES, strict=False):
        found = [results["review"][model][name] for name in ("false alarms", "mistakes found")]
        ax.plot([0, 1], [f["value"] * 100 for f in found], "o-", color=color, markersize=9)
        for place, share in enumerate(found):
            shift, side = ((-9, "right"), (9, "left"))[place]
            ax.annotate(f"{report.whole(share['value'])}%", (place, share["value"] * 100), xytext=(shift, 0),
                        textcoords="offset points", ha=side, va="center", fontfamily=kz.MONO)  # fmt: skip
        ax.text(
            0.5, np.mean([f["value"] for f in found]) * 100 + 4, label, color=color, ha="center", fontweight="semibold"
        )
    ax.set_xticks([0, 1], ["right code", "planted mistake"], color=kz.INK)
    ax.set(xlim=(-0.35, 1.35), ylim=(-4, 100), yticks=range(0, 101, 20))
    ax.grid(axis="y")
    kz.tag(ax, "a mistake is reported")

    ax = axes[2]
    kinds = {coding.RIGHT: kz.SERIES[2], coding.UNKNOWN: kz.QUIET, coding.WRONG: kz.SERIES[1]}
    bars = [(model, part) for model in MODELS for part in coding.PARTS]
    for place, (model, part) in enumerate(bars):
        left = 0.0
        for kind, color in kinds.items():
            share = results["values"][model][part][kind]["value"] * 100
            ax.barh(place, share, 0.62, left=left, color=color)
            if share > 9:
                ax.text(left + share / 2, place, report.whole(share / 100), ha="center", va="center_baseline",
                        color=kz.INK if color == kz.QUIET else kz.PAPER, fontfamily=kz.MONO)  # fmt: skip
            left += share
    ax.set_yticks(range(4), [part for _, part in bars], color=kz.INK)
    ax.set(xlim=(0, 100), ylim=(3.6, -0.9), xticks=range(0, 101, 20))
    for place, label in zip((-0.45, 1.55), MODELS.values(), strict=True):
        ax.text(0, place, label, fontsize=9.5, color=kz.MUTED, va="center")
    for place, (kind, color) in enumerate(kinds.items()):
        ax.text((0, 0.36, 0.84)[place], -0.17, kind, transform=ax.transAxes, fontweight="semibold",
                color=kz.MUTED if color == kz.QUIET else color)  # fmt: skip
    kz.tag(ax, "value of a call, %")
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.97)
    kz.save(fig, HERE / "figure.png")


TITLE = (
    "The models did not tell good code from bad, so tests have to",
    "Temperature 0.7, 95% intervals. Left: functions of Llama 3.1 8B that failed a test, tried once more in three "
    "ways.",
)

if __name__ == "__main__":
    main()
