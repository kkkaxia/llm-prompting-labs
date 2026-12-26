"""Lab 7: from a question to SQL, to a result and to a sentence. Which mistakes does a message from the database repair?

python labs/07_text_to_sql/run.py      # uses the saved answers, no model needed
"""

from collections import Counter
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import evaluate, gather, report, sql, stats
from promptlab import style as kz

HERE = Path(__file__).parent
SMALL, LARGE = "qwen2.5-coder:1.5b", "llama3.1"
NAMES = {SMALL: "Qwen2.5 Coder 1.5B", LARGE: "Llama 3.1 8B"}
SHOWN = "shown the message"


def outcome(row: dict) -> str:
    return sql.grade(row["id"], sql.find_query(row["text"]))


def first(rows: list[dict]) -> dict:
    result = {
        kind: stats.interval(evaluate.table(rows, lambda row, k=kind: outcome(row) == k)).as_dict()
        for kind in (sql.RIGHT, sql.WRONG, sql.REFUSED)
    }
    levels = {}
    for level in dict.fromkeys(question.level for question in sql.QUESTIONS):
        chosen = [row for row in rows if sql.KNOWN[row["id"]].level == level]
        shares = Counter(outcome(row) for row in chosen)
        levels[level] = {kind: shares[kind] / len(chosen) for kind in (sql.RIGHT, sql.WRONG, sql.REFUSED)}
    queries = [(row["id"], sql.find_query(row["text"])) for row in rows]
    return result | {
        "queries": len(rows),
        "by level": levels,
        "right by luck": sum(sql.right_by_luck(*query) for query in queries),
        "with a column too many": sum(
            sql.grade(*query) == sql.RIGHT
            and len(sql.run(query[1])[0][0]) > len(sql.run(sql.KNOWN[query[0]].sql)[0][0])
            for query in queries
        ),
        "messages": dict(
            Counter(kind_of(sql.run(query)[1]) for _, query in queries if sql.run(query)[1]).most_common()
        ),
    }


def kind_of(message: str) -> str:
    """The message without the name that it complains about."""
    return next((start for start in ("no such column", "no such function", "no such table", "syntax error", "ambiguous")
                 if start in message), "other")  # fmt: skip


def plain(query: str) -> str:
    """The query without differences in spaces and in the last semicolon."""
    return " ".join(query.split()).rstrip("; ")


def repair(model: str, rows: list[dict]) -> dict:
    """Every refused query gets three new attempts in each of the three ways."""
    tries = gather.read("07_repair", model)
    refused = Counter(row["id"] for row in rows if outcome(row) == sql.REFUSED)
    questions = [question.id for question in sql.QUESTIONS if question.id in refused]
    counts = {
        arm: {kind: np.array([sum(row["arm"] == arm and row["id"] == q and outcome(row) == kind for row in tries)
                              for q in questions]) for kind in (sql.RIGHT, sql.WRONG, sql.REFUSED)}
        for arm in sql.ARMS
    }  # fmt: skip
    asked = np.array([refused[q] * 3 for q in questions])
    before = {(row["id"], row["repeat"]): plain(sql.find_query(row["text"])) for row in rows}
    same = Counter(
        row["arm"] for row in tries if plain(sql.find_query(row["text"])) == before[row["id"], row["repeat"]]
    )
    result = {"refused queries": sum(refused.values()), "questions": len(questions), "arms": {}}
    for arm, found in counts.items():
        result["arms"][arm] = {
            "right": stats.ratio(found[sql.RIGHT], asked).as_dict(),
            "runs and is wrong": float(found[sql.WRONG].sum() / asked.sum()),
            "refused again": float(found[sql.REFUSED].sum() / asked.sum()),
            "the same query once more": same[arm] / int(asked.sum()),
        }
        if arm != SHOWN:
            gap = stats.ratio(counts[SHOWN][sql.RIGHT] - found[sql.RIGHT], asked)
            result["arms"][arm]["the message adds"] = gap.verdict()
    start = evaluate.table(rows, lambda row: outcome(row) == sql.RIGHT)
    result["all questions"] = {"before": stats.interval(start).as_dict()}
    for arm in sql.ARMS:
        fixed = Counter((row["id"], row["repeat"]) for row in tries if row["arm"] == arm and outcome(row) == sql.RIGHT)
        after = evaluate.table(rows, lambda r, f=fixed: (outcome(r) == sql.RIGHT) + f[r["id"], r["repeat"]] / 3)
        result["all questions"][arm] = {
            "after": stats.interval(after).as_dict(),
            "gain": stats.difference(after, start).verdict(),
        }
    return result


