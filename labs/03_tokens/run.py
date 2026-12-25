"""Lab 3: how many tokens Polish needs compared with English, and what it means for the bill.

python labs/03_tokens/run.py      # uses the saved counts.csv, no network
"""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from promptlab import report
from promptlab import style as kz
from promptlab.tokens import COURSEWORK_PRICE, PRICES, PRICES_READ, PRICES_SOURCE, TOKENIZERS

HERE = Path(__file__).parent
LONG = 600  # English tokens on about one page
BILLED = "gpt-oss"  # tokenizer of the cloud model from the coursework
MODEL = "openai/gpt-oss-120b"


def load() -> dict[str, dict[str, np.ndarray]]:
    """Columns of counts.csv for each set of texts."""
    with (HERE / "counts.csv").open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    names = [name for name in rows[0] if name != "set"]
    return {
        part: {name: np.array([int(r[name]) for r in rows if r["set"] == part]) for name in names}
        for part in ("news", "commands", "coursework")
    }


def ratio(polish: np.ndarray, english: np.ndarray, draws: int = 4000) -> dict[str, float]:
    """Polish tokens for one English token, with a 95% bootstrap interval over pairs of sentences."""
    rows = np.random.default_rng(0).integers(len(polish), size=(draws, len(polish)))
    low, high = np.quantile(polish[rows].sum(axis=1) / english[rows].sum(axis=1), [0.025, 0.975])
    return {"value": polish.sum() / english.sum(), "low": low, "high": high}


def main() -> None:
    counts = load()
    news, coursework = counts["news"], counts["coursework"]
    ratios = {
        name: {part: ratio(counts[part][f"{name} pl"], counts[part][f"{name} en"]) for part in ("news", "commands")}
        for name in TOKENIZERS
    }
    hidden = {int(x) for part in counts.values() for x in part["request pl"] - part[f"{BILLED} pl"]}
    assert len(hidden) == 1, "the hidden part should be the same for every text"
    hidden = hidden.pop()
    single = news[f"{BILLED} pl"] / news[f"{BILLED} en"]
    average = {part: {k: float(counts[part][f"{BILLED} {k}"].mean()) for k in ("pl", "en")} for part in counts}
    request = {part: float(c["request pl"].sum() / c["request en"].sum()) for part, c in counts.items()}
    longer = ratios[BILLED]["news"]["value"]
    request["long text"] = (hidden + longer * LONG) / (hidden + LONG)
    same = sum(int((c[f"tiktoken {k}"] == c[f"{BILLED} {k}"]).sum()) for c in counts.values() for k in ("pl", "en"))
    million = {k: news[f"{BILLED} {k}"].sum() / news[f"characters {k}"].sum() * 1e6 for k in ("pl", "en")}

    report.save(
        HERE,
        {
            "pairs": {part: len(c["characters pl"]) for part, c in counts.items()},
            "characters, pl to en": float(news["characters pl"].sum() / news["characters en"].sum()),
            "all tokens in the news sentences": {
                name: {k: int(news[f"{name} {k}"].sum()) for k in ("pl", "en")} for name in TOKENIZERS
            },
            "ratio": ratios,
            "single pair, middle 90%": [float(q) for q in np.quantile(single, [0.05, 0.95])],
            "coursework pair": {
                "text": [int(coursework[f"{BILLED} {k}"][0]) for k in ("pl", "en")],
                "request": [int(coursework[f"request {k}"][0]) for k in ("pl", "en")],
                "ratio of texts": float(single_ratio(coursework, BILLED)),
                "ratio of requests": request["coursework"],
            },
            "hidden tokens in a request": hidden,
            "average tokens": average,
            "ratio of requests": request,
            "texts counted the same by tiktoken": [same, 2 * sum(len(c["characters pl"]) for c in counts.values())],
            "price": {
                "read": PRICES_READ.isoformat(),
                "source": PRICES_SOURCE,
                "model": MODEL,
                "now": [PRICES[MODEL].input, PRICES[MODEL].output],
                "coursework": [COURSEWORK_PRICE.input, COURSEWORK_PRICE.output],
                "input times higher": PRICES[MODEL].input / COURSEWORK_PRICE.input,
                "a million characters in, USD": {k: PRICES[MODEL].cost(v, 0) for k, v in million.items()},
            },
        },
    )
    draw(ratios, hidden, average, request)


