"""Pictures for the table in the main README, labs 8, 10, 11 and 12. Drawn in the same way as in cards.py.

python labs/cards_apps.py
"""

import matplotlib.pyplot as plt
from cards import card, note

from promptlab import drawings, gather, report, reviews
from promptlab import style as kz


def pictures(ax, results: dict) -> None:
    """The same four subjects with the style in words and in codes."""
    rows = gather.read("08_drawings", "llama3.1")
    subjects = ("target", "flag", "snowman", "window")
    ax.axis("off")
    for line, way in enumerate(("words", "codes and example")):
        count = results["drawings"]["llama3.1"][way]["different colours in a series"]
        label = "colour names" if way == "words" else "colour codes"
        ax.figure.text(0.05, 0.915 - line * 0.47, f"{label}: {count:.0f} colours in a series", fontsize=15,
                       fontweight="semibold", color=kz.SERIES[line])  # fmt: skip
        for place, subject in enumerate(subjects):
            box = ax.figure.add_axes((0.05 + place * 0.23, 0.54 - line * 0.47, 0.21, 0.315))
            row = next(r for r in rows if (r["subject"], r["way"], r["repeat"]) == (subject, way, 1))
            box.set_facecolor("white")
            drawings.draw(box, drawings.read(row["text"]))
            for side in box.spines.values():
                side.set(visible=True, color=kz.GRID)


def assistant(ax, results: dict) -> None:
    found = results["answers"]["llama3.1"]["in the notes"]
    rows = {
        "search, words\nof the notes": found["search, same words"],
        "search,\nother words": found["search, other words"],
        "other words,\nall notes sent": found["all notes, other words"],
    }
    values = [row["right"]["value"] * 100 for row in rows.values()]
    ax.bar(range(3), values, 0.62, color=[kz.SERIES[0], kz.SERIES[1], kz.SERIES[0]])
    for place, value in enumerate(values):
        ax.text(place, value + 2, report.whole(value / 100) + "%", ha="center", fontsize=19, fontweight="semibold")
    ax.set_xticks(range(3), rows, fontsize=13, color=kz.INK)
    ax.set(ylim=(0, 116), yticks=[])
    ax.set_title("right answers from the notes", loc="left", fontsize=14, color=kz.MUTED)
    ax.spines["left"].set_visible(False)
    ax.figure.subplots_adjust(left=0.04, right=0.96, top=0.88, bottom=0.17)


def coder(ax, results: dict) -> None:
    writing = results["writing"]
    steps = {
        "written": writing["functions"],
        "pass three\nshown tests": writing["shown tests passed"],
        "pass also the\nhidden tests": writing["shown tests passed"] - writing["shown tests passed, hidden failed"],
    }
    ax.barh(range(3), steps.values(), 0.6, color=[kz.QUIET, kz.SERIES[0], kz.SERIES[2]])
    for place, value in enumerate(steps.values()):
        ax.text(value + 1.5, place, str(value), va="center_baseline", fontsize=20, fontweight="semibold")
    ax.set_yticks(range(3), steps, fontsize=14, color=kz.INK, va="center")
    ax.set(xlim=(0, 84), ylim=(2.5, -0.5), xticks=[])
    ax.set_title("functions of Llama 3.1 8B", loc="left", fontsize=14, color=kz.MUTED)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.figure.subplots_adjust(left=0.24, right=0.97, top=0.87, bottom=0.05)


def counting(ax, results: dict) -> None:
    found = results["counts"]["llama3.1"]
    for name, label, color, up in (
        ("error of the model", "the model counts", kz.SERIES[1], 1),
        ("error of the program", "the program counts", kz.SERIES[0], -1),
    ):
        values = [found[str(length)][name]["value"] for length in reviews.LENGTHS]
        ax.plot(reviews.LENGTHS, values, "o-", color=color, linewidth=3.5, markersize=10)
        note(ax, f"{values[-1]:.1f}", (60, values[-1]), (13, 0), color, fontsize=18, fontweight="semibold", ha="left")
        note(ax, label, (40, values[2]), (-8, 24 * up), color, fontsize=14, ha="right" if up > 0 else "center")
    ax.set(xlim=(7, 68), ylim=(-0.6, 5.4), yticks=[])
    ax.set_xticks(reviews.LENGTHS, reviews.LENGTHS, fontsize=13)
    ax.set_xlabel("reviews in the list", fontsize=13)
    ax.set_title("negative reviews: average error", loc="left", fontsize=14, color=kz.MUTED)
    ax.spines["left"].set_visible(False)
    ax.figure.subplots_adjust(left=0.04, right=0.96, top=0.88, bottom=0.16)


CARDS = {
    "08_images_and_slides": pictures,
    "10_study_assistant": assistant,
    "11_code_assistant": coder,
    "12_review_pipeline": counting,
}


def main() -> None:
    kz.use()
    for name, draw in CARDS.items():
        card(name, draw)
    plt.close("all")


if __name__ == "__main__":
    main()
