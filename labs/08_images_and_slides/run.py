"""Lab 8: pictures in one style and slides from a short text, both checked by a program.

python labs/08_images_and_slides/run.py      # uses the saved replies, no model needed
"""

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import drawings, gather, groups, palette, report, slides
from promptlab import style as kz

HERE = Path(__file__).parent
MODELS = {"llama3.1": "Llama 3.1 8B", "gemma3:1b": "Gemma 3 1B"}
PICTURES = Path(__file__).resolve().parent / "pictures"
if not PICTURES.exists():  # the script is run from a copy by a test
    PICTURES = slides.DATA.parent / "labs" / "08_images_and_slides" / "pictures"
CODES = {"navy": drawings.NAVY, "cream": drawings.CREAM, "orange": drawings.ORANGE}


def shapes(row: dict) -> list:
    try:
        return drawings.read(row["text"])
    except drawings.BadDrawing:
        return []


def measure_drawings(rows: list[dict]) -> dict:
    checks = {
        "proper SVG": lambda row: bool(shapes(row)),
        "shows the subject": lambda row: bool(shapes(row)) and drawings.shows(row["subject"], shapes(row)),
        "only the three colours": lambda row: bool(shapes(row)) and drawings.in_palette(shapes(row)),
        "asked outline": lambda row: bool(shapes(row)) and drawings.outlined(shapes(row)),
    }
    result, found = {}, {}
    for way in drawings.WAYS:
        chosen = [row for row in rows if row["way"] == way]
        found[way] = {name: groups.means(chosen, "subject", check) for name, check in checks.items()}
        result[way] = {name: groups.interval(chosen, "subject", check).as_dict() for name, check in checks.items()}
        series = [
            set().union(*(drawings.colours(shapes(r)) for r in chosen if r["repeat"] == i))
            for i in range(drawings.REPEATS)
        ]
        result[way]["different colours in a series"] = float(np.mean([len(colours) for colours in series]))
    for second, first in (("codes", "words"), ("codes and example", "codes"), ("codes and example", "words")):
        result[f"{second} against {first}"] = {
            name: groups.difference(found[second][name], found[first][name]).verdict() for name in checks
        }
    return result


def by_subject(rows: list[dict]) -> dict:
    chosen = [row for row in rows if row["way"] == "codes and example"]
    return groups.means(
        chosen, "subject", lambda row: bool(shapes(row)) and drawings.shows(row["subject"], shapes(row))
    )


def deck(row: dict) -> list[dict]:
    try:
        return slides.read(row["text"])
    except slides.BadDeck:
        return []


BRIEFS = slides.briefs()
CHECKS = {
    "proper JSON": lambda row: bool(deck(row)),
    "asked form": lambda row: bool(deck(row)) and not slides.form_errors(deck(row)),
    "no number missing": lambda row: bool(deck(row)) and not slides.missing(deck(row), BRIEFS[row["brief"]]),
    "no number invented": lambda row: bool(deck(row)) and not slides.invented(deck(row), BRIEFS[row["brief"]]),
    "form and numbers": lambda row: not slides.complaints(row["text"], BRIEFS[row["brief"]]),
}


def kept(row: dict) -> float:
    """Share of the numbers of the text that stand on the slides."""
    wanted = slides.numbers(BRIEFS[row["brief"]]["text"])
    return 1 - len(slides.missing(deck(row), BRIEFS[row["brief"]])) / len(wanted)


def measure_slides(rows: list[dict], repairs: list[dict]) -> dict:
    result, form_and_numbers = {}, CHECKS["form and numbers"]
    for way in slides.WAYS:
        chosen = [row for row in rows if row["way"] == way]
        result[way] = {name: groups.interval(chosen, "brief", check).as_dict() for name, check in CHECKS.items()}
        result[way]["numbers kept"] = groups.interval(chosen, "brief", kept).as_dict()
    first = {way: groups.means([r for r in rows if r["way"] == way], "brief", form_and_numbers) for way in slides.WAYS}
    result["schema against described"] = groups.difference(first["schema"], first["described"]).verdict()

    # A second try may also succeed by luck. How often that happens is known from the other replies to the same text.
    schema = [row for row in rows if row["way"] == "schema"]
    broken = {(row["brief"], row["repeat"]): row for row in schema if not form_and_numbers(row)}

    def luck(row: dict) -> float:
        others = [o for o in schema if o["brief"] == row["brief"] and o["repeat"] != row["repeat"]]
        return float(np.mean([form_and_numbers(other) for other in others]))

    after = groups.means(repairs, "brief", form_and_numbers)
    asked_anew = groups.means(broken.values(), "brief", luck)
    assert broken.keys() == {(row["brief"], row["repeat"]) for row in repairs}
    result["repair"] = {
        "decks": len(repairs),
        "of": len(schema),
        "sent back unchanged": sum(row["text"] == broken[row["brief"], row["repeat"]]["text"] for row in repairs),
        "form and numbers": groups.interval(repairs, "brief", form_and_numbers).as_dict(),
        "another reply instead": float(np.mean(list(asked_anew.values()))),
        "repair against another reply": groups.difference(after, asked_anew).verdict(),
        "numbers kept before": float(np.mean(list(groups.means(broken.values(), "brief", kept).values()))),
        "numbers kept after": float(np.mean(list(groups.means(repairs, "brief", kept).values()))),
    }
    fixed = {(row["brief"], row["repeat"]): row for row in repairs}
    final = [fixed.get((row["brief"], row["repeat"]), row) for row in schema]
    result["schema and one repair"] = groups.interval(final, "brief", form_and_numbers).as_dict()
    return result