def single_ratio(part: dict[str, np.ndarray], name: str) -> float:
    return part[f"{name} pl"][0] / part[f"{name} en"][0]


def draw(ratios: dict, hidden: int, average: dict, request: dict) -> None:
    kz.use()
    fig, (left, right) = plt.subplots(1, 2, figsize=(12.5, 4.8), width_ratios=[1.15, 1], gridspec_kw={"wspace": 0.2})
    names = list(ratios)
    for shift, part, color in ((-0.19, "news", kz.SERIES[0]), (0.19, "commands", kz.SERIES[1])):
        values = [ratios[name][part]["value"] for name in names]
        spread = [[r[part]["value"] - r[part]["low"], r[part]["high"] - r[part]["value"]] for r in ratios.values()]
        places = np.arange(len(names)) + shift
        left.barh(places, values, 0.34, color=color, xerr=np.array(spread).T, error_kw={"ecolor": kz.INK, "lw": 1})
        for place, value, name in zip(places, values, names, strict=True):
            end = ratios[name][part]["high"]
            left.text(end + 0.04, place, f"{value:.2f}", va="center_baseline", fontfamily=kz.MONO, fontsize=10)
    left.axvline(1, color=kz.INK, linewidth=1)
    left.text(1.02, -0.58, "as many as English", fontsize=10, color=kz.MUTED, va="center_baseline")
    left.set_yticks(range(len(names)), names, color=kz.INK, va="center_baseline")
    left.set(xlim=(0, 3), ylim=(len(names) - 0.5, -0.8), xlabel="Polish tokens for one English token")
    left.spines["left"].set_visible(False)
    left.text(2.98, 3.75, "1012 news sentences", color=kz.SERIES[0], ha="right", fontweight="semibold")
    left.text(2.98, 4.1, "296 voice commands", color=kz.SERIES[1], ha="right", fontweight="semibold")

    longer = ratios[BILLED]["news"]["value"]
    lengths = np.geomspace(3, 3000, 200)
    right.plot(lengths, (hidden + longer * lengths) / (hidden + lengths), color=kz.SERIES[0])
    for name, size, height, offset, side in (
        ("voice command", average["commands"]["en"], request["commands"], (12, -4), "left"),
        ("news sentence", average["news"]["en"], request["news"], (10, -8), "left"),
        (f"{LONG} tokens", LONG, request["long text"], (6, -20), "left"),
    ):
        right.plot(size, height, "o", color=kz.SERIES[0])
        label = f"{name}\n{height:.2f}"
        right.annotate(label, (size, height), xytext=offset, textcoords="offset points", va="center", ha=side)
    right.axhline(longer, color=kz.QUIET, linewidth=1)
    right.text(3, longer + 0.012, f"the text alone: {longer:.2f}", color=kz.MUTED, fontsize=10)
    right.set(
        xscale="log",
        xlim=(2.8, 3200),
        ylim=(1, 1.75),
        xlabel="English tokens in the message",
        yticks=[1, 1.2, 1.4, 1.6],
    )
    right.set_xticks([10, 100, 1000], ["10", "100", "1000"])
    right.set_ylabel("Polish request / English request")
    right.grid(axis="y")
    kz.tag(left, "text alone, five tokenizers")
    kz.tag(right, f"whole request, {hidden} hidden tokens")
    kz.heading(
        fig,
        "Polish costs more tokens, unless the tokenizer was made for Polish",
        "The same sentences in both languages. In a short request the hidden part of gpt-oss outweighs the difference.",
        x=left.get_position().x0,
        y=0.96,
    )
    kz.save(fig, HERE / "figure.png")


if __name__ == "__main__":
    main()