def sentence(model: str) -> dict:
    rows = gather.read("07_words", model)
    wanted = {question.id: sql.run(question.sql)[0][0][0] for question in sql.single()}
    good = evaluate.table(rows, lambda row: sql.says(row["text"], wanted[row["id"]]))
    return {"questions": len(good), "holds the value": stats.interval(good).as_dict()}


def main() -> None:
    results = {"questions": len(sql.QUESTIONS), "repeats": sql.REPEATS, "temperature": sql.WARM, "results": {}}
    for model in NAMES:
        rows = gather.read("07_sql", model)
        results["results"][model] = {
            "first query": first(rows),
            "after an error": repair(model, rows),
            "result put into words": sentence(model),
        }
    report.save(HERE, results)
    draw(results["results"])


def draw(results: dict) -> None:
    kz.use()
    fig, (left, right) = plt.subplots(
        1, 2, figsize=(12.5, 4.6), gridspec_kw={"wspace": 0.32, "width_ratios": [1.25, 1]}
    )
    looks = {sql.RIGHT: kz.SERIES[0], sql.WRONG: kz.SERIES[1], sql.REFUSED: kz.QUIET}
    bars = [(model, stage) for model in NAMES for stage in ("before", "after")]
    for place, (model, stage) in enumerate(bars):
        shares = shares_of(results[model], stage)
        start = 0.0
        y = place + 0.35 * (place // 2)
        for kind, color in looks.items():
            left.barh(y, shares[kind] * 100, 0.72, left=start, color=color, edgecolor=kz.PAPER, linewidth=1.5)
            if shares[kind] >= 0.035:
                left.text(start + shares[kind] * 50, y, report.whole(shares[kind]), ha="center", va="center_baseline",
                          color=kz.INK if kind == sql.REFUSED else kz.PAPER, fontfamily=kz.MONO)  # fmt: skip
            start += shares[kind] * 100
    names = [f"{NAMES[model]}\n{'first query' if stage == 'before' else 'one repair'}" for model, stage in bars]
    left.set_yticks([i + 0.35 * (i // 2) for i in range(4)], names, color=kz.INK)
    left.set(xlim=(0, 100), ylim=(3.9, -0.5), xlabel="queries, %")
    kz.tag(left, "all questions")
    for start, (kind, words) in zip(
        (44, 66, 88), ((sql.RIGHT, "right"), (sql.WRONG, "runs, wrong"), (sql.REFUSED, "refused")), strict=True
    ):
        left.text(
            start,
            -0.62,
            words,
            color=looks[kind] if kind != sql.REFUSED else kz.MUTED,
            fontweight="semibold",
            va="bottom",
            ha="center",
        )
    for shift, model, color in ((-0.12, SMALL, kz.SERIES[0]), (0.12, LARGE, kz.SERIES[1])):
        for place, arm in enumerate(sql.ARMS):
            found = results[model]["after an error"]["arms"][arm]["right"]
            x = place + shift
            right.plot([x, x], [found["low"] * 100, found["high"] * 100], color=color, linewidth=2.5)
            right.plot(x, found["value"] * 100, "o", color=color, markersize=8)
            right.annotate(report.whole(found["value"]), (x, found["high"] * 100), xytext=(0, 4),
                           textcoords="offset points", ha="center", fontfamily=kz.MONO, fontsize=9.5)  # fmt: skip
        right.text(-0.4, 95 if model == SMALL else 88, NAMES[model], color=color, fontweight="semibold", va="center")
    right.set_xticks(range(3), ["asked\nagain", "told that\nit failed", "shown the\nmessage"], color=kz.INK)
    right.set(xlim=(-0.5, 2.5), ylim=(0, 106), yticks=range(0, 101, 20), ylabel="repaired, %")
    right.grid(axis="y")
    kz.tag(right, "refused queries only")
    kz.heading(fig, *TITLE, x=left.get_position().x0 - 0.12, y=0.93)
    kz.save(fig, HERE / "figure.png")


def shares_of(found: dict, stage: str) -> dict[str, float]:
    """Outcomes of the first query, and what they become when each refused query is repaired once with the message."""
    first_shares = {kind: found["first query"][kind]["value"] for kind in (sql.RIGHT, sql.WRONG, sql.REFUSED)}
    if stage == "before":
        return first_shares
    arm, lost = found["after an error"]["arms"][SHOWN], first_shares[sql.REFUSED]
    return {
        sql.RIGHT: first_shares[sql.RIGHT] + lost * arm["right"]["value"],
        sql.WRONG: first_shares[sql.WRONG] + lost * arm["runs and is wrong"],
        sql.REFUSED: lost * arm["refused again"],
    }


TITLE = (
    "A message from the database helps the larger model, but some repaired queries are quietly wrong",
    "48 questions, five queries each. Left: one repair with the message. Right: three ways to repair, 95% intervals.",
)

if __name__ == "__main__":
    main()
