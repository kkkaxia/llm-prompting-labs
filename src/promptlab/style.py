"""Shared chart and map style for the kkkaxia repositories.

Colours and fonts follow the author's CV: navy ink on warm paper, orange accents,
small monospaced tags and bounding boxes that look like image annotations.

Usage:
    import kz_style as kz
    kz.use()
    fig, ax = plt.subplots(figsize=kz.WIDE)
    ax.bar(names, values, color=kz.SERIES[0])
    kz.title(ax, "Pharmacies per district", "Lublin, OpenStreetMap, May 2026")
    kz.save(fig, "docs/figures/pharmacies.png")
"""

from __future__ import annotations

from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle

INK = "#1e2648"  # text, frames, tags
PAPER = "#f6f1e6"  # background
AMBER = "#ffa21f"  # tags on navy
ACCENT = "#b5470f"  # annotation boxes and accent text on paper
MUTED = "#656b85"  # secondary text
GRID = "#ddd6c7"  # gridlines, inactive borders
QUIET = "#b9bccb"  # context marks next to one highlighted series

# Fixed order, never cycled. Checked for colour-blind readers on PAPER.
# Maps, scatter plots and small multiples may use only the first three.
SERIES = ["#3d52a8", "#d9560b", "#068c72", "#c98200", "#8c3f80", "#4f86cc"]

SEQUENTIAL = LinearSegmentedColormap.from_list("kz_seq", ["#dfe2ee", "#a3add2", "#6474b4", "#3b4c92", INK])
DIVERGING = LinearSegmentedColormap.from_list("kz_div", [INK, "#7d8ac0", "#d9d5cc", "#e39a6b", ACCENT])

WIDE = (10, 5.6)
SQUARE = (8, 8)
SMALL = (6, 4)

_FONTS = Path(__file__).resolve().parent / "fonts"
MONO = "IBM Plex Mono"


def use() -> None:
    """Register the fonts and set the matplotlib defaults."""
    for path in _FONTS.glob("*.ttf"):
        font_manager.fontManager.addfont(str(path))
    mpl.rcParams.update(
        {
            "font.family": "Archivo",
            "font.size": 11,
            "text.color": INK,
            "figure.facecolor": PAPER,
            "figure.dpi": 110,
            "savefig.facecolor": PAPER,
            "savefig.dpi": 200,
            "axes.facecolor": PAPER,
            "axes.edgecolor": INK,
            "axes.labelcolor": MUTED,
            "axes.linewidth": 0.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "axes.prop_cycle": mpl.cycler(color=SERIES),
            "axes.grid": False,
            "grid.color": GRID,
            "grid.linewidth": 0.8,
            "xtick.color": MUTED,
            "ytick.color": MUTED,
            "xtick.major.size": 0,
            "ytick.major.size": 0,
            "lines.linewidth": 2,
            "lines.markersize": 7,
            "legend.frameon": False,
            "image.cmap": "gray",
        }
    )


def title(ax, text: str, note: str | None = None) -> None:
    """Left-aligned title with an optional muted second line."""
    ax.set_title(text, loc="left", fontsize=15, fontweight="semibold", color=INK, pad=30 if note else 12)
    if note:
        ax.annotate(
            note,
            xy=(0, 1),
            xycoords="axes fraction",
            xytext=(0, 11),
            textcoords="offset points",
            fontsize=10.5,
            color=MUTED,
            va="bottom",
            annotation_clip=False,
        )


def tag(ax, text: str, x: float = 0.0, y: float = 1.0, *, dark: bool = True) -> None:
    """Small monospaced tag sitting on the top-left corner of the axes, as in the CV."""
    ax.annotate(
        f" {text.lower()} ",
        xy=(x, y),
        xycoords="axes fraction",
        xytext=(2.25, 2.25),  # the padding of the tag, so that its edge lines up with the frame
        textcoords="offset points",
        ha="left",
        va="bottom",
        fontfamily=MONO,
        fontsize=9,
        color=PAPER if dark else INK,
        annotation_clip=False,
        bbox=dict(boxstyle="square,pad=0.25", facecolor=INK if dark else AMBER, edgecolor="none"),
    )


def frame(ax) -> None:
    """Thin ink frame around an image or a map; call it after plotting."""
    ax.set(xticks=[], yticks=[], xlabel="", ylabel="")
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color(INK)
        spine.set_linewidth(0.9)


def picture(ax, image, label: str | None = None, *, dark: bool = True, **options) -> None:
    """Show a picture without axes, with a thin frame and a tag above its corner."""
    if image.ndim == 2 and image.dtype.name == "uint8":
        options = {"vmin": 0, "vmax": 255, **options}
    ax.imshow(image, **options)
    frame(ax)
    if label:
        tag(ax, label, dark=dark)


def heading(fig, text: str, note: str, *, x: float = 0.0, y: float = 1.0) -> None:
    """Title and note above a whole figure with several panels; y is the bottom of the note."""
    fig.text(x, y + 0.42 / fig.get_figheight(), text, fontsize=17, fontweight="semibold", color=INK, va="bottom")
    fig.text(x, y + 0.12 / fig.get_figheight(), note, fontsize=11, color=MUTED, va="bottom")


def box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    label: str | None = None,
    *,
    color: str = ACCENT,
    label_side: str = "top",
    align: str = "left",
    size: float = 9,
) -> None:
    """Annotation box with corner handles and a label, in data coordinates.

    (x, y) is the lower-left corner on a normal axis and the upper-left corner on an image axis.
    label_side and align move the label when it would cover something; size scales the whole box.
    """
    ax.add_patch(Rectangle((x, y), w, h, fill=False, edgecolor=color, linewidth=size / 5, zorder=6))
    ax.plot(
        [x, x + w, x, x + w],
        [y, y, y + h, y + h],
        linestyle="none",
        marker="s",
        markersize=size / 1.8,
        markerfacecolor="white",
        markeredgecolor=color,
        markeredgewidth=size / 6.5,
        zorder=7,
    )
    if label is None:
        return
    inverted = ax.yaxis_inverted()
    top = min(y, y + h) if inverted else max(y, y + h)
    bottom = max(y, y + h) if inverted else min(y, y + h)
    gap = size * 0.6
    anchor, offset, va = (top, gap, "bottom") if label_side == "top" else (bottom, -gap, "top")
    ax.annotate(
        label,
        xy=(x if align == "left" else x + w, anchor),
        xytext=(0, offset),
        textcoords="offset points",
        ha=align,
        va=va,
        fontfamily=MONO,
        fontsize=size,
        color="white",
        zorder=8,
        bbox=dict(boxstyle="square,pad=0.3", facecolor=color, edgecolor="none"),
    )


def hbar(ax, names, values, *, highlight=(), fmt="{:.0f}", color=SERIES[0], accent=SERIES[1]) -> None:
    """Ranked horizontal bars: one colour, chosen rows in the accent, the value at the end of the bar."""
    names, values, highlight = list(names), list(values), set(highlight)
    colors = [accent if n in highlight else (QUIET if highlight else color) for n in names]
    ax.barh(range(len(names)), values, height=0.56, color=colors)
    ax.set_yticks(range(len(names)), names, color=INK, va="center_baseline")
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    span = max(values) if values else 1
    for i, v in enumerate(values):
        ax.text(v + span * 0.012, i, fmt.format(v), va="center_baseline", fontfamily=MONO, fontsize=10, color=INK)
    ax.set_xlim(0, span * 1.12)


def save(fig, path: str | Path) -> Path:
    """Save with the paper background and an even margin."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.3)
    plt.close(fig)
    return path
