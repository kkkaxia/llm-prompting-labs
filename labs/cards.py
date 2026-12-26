"""Draws the pictures for the table in the main README: one per lab, all of the same size.

python labs/cards.py
"""

from pathlib import Path

import matplotlib.pyplot as plt

from promptlab import collect, report
from promptlab import style as kz

LABS = Path(__file__).parent
OUT = LABS.parent / "docs" / "cards"


def card(name: str, draw) -> None:
    fig, ax = plt.subplots(figsize=(6, 4))
    draw(ax, report.load(LABS / name))
    fig.savefig(OUT / f"{name}.jpg", dpi=150, pil_kwargs={"quality": 92})
    plt.close(fig)


SAME_SIZE = {"bielik-1.5b": kz.SERIES[0], "qwen-1.5b": kz.SERIES[1]}


def note(ax, text: str, point, offset, color=kz.INK, **options) -> None:
    ax.annotate(text, point, xytext=offset, textcoords="offset points", color=color, va="center", **options)


def temperature(ax, results: dict) -> None:
    heat = (0, *collect.TEMPERATURES)
    for model, label, color, up in (
        ("qwen-1.5b", "Qwen 1.5B", kz.SERIES[1], 1),
        ("qwen-0.5b", "Qwen 0.5B", kz.SERIES[0], -1),
    ):
        found = results["results"][model]["commands en"]
        values = [found[f"{t:g}"]["right"]["value"] * 100 for t in heat]
        ax.plot(heat, values, "o-", color=color, linewidth=3.5, markersize=10)
        for place in (0, 2, -1):
            point, share = (heat[place], values[place]), report.whole(values[place] / 100)
            note(ax, f"{share}%", point, (0, 19 * up), ha="center", fontsize=15, fontweight="semibold")
        note(ax, label, (0.3, values[1]), (0, 22 * up), color, ha="center", fontsize=13)
    ax.set(xlim=(-0.12, 1.62), ylim=(20, 112), yticks=[])
    ax.set_xticks(heat, ["0", "0.3", "0.7", "1.0", "1.5"], fontsize=13)
    ax.set_xlabel("temperature", fontsize=13)
    ax.set_title("voice commands sorted right", loc="left", fontsize=14, color=kz.MUTED)
    ax.spines["left"].set_visible(False)
    ax.figure.subplots_adjust(left=0.04, right=0.96, top=0.88, bottom=0.16)


def models(ax, results: dict) -> None:
    found, kept = results["accuracy"], results["3-4 sentences"]
    rows = [
        ("word\nproblems", *(found[m]["problems"]["value"] * 100 for m in SAME_SIZE)),
        ("English\ncommands", *(found[m]["commands en"]["value"] * 100 for m in SAME_SIZE)),
        ("3-4 sentences\nin Polish", *(kept[m]["pl"]["value"] * 100 for m in SAME_SIZE)),
    ]
    for place, (_, *values) in enumerate(rows):
        ax.plot(values, [place, place], color=kz.QUIET, linewidth=5, zorder=1)
        for value, color in zip(values, SAME_SIZE.values(), strict=True):
            outside = 1 if value == max(values) else -1
            ax.plot(value, place, "o", color=color, markersize=15)
            note(ax, report.whole(value / 100) + "%", (value, place), (15 * outside, 0), color, fontsize=16,
                 ha="left" if outside > 0 else "right", fontweight="semibold")  # fmt: skip
    ax.set_yticks(range(3), [row[0] for row in rows], fontsize=13, color=kz.INK, va="center")
    ax.set(xlim=(8, 116), ylim=(2.5, -0.5), xticks=[])
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.figure.text(0.04, 0.92, "Bielik v3 1.5B", color=SAME_SIZE["bielik-1.5b"], fontsize=15, fontweight="semibold")
    ax.figure.text(0.36, 0.92, "Qwen2.5 1.5B", color=SAME_SIZE["qwen-1.5b"], fontsize=15, fontweight="semibold")
    ax.figure.subplots_adjust(left=0.24, right=0.98, top=0.87, bottom=0.04)


def tokens(ax, results: dict) -> None:
    names = ["GPT-2", "gpt-oss", "Bielik v3"]
    values = [results["ratio"][name]["news"]["value"] for name in names]
    ax.barh(range(3), values, 0.56, color=[kz.SERIES[0], kz.SERIES[0], kz.SERIES[1]])
    for place, value in enumerate(values):
        ax.text(max(value, 1) + 0.05, place, f"{value:.2f}", va="center_baseline", fontsize=17, fontweight="semibold")
    ax.axvline(1, color=kz.INK, linewidth=1.2)
    ax.set_yticks(range(3), names, fontsize=14, color=kz.INK, va="center_baseline")
    ax.set(xlim=(0, 3.2), ylim=(2.5, -0.5), xticks=[])
    ax.set_title("Polish tokens for one English token", loc="left", fontsize=14, color=kz.MUTED)
    for side in ("left", "bottom"):
        ax.spines[side].set_visible(False)
    ax.figure.subplots_adjust(left=0.2, right=0.97, top=0.87, bottom=0.05)