def picture_of_a_desk() -> dict:
    colours = palette.pixels(PICTURES / "desk.png")
    return {
        "near the codes": palette.shares(colours, CODES),
        "hardly different from the codes": 1 - palette.shares(colours, CODES, near=5)["other"],
        "most frequent": {code: share for code, share in palette.main_colours(colours, 4)},
    }


def main() -> None:
    drawn = {model: gather.read("08_drawings", model) for model in MODELS}
    decks = {model: gather.read("08_slides", model) for model in MODELS}
    repairs = {model: gather.read("08_repairs", model) for model in MODELS}
    results = {
        "subjects": len(drawings.SUBJECTS),
        "drawings of a subject": drawings.REPEATS,
        "drawings": {model: measure_drawings(rows) for model, rows in drawn.items()},
        "subject shown, codes and example": {model: by_subject(rows) for model, rows in drawn.items()},
        "texts": len(BRIEFS),
        "decks of a text": slides.REPEATS,
        "slides": {model: measure_slides(decks[model], repairs[model]) for model in MODELS},
        "picture of a desk": picture_of_a_desk(),
    }
    report.save(HERE, results)
    draw(results, drawn["llama3.1"])


def draw(results: dict, rows: list[dict]) -> None:
    """The first series of the larger model in every way of asking, and how often the whole series follows the rules."""
    kz.use()
    subjects = list(drawings.SUBJECTS)[:8]
    fig = plt.figure(figsize=(12.5, 5.6))
    grid = fig.add_gridspec(3, 11, wspace=0.12, hspace=0.42, width_ratios=[1] * 8 + [0.35, 2.2, 0.01])
    for line, way in enumerate(drawings.WAYS):
        for place, subject in enumerate(subjects):
            ax = fig.add_subplot(grid[line, place])
            row = next(r for r in rows if (r["subject"], r["way"], r["repeat"]) == (subject, way, 0))
            found = shapes(row)
            ax.set_facecolor("white")
            if found:
                drawings.draw(ax, found)
            else:
                ax.set(xlim=(0, 1), ylim=(0, 1), xticks=[], yticks=[], aspect="equal")
                ax.text(0.5, 0.5, "not a\ndrawing", ha="center", va="center", fontsize=9, color=kz.MUTED)
            right = bool(found) and drawings.shows(subject, found)
            for side in ax.spines.values():
                side.set(visible=True, color=kz.SERIES[2] if right else kz.GRID, linewidth=2.6 if right else 1)
            if line == 0:
                ax.set_title(subject, fontsize=10, color=kz.INK)
            if place == 0:
                many = results["drawings"]["llama3.1"][way]["different colours in a series"]
                kz.tag(ax, f"{NAMES[way]}: {many:g} colours", y=1.3 if line == 0 else 1.02)
        ax = fig.add_subplot(grid[line, 9])
        for row_place, (model, label) in enumerate(MODELS.items()):
            share = results["drawings"][model][way]["shows the subject"]
            color = kz.SERIES[row_place]
            ax.plot([share["low"] * 100, share["high"] * 100], [row_place] * 2, color=color, linewidth=3)
            ax.plot(share["value"] * 100, row_place, "o", color=color, markersize=9)
            ax.text(
                share["value"] * 100,
                row_place - 0.3,
                f"{label}: {report.whole(share['value'])}%",
                ha="center",
                fontsize=9.5,
                color=color,
            )
        ax.set(xlim=(-12, 112), ylim=(1.5, -0.9), yticks=[], xticks=[0, 50, 100])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="x")
        if line == 0:
            ax.set_title("right parts, %", fontsize=10, color=kz.INK)
    kz.heading(fig, *TITLE, x=0.125, y=0.985)
    kz.save(fig, HERE / "figure.png")


NAMES = {"words": "style in words", "codes": "style in codes", "codes and example": "codes and an example"}
TITLE = (
    "With colour codes a series has one style, but most drawings have wrong parts",
    "First series of Llama 3.1 8B, 8 of 12 subjects. Green frame: exactly the parts that were asked for. "
    "Colours: mean of four series. Right: 95% intervals.",
)

if __name__ == "__main__":
    main()
