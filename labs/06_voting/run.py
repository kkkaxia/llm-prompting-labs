"""Lab 6: when does the most frequent of five replies help, and when does it repeat the same mistake?

python labs/06_voting/run.py      # uses the saved answers, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import collect, evaluate, gather, report, stats, voting
from promptlab import style as kz

HERE = Path(__file__).parent
SMALL, LARGE = "qwen2.5:1.5b", "llama3.1"
NAMES = {SMALL: "Qwen2.5 1.5B", LARGE: "Llama 3.1 8B"}
SETS = {"problems": "word problems", "commands pl": "Polish commands", "traps": "trap problems"}
VOTERS = (1, 3, 5, 9, 15)
FIVE = 5


def answers(model: str, name: str, temperature: float = voting.WARM) -> dict[str, list[str | None]]:
    """What every reply says, question by question."""
    plan = "06_traps" if name == "traps" else "06_votes"
    found: dict[str, list[str | None]] = {question.id: [] for question in voting.questions(name)}
    for row in gather.read(plan, model):
        if row["set"] == name and row["temperature"] == temperature:
            found[row["id"]].append(voting.read(row))
    wanted = voting.REPLIES if temperature else 1
    assert all(len(replies) == wanted for replies in found.values()), "incomplete answers"
    return found


def groups(name: str) -> list[list[str]]:
    """Questions that count as one: three sets of numbers in one trap are not three independent questions."""
    if name != "traps":
        return [[question.id] for question in voting.questions(name)]
    kinds: dict[str, list[str]] = {}
    for trap in voting.questions(name):
        kinds.setdefault(trap.kind, []).append(trap.id)
    return list(kinds.values())


def column(values: dict[str, float], name: str) -> np.ndarray:
    return np.array([[np.mean([values[question] for question in group])] for group in groups(name)])


def measure(model: str, name: str) -> dict:
    known = {question.id: question for question in voting.questions(name)}
    warm = answers(model, name)
    cold = {key: float(found[0] == known[key].answer) for key, found in answers(model, name, 0.0).items()}
    chance = {
        voters: {key: voting.chance(found, known[key].answer, voters) for key, found in warm.items()}
        for voters in VOTERS
    }
    one, five = chance[1], chance[FIVE]
    together = {key: voting.unanimous(found, FIVE) for key, found in warm.items()}
    agreed = np.array([sum(found.values()) for found in together.values()])
    agreed_right = np.array([found.get(known[key].answer, 0.0) for key, found in together.items()])
    result = {
        "questions": len(known),
        "right": {voters: stats.interval(column(values, name)).as_dict() for voters, values in chance.items()},
        "five against one": stats.difference(column(five, name), column(one, name)).verdict(),
        "fifteen against five": stats.difference(column(chance[15], name), column(five, name)).verdict(),
        "temperature 0": stats.interval(column(cold, name)).as_dict(),
        "five against temperature 0": stats.difference(column(five, name), column(cold, name)).verdict(),
        "questions that a vote makes better": sum(five[key] > one[key] + 1e-9 for key in known),
        "questions that a vote makes worse": sum(five[key] < one[key] - 1e-9 for key in known),
        "all five agree": {
            "share of votes": float(agreed.mean()),
            "right": stats.ratio(agreed_right, agreed).as_dict(),
        },
        "not all agree": {
            "right": stats.ratio(np.array([five[k] for k in known]) - agreed_right, 1 - agreed).as_dict()
        },
        "by first replies": by_first(warm, known),
    }
    if name == "traps":
        lured = {key: voting.chance(found, known[key].tempting, 1) for key, found in warm.items()}
        lured_five = {key: voting.chance(found, known[key].tempting, FIVE) for key, found in warm.items()}
        result["tempting answer"] = {
            "one": stats.interval(column(lured, name)).as_dict(),
            "five": stats.interval(column(lured_five, name)).as_dict(),
            "five against one": stats.difference(column(lured_five, name), column(lured, name)).verdict(),
            "questions where it wins the vote": sum(value > 0.5 for value in lured_five.values()),
        }
    return result


def by_first(warm: dict[str, list[str | None]], known: dict) -> dict:
    """Five replies sort the questions, the other ten measure them. The same replies cannot do both honestly."""
    result = {}
    for label, test in (("mostly right", lambda share: share > 0.5), ("mostly wrong", lambda share: share <= 0.5)):
        chosen = [k for k, found in warm.items() if test(np.mean([a == known[k].answer for a in found[:FIVE]]))]
        one, five = (
            np.array([[voting.chance(warm[k][FIVE:], known[k].answer, voters)] for k in chosen]) for voters in (1, FIVE)
        )
        result[label] = {"questions": len(chosen), "one": float(one.mean()), "five": float(five.mean()),
                         "change": stats.difference(five, one).verdict()}  # fmt: skip
    return result


def bigger() -> dict:
    """Five replies of the small model against one of the larger model, saved in lab 2, on the same problems."""
    known = {question.id: question.answer for question in voting.questions("problems")}
    rows = evaluate.select(collect.read("others", LARGE), set="problems")
    large = evaluate.table(rows, evaluate.right)
    small = answers(SMALL, "problems")
    five = np.array([[voting.chance(small[key], known[key], FIVE)] for key in sorted(known)])
    tokens = [row["out"] for row in gather.read("06_votes", SMALL) if row["set"] == "problems" and row["temperature"]]
    return {
        "questions": len(large),
        "one reply of the larger model": stats.interval(large).as_dict(),
        "larger model against five votes": stats.difference(large, five).verdict(),
        "tokens for one small reply": float(np.mean(tokens)),
        "tokens for one large reply": float(np.mean([row["out"] for row in rows])),
    }


def main() -> None:
    results = {
        "temperature": voting.WARM,
        "replies": voting.REPLIES,
        "results": {
            SMALL: {name: measure(SMALL, name) for name in SETS},
            LARGE: {"traps": measure(LARGE, "traps")},
        },
        "a larger model instead": bigger(),
        "jury formula, five voters": {f"{p:g}": voting.jury(p, FIVE) for p in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8)},
    }
    report.save(HERE, results)
    draw()


def draw() -> None:
    kz.use()
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.9), sharey=True, gridspec_kw={"wspace": 0.08})
    line = np.linspace(0, 1, 101)
    for ax, name in zip(axes, SETS, strict=True):
        known = {question.id: question.answer for question in voting.questions(name)}
        found = answers(SMALL, name)
        spots: dict[tuple[float, float], int] = {}
        for key, replies in found.items():
            spot = tuple(round(voting.chance(replies, known[key], voters) * 100, 6) for voters in (1, FIVE))
            spots[spot] = spots.get(spot, 0) + 1
        ax.plot([0, 100], [0, 100], color=kz.MUTED, linewidth=1)
        ax.plot(line * 100, [voting.jury(p, FIVE) * 100 for p in line], color=kz.QUIET, linewidth=2.5, zorder=1)
        for (one, five), number in spots.items():
            color = kz.SERIES[0] if five > one + 1e-6 else kz.SERIES[1] if five < one - 1e-6 else kz.MUTED
            ax.scatter(one, five, s=30 * number**0.7, color=color, alpha=0.8, linewidth=0, zorder=3, clip_on=False)
        ax.set(xlim=(-6, 106), ylim=(-6, 106), xticks=range(0, 101, 25), yticks=range(0, 101, 25))
        ax.set_aspect("equal")
        ax.grid()
        ax.set_xlabel("one reply is right, %")
        kz.tag(ax, SETS[name])
    axes[0].set_ylabel("vote of five is right, %")
    kz.heading(fig, *TITLE, x=axes[0].get_position().x0, y=0.9)
    kz.save(fig, HERE / "figure.png")


TITLE = (
    "A vote helps as long as wrong replies differ, and repeats a mistake that they share",
    "Qwen2.5 1.5B. A dot is a question, a larger dot is several. "
    "Grey curve: what a vote does when only one wrong answer is possible.",
)

if __name__ == "__main__":
    main()
