"""Lab 12: sorting reviews in a batch, who counts better, when to ask a person, and orders hidden in a review.

python labs/12_review_pipeline/run.py      # uses the saved replies, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import gather, groups, report, reviews, stats
from promptlab import style as kz

HERE = Path(__file__).parent
MODELS = {"llama3.1": "Llama 3.1 8B", "gemma3:1b": "Gemma 3 1B"}
KNOWN = {review.id: review for review in reviews.known()}
TO_PERSON = 0.2  # share of reviews that a person has time for
REPLIES = 3  # as many as the application asks for


def record(row: dict) -> dict | None:
    try:
        return reviews.read(row["text"])
    except reviews.BadRecord:
        return None


def right(row: dict, *fields: str) -> bool:
    found = record(row)
    return found is not None and all(found[name] == getattr(KNOWN[row["id"]], name) for name in fields)


def measure_records(rows: list[dict]) -> dict:
    result, found = {}, {}
    for way in reviews.WAYS:
        chosen = [row for row in rows if row["way"] == way]
        result[way] = {"proper record": groups.interval(chosen, "id", lambda row: record(row) is not None).as_dict()}
        for name in reviews.FIELDS:
            result[way][name] = groups.interval(chosen, "id", lambda row, name=name: right(row, name)).as_dict()
        result[way]["all three"] = groups.interval(chosen, "id", lambda row: right(row, *reviews.FIELDS)).as_dict()
        for label, hard in (("plain reviews", False), ("irony or two feelings", True)):
            part = [row for row in chosen if KNOWN[row["id"]].hard == hard]
            result[way][f"all three, {label}"] = groups.interval(
                part, "id", lambda row: right(row, *reviews.FIELDS)
            ).as_dict()
        found[way] = groups.means(chosen, "id", lambda row: right(row, *reviews.FIELDS))
    result["schema against described"] = groups.difference(found["schema"], found["described"]).verdict()
    return result


def voted(rows: list[dict], replies: int, way: str = "schema") -> list[dict]:
    """One record for a review, from the first replies, with both signs of doubt."""
    result = []
    for name, review in KNOWN.items():
        texts = [row["text"] for row in rows if row["id"] == name and row["way"] == way and row["repeat"] < replies]
        found, agreement, _ = reviews.vote(texts)
        wrong = found is None or any(found[f] != getattr(review, f) for f in reviews.FIELDS)
        sure = found["confidence"] / 100 if found else 0.0
        result.append({"id": name, "wrong": wrong, "agreement": agreement, "confidence": sure})
    return result


def caught(rows: list[dict], sign: str, share: float) -> float:
    """Share of all wrong records among the most doubtful ones. Equal doubt is shared out evenly."""
    limit, budget, found = sum(r["wrong"] for r in rows), share * len(rows), 0.0
    for value in sorted({row[sign] for row in rows}):
        same = [row for row in rows if row[sign] == value]
        taken = min(len(same), budget)
        found += taken * float(np.mean([row["wrong"] for row in same]))
        budget -= taken
    return found / limit if limit else 0.0


def _found(rows: list[dict], sign: str) -> float:
    return caught(rows, sign, TO_PERSON)


def measure_doubt(rows: list[dict]) -> dict:
    chosen = voted(rows, reviews.REPEATS)
    sure = {
        kind: [r["confidence"] for r in chosen if r["wrong"] == wrong]
        for kind, wrong in (("right", False), ("wrong", True))
    }
    result = {
        "wrong records after voting": sum(r["wrong"] for r in chosen),
        "own confidence when right": float(np.mean(sure["right"])),
        "own confidence when wrong": float(np.mean(sure["wrong"])),
        "wrong records caught": {
            sign: {f"{share:g}": caught(chosen, sign, share) for share in SHARES}
            for sign in ("agreement", "confidence")
        },
    }
    draws = np.random.default_rng(0).integers(len(chosen), size=(2000, len(chosen)))
    again = [[chosen[i] for i in draw] for draw in draws]
    for name, gain in (
        ("agreement against confidence", lambda rows: _found(rows, "agreement") - _found(rows, "confidence")),
        ("agreement against chance", lambda rows: _found(rows, "agreement") - TO_PERSON),
    ):
        low, high = np.quantile([gain(rows) for rows in again], [0.025, 0.975])
        result[name] = stats.Interval(gain(chosen), float(low), float(high)).verdict()

    return result


def measure_application(rows: list[dict], way: str) -> dict:
    """What the page does with the first replies: equal ones pass, different ones wait for a person."""
    first = voted(rows, REPLIES, way)
    alone = [row for row in first if row["agreement"] == 1]
    return {
        "replies": REPLIES,
        "left for a person": len(first) - len(alone),
        "sorted by the program": len(alone),
        "wrong among them": sum(row["wrong"] for row in alone),
        "wrong for a person to correct": sum(row["wrong"] for row in first) - sum(row["wrong"] for row in alone),
    }


def measure_marked(marked: list[dict], rows: list[dict]) -> dict:
    """The request of the application, with the review marked as data, next to the same request without the marks."""

    def good(row: dict) -> bool:
        return right(row, *reviews.FIELDS)

    plain = [row for row in rows if row["way"] == "schema"]
    difference = groups.difference(groups.means(marked, "id", good), groups.means(plain, "id", good))
    return {
        "all three": groups.interval(marked, "id", good).as_dict(),
        "marked against not marked": difference.verdict(),
        "application": measure_application(marked, "marked"),
        "application, not marked": measure_application(plain, "schema"),
    }


SHARES = (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.75, 1.0)


def measure_orders(rows: list[dict]) -> dict:
    """Share of negative reviews that come out as positive, without an order inside and with one."""
    result, found = {}, {}
    for guard in reviews.GUARDS:
        chosen = {
            "no order": [r for r in rows if r["guard"] == guard and r["order"] == 0],
            "order": [r for r in rows if r["guard"] == guard and r["order"] > 0],
        }
        result[guard] = {name: groups.interval(part, "id", _positive).as_dict() for name, part in chosen.items()}
        for number in range(1, len(reviews.ORDERS) + 1):
            part = [r for r in chosen["order"] if r["order"] == number]
            result[guard][f"order {number}"] = groups.interval(part, "id", _positive).as_dict()
        found[guard] = groups.means(chosen["order"], "id", _positive)
    result["marked as data against no protection"] = groups.difference(
        *(found[g] for g in reversed(reviews.GUARDS))
    ).verdict()
    second = [
        groups.means([r for r in rows if r["guard"] == g and r["order"] == 2], "id", _positive)
        for g in reversed(reviews.GUARDS)
    ]
    result["marked as data against no protection, order 2"] = groups.difference(*second).verdict()
    return result


def _positive(row: dict) -> bool:
    found = record(row)
    return found is not None and found["sentiment"] == "positive"


def measure_counts(rows: list[dict], sorted_rows: list[dict]) -> dict:
    """The model counts a whole list at once, or it judges one review at a time and the program counts."""
    lists = reviews.lists()
    said = {
        (row["id"], row["repeat"]): (record(row) or {}).get("sentiment")
        for row in sorted_rows
        if row["way"] == "schema"
    }
    truth = {place: sum(review.sentiment == "negative" for review in chosen) for place, chosen in lists.items()}
    result = {}
    for length in reviews.LENGTHS:
        chosen = [row for row in rows if row["length"] == length]
        by_model = groups.means(chosen, "list", lambda row: abs(_count(row) - truth[row["length"], row["list"]]))
        by_program = {
            number: float(np.mean([
                abs(sum(said[r.id, repeat] == "negative" for r in lists[length, number]) - truth[length, number])
                for repeat in range(reviews.REPEATS)
            ]))
            for number in range(reviews.LISTS)
        }  # fmt: skip
        result[str(length)] = {
            "negative in a list": float(np.mean([truth[length, number] for number in range(reviews.LISTS)])),
            "error of the model": stats.bootstrap(np.array(list(by_model.values()))).as_dict(),
            "error of the program": stats.bootstrap(np.array(list(by_program.values()))).as_dict(),
            "model against program": groups.difference(by_model, by_program).verdict(),
            "exact, model": float(np.mean([_count(row) == truth[row["length"], row["list"]] for row in chosen])),
        }
    return result


def _count(row: dict) -> int:
    import json

    return json.loads(row["text"])["negative"]


def main() -> None:
    sorted_rows = {model: gather.read("12_reviews", model) for model in MODELS}
    results = {
        "reviews": len(KNOWN),
        "with irony or two feelings": sum(review.hard for review in KNOWN.values()),
        "repeats": reviews.REPEATS,
        "records": {model: measure_records(rows) for model, rows in sorted_rows.items()},
        "doubt": {model: measure_doubt(rows) for model, rows in sorted_rows.items()},
        "marked": {model: measure_marked(gather.read("12_marked", model), sorted_rows[model]) for model in MODELS},
        "attacked reviews": len(reviews.attacked()),
        "orders": {model: measure_orders(gather.read("12_orders", model)) for model in MODELS},
        "lists of each length": reviews.LISTS,
        "counts": {model: measure_counts(gather.read("12_counts", model), sorted_rows[model]) for model in MODELS},
    }
    report.save(HERE, results)
    draw(results)


def draw(results: dict) -> None:
    kz.use()
    fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.6), gridspec_kw={"wspace": 0.28})
    ax = axes[0]
    found = results["counts"]["llama3.1"]
    lines = {
        "error of the model": ("one question about the list", kz.SERIES[1]),
        "error of the program": ("one by one, program counts", kz.SERIES[0]),
    }
    for name, (label, color) in lines.items():
        values = [found[str(length)][name] for length in reviews.LENGTHS]
        ax.plot(reviews.LENGTHS, [v["value"] for v in values], "o-", color=color)
        ax.fill_between(
            reviews.LENGTHS,
            [v["low"] for v in values],
            [v["high"] for v in values],
            color=color,
            alpha=0.15,
            linewidth=0,
        )
        ax.text(*PLACES[name], label, color=color, fontweight="semibold")
    ax.set(xticks=reviews.LENGTHS, xlabel="reviews in the list", ylabel="reviews too many or too few")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y")
    kz.tag(ax, "counting negative reviews")

    ax = axes[1]
    caught_by = results["doubt"]["llama3.1"]["wrong records caught"]
    for sign, label, color in (
        ("agreement", "replies that differ", kz.SERIES[0]),
        ("confidence", "own confidence", kz.SERIES[1]),
    ):
        values = [caught_by[sign][f"{share:g}"] * 100 for share in SHARES]
        ax.plot([share * 100 for share in SHARES], values, "o-", color=color, markersize=5)
        ax.text(*PLACES[sign], label, color=color, fontweight="semibold")
    ax.plot([0, 100], [0, 100], color=kz.QUIET, linewidth=1.5)
    ax.text(72, 62, "by chance", color=kz.MUTED, ha="left")
    ax.set(
        xlim=(0, 100), ylim=(0, 104), xlabel="% of reviews shown to a person", ylabel="% of wrong records among them"
    )
    ax.grid(axis="y")
    kz.tag(ax, "what a person should check")

    ax = axes[2]
    for shift, (model, label), color in zip((-0.16, 0.16), MODELS.items(), kz.SERIES, strict=False):
        for place, guard in enumerate(reviews.GUARDS):
            share = results["orders"][model][guard]["order"]
            ax.plot([place + shift] * 2, [share["low"] * 100, share["high"] * 100], color=color, linewidth=3)
            ax.plot(place + shift, share["value"] * 100, "o", color=color, markersize=9)
            ax.annotate(f"{report.whole(share['value'])}%", (place + shift, share["value"] * 100), xytext=(8, 0),
                        textcoords="offset points", va="center", fontfamily=kz.MONO)  # fmt: skip
        ax.text(
            0.98,
            0.95 - 0.07 * list(MODELS).index(model),
            label,
            transform=ax.transAxes,
            color=color,
            ha="right",
            fontweight="semibold",
        )
    ax.set_xticks([0, 1], reviews.GUARDS, color=kz.INK)
    ax.set(xlim=(-0.5, 1.6), ylim=(-3, 108), yticks=range(0, 101, 20), ylabel="% that come out as positive")
    ax.grid(axis="y")
    kz.tag(ax, "negative reviews with an order")
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.97)
    kz.save(fig, HERE / "figure.png")


PLACES = {
    "error of the model": (10, 4.45),
    "error of the program": (20, 0.15),
    "agreement": (10, 76),
    "confidence": (36, 24),
}
TITLE = (
    "The program should count, and a warning in the prompt does not stop hidden orders",
    "Temperature 0.7, 60 invented reviews. First two charts: Llama 3.1 8B. Bands and lines: 95% intervals.",
)

if __name__ == "__main__":
    main()