def ways(ax, results: dict) -> None:
    for model, label, color in (("qwen-1.5b", "Qwen 1.5B", kz.SERIES[1]), ("qwen-0.5b", "Qwen 0.5B", kz.SERIES[0])):
        found = results["results"][model]["problems"]
        values = [found[variant]["right"]["value"] * 100 for variant in ("direct", "steps")]
        ax.plot([0, 1], values, "o-", color=color, linewidth=3.5, markersize=11)
        for x, value, side, shift in ((0, values[0], "right", -14), (1, values[1], "left", 14)):
            note(
                ax, f"{report.whole(value / 100)}%", (x, value), (shift, 0), ha=side, fontsize=17, fontweight="semibold"
            )
        place = (0.62, values[0] + 0.62 * (values[1] - values[0]))
        above = model == "qwen-1.5b"
        note(ax, label, place, (-14, 16) if above else (14, -16), color, ha="right" if above else "left", fontsize=13)
    ax.set(xlim=(-0.4, 1.4), ylim=(-4, 70), yticks=[])
    ax.set_xticks([0, 1], ["answer at once", "step by step"], fontsize=13, color=kz.INK)
    ax.set_title("word problems solved", loc="left", fontsize=14, color=kz.MUTED)
    ax.spines["left"].set_visible(False)
    ax.figure.subplots_adjust(left=0.04, right=0.96, top=0.88, bottom=0.11)


def sampling(ax, results: dict) -> None:
    rows = [
        ("no limit", "1.5, no limit", kz.QUIET),
        ("top-k 40", "1.5, top-k 40", kz.SERIES[1]),
        ("top-p 0.9", "1.5, top-p 0.9", kz.SERIES[0]),
    ]
    bars(ax, [(label, results["limits"][name]["right"]["value"], color) for label, name, color in rows])
    ax.set_title("Qwen2.5 1.5B in Ollama: problems solved at 1.5", loc="left", fontsize=14, color=kz.MUTED)
    ax.figure.subplots_adjust(left=0.2, right=0.97, top=0.88, bottom=0.04)


def voting(ax, results: dict) -> None:
    found = results["results"]["qwen2.5:1.5b"]
    for place, name in enumerate(("problems", "traps")):
        for shift, voters, color in ((-0.2, "1", kz.QUIET), (0.2, "5", kz.SERIES[0])):
            value = found[name]["right"][voters]["value"]
            ax.bar(place + shift, value * 100, 0.36, color=color)
            ax.text(
                place + shift,
                value * 100 + 2,
                f"{report.whole(value)}%",
                ha="center",
                fontsize=18,
                fontweight="semibold",
            )
            ax.text(place + shift, 3, "one" if voters == "1" else "vote\nof five", ha="center", fontsize=13,
                    color=kz.INK if voters == "1" else kz.PAPER)  # fmt: skip
    ax.set_xticks(range(2), ["word problems", "trap problems"], fontsize=15, color=kz.INK)
    ax.set(ylim=(0, 100), yticks=[])
    ax.spines["left"].set_visible(False)
    ax.set_title("right answers of Qwen2.5 1.5B", loc="left", fontsize=14, color=kz.MUTED)
    ax.figure.subplots_adjust(left=0.05, right=0.95, top=0.88, bottom=0.12)


def database(ax, results: dict) -> None:
    arms = results["results"]["llama3.1"]["after an error"]["arms"]
    rows = [
        ("told that\nit failed", arms["told that it failed"]["right"]["value"], kz.QUIET),
        ("asked again", arms["asked again"]["right"]["value"], kz.QUIET),
        ("shown the\nmessage", arms["shown the message"]["right"]["value"], kz.SERIES[0]),
    ]
    bars(ax, rows)
    ax.set_title("refused queries repaired by Llama 3.1 8B", loc="left", fontsize=14, color=kz.MUTED)
    ax.figure.subplots_adjust(left=0.22, right=0.97, top=0.88, bottom=0.04)


def optimizer(ax, results: dict) -> None:
    rows = [
        ("plain, no\nexamples", "plain instruction", kz.QUIET),
        ("DSPy, 8 random\nexamples", "8 random examples", kz.QUIET),
        ("DSPy\nMIPROv2", "MIPROv2", kz.SERIES[1]),
        ("plain, 1 random\nof each category", "plain, 1 example of each", kz.SERIES[0]),
    ]
    bars(ax, [(label, results["families"][name]["right"]["value"], color) for label, name, color in rows])
    ax.set_title("Polish commands sorted right", loc="left", fontsize=14, color=kz.MUTED)
    ax.figure.subplots_adjust(left=0.24, right=0.97, top=0.88, bottom=0.04)


def bars(ax, rows: list[tuple[str, float, str]]) -> None:
    """Horizontal bars for shares, each with its percentage at the end."""
    for place, (_, value, color) in enumerate(rows):
        ax.barh(place, value * 100, 0.62, color=color)
        ax.text(
            value * 100 + 2, place, f"{report.whole(value)}%", va="center_baseline", fontsize=17, fontweight="semibold"
        )
    ax.set_yticks(range(len(rows)), [row[0] for row in rows], fontsize=13, color=kz.INK, va="center")
    ax.set(xlim=(0, 130 * max(row[1] for row in rows)), ylim=(len(rows) - 0.5, -0.5), xticks=[])
    ax.spines["bottom"].set_visible(False)


CARDS = {
    "01_temperature": temperature,
    "02_models": models,
    "03_tokens": tokens,
    "04_prompts": ways,
    "05_sampling": sampling,
    "06_voting": voting,
    "07_text_to_sql": database,
    "09_prompt_optimizer": optimizer,
}


def main() -> None:
    kz.use()
    OUT.mkdir(parents=True, exist_ok=True)
    for name, draw in CARDS.items():
        card(name, draw)


if __name__ == "__main__":
    main()
