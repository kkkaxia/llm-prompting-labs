"""A series of small pictures drawn by a language model as SVG, and tests of what is in them.

The subjects are chosen so that a program can check them: a traffic light has three circles one above another.
Whether a picture is nice is not checked.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from promptlab.gather import Request
from promptlab.models import Chat, Settings

NAVY, CREAM, ORANGE = "#1f3a5f", "#fff6e5", "#f28c28"
PALETTE = {NAVY, CREAM, ORANGE}
STROKE = 4.0
SIZE = 100
SHAPES = ("rect", "circle", "ellipse", "line", "polygon")
REPEATS = 4
WAYS = ("words", "codes", "codes and example")

SUBJECTS = {
    "traffic light": "a traffic light: one upright rectangle with three equal circles inside, one above another",
    "bar chart": "a bar chart: exactly four upright rectangles side by side, standing on the same level, each taller "
    "than the one on its left",
    "target": "a target: exactly three circles of different size with the same centre",
    "flag": "a flag: exactly three horizontal stripes, each one a rectangle of the same size, one above another",
    "snowman": "a snowman: exactly three circles one above another, the largest at the bottom, the smallest on top",
    "house": "a house: one square wall with one triangle on top of it as the roof",
    "die": "the side of a die that shows five: one square with five equal circles inside, four near the corners and "
    "one in the middle",
    "window": "a window: exactly four equal squares in two rows and two columns",
    "no entry": "a no entry sign: one large circle with one wide low rectangle in its middle",
    "face": "a face: one large circle, two small equal circles inside its upper half as eyes, and one line in its "
    "lower half as the mouth",
    "cart": "a cart: one wide rectangle with two equal circles under it as wheels, one near each end",
    "letter T": "the letter T made of two rectangles: a wide one on top and a tall narrow one under its middle",
}

IN_WORDS = "Style of the whole series: flat, thick outlines, navy blue and cream with one orange accent."
IN_CODES = (
    f"Style of the whole series: flat, every outline has stroke-width {STROKE:g}, and the only colours are "
    f"{NAVY} (navy), {CREAM} (cream) and {ORANGE} (orange)."
)
# An envelope is not on the list of subjects, so the example gives away no answer.
EXAMPLE = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
    f'<rect x="15" y="30" width="70" height="45" fill="{CREAM}" stroke="{NAVY}" stroke-width="4"/>'
    f'<polygon points="15,30 85,30 50,55" fill="{ORANGE}" stroke="{NAVY}" stroke-width="4"/></svg>'
)
RULES = (
    'You draw one simple picture as SVG code with viewBox="0 0 100 100". '
    "Use only these elements: rect, circle, ellipse, line, polygon. No text, no groups, no gradients, no CSS. "
    "Reply with the SVG code only."
)


@dataclass(frozen=True)
class Shape:
    kind: str
    left: float
    top: float
    right: float
    bottom: float
    fill: str
    stroke: str
    width: float
    points: tuple[tuple[float, float], ...] = ()

    @property
    def wide(self) -> float:
        return self.right - self.left

    @property
    def high(self) -> float:
        return self.bottom - self.top

    @property
    def x(self) -> float:
        return (self.left + self.right) / 2

    @property
    def y(self) -> float:
        return (self.top + self.bottom) / 2


class BadDrawing(ValueError):
    """The reply is not a drawing made only of the allowed elements."""


def chat(subject: str, way: str) -> Chat:
    style = IN_WORDS if way == "words" else IN_CODES
    messages = [{"role": "system", "content": f"{RULES}\n{style}"}]
    if way == "codes and example":
        messages += [{"role": "user", "content": "Draw an envelope."}, {"role": "assistant", "content": EXAMPLE}]
    return [*messages, {"role": "user", "content": f"Draw {SUBJECTS[subject]}."}]


def plan(model: str, folder: Path) -> Iterable[Request]:
    settings = Settings(temperature=0.7, max_tokens=700, context=4096)
    for repeat in range(REPEATS):
        for way in WAYS:
            for subject in SUBJECTS:
                name = {"subject": subject, "way": way, "repeat": repeat}
                yield Request(name, chat(subject, way), settings)


def read(reply: str) -> list[Shape]:
    """The shapes of a drawing. Anything outside the allowed elements makes the whole drawing invalid."""
    found = re.search(r"<svg\b.*?</svg>", reply, re.S)
    if not found:
        raise BadDrawing("no complete svg element")
    try:
        root = ET.fromstring(found[0])
    except ET.ParseError as error:
        raise BadDrawing(f"broken XML: {error}") from error
    shapes = [_shape(element) for element in root]
    if not shapes:
        raise BadDrawing("empty drawing")
    return shapes


def _shape(element: ET.Element) -> Shape:
    kind = element.tag.rpartition("}")[2]
    if kind not in SHAPES or len(element):
        raise BadDrawing(f"element {kind} is not allowed")
    if "style" in element.attrib or "transform" in element.attrib:
        raise BadDrawing("style and transform are not allowed")
    try:
        box, points = _place(kind, element.attrib)
        width = _number(element.get("stroke-width", "1"))
    except (KeyError, ValueError) as error:
        raise BadDrawing(f"{kind} without a proper place: {error}") from error
    fill = "none" if kind == "line" else element.get("fill", "#000000")
    return Shape(kind, *box, _colour(fill), _colour(element.get("stroke", "none")), width, points)


def _number(text: str) -> float:
    return float(text.strip().removesuffix("px"))


def _place(kind: str, given: dict) -> tuple[tuple[float, float, float, float], tuple]:
    def get(name: str, default: str | None = None) -> float:
        return _number(given[name] if default is None else given.get(name, default))

    if kind == "rect":
        x, y = get("x", "0"), get("y", "0")
        return (x, y, x + get("width"), y + get("height")), ()
    if kind in ("circle", "ellipse"):
        x, y = get("cx", "0"), get("cy", "0")
        a, b = (get("r"), get("r")) if kind == "circle" else (get("rx"), get("ry"))
        return (x - a, y - b, x + a, y + b), ()
    if kind == "line":
        points = ((get("x1", "0"), get("y1", "0")), (get("x2", "0"), get("y2", "0")))
    else:
        numbers = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", given["points"])]
        if len(numbers) < 6 or len(numbers) % 2:
            raise ValueError("odd points")
        points = tuple(zip(numbers[::2], numbers[1::2], strict=True))
    xs, ys = zip(*points, strict=True)
    return (min(xs), min(ys), max(xs), max(ys)), points


def _colour(value: str) -> str:
    value = value.strip().lower()
    if re.fullmatch(r"#[0-9a-f]{3}", value):
        return "#" + "".join(2 * digit for digit in value[1:])
    return value


# What can be said about a drawing


def colours(shapes: list[Shape]) -> set[str]:
    """Colours that are really used: a stroke of zero width has none."""
    used = {shape.fill for shape in shapes} | {shape.stroke for shape in shapes if shape.width > 0}
    return used - {"none", "transparent"}


def in_palette(shapes: list[Shape]) -> bool:
    return colours(shapes) <= PALETTE


def outlined(shapes: list[Shape]) -> bool:
    """Every shape has an outline of the asked width."""
    return all(shape.stroke != "none" and shape.width == STROKE for shape in shapes)


def _same(values: Iterable[float], within: float = 2.0) -> bool:
    values = list(values)
    return max(values) - min(values) <= within


def _split(shapes: list[Shape], circles: int, rects: int, others: int = 0) -> tuple[list, list, list] | None:
    """Circles and rectangles from top to bottom, if there are exactly as many as asked."""
    round_ = sorted((s for s in shapes if s.kind in ("circle", "ellipse")), key=lambda s: s.y)
    square = sorted((s for s in shapes if s.kind == "rect"), key=lambda s: s.y)
    rest = [s for s in shapes if s not in round_ and s not in square]
    if (len(round_), len(square), len(rest)) != (circles, rects, others):
        return None
    return round_, square, rest


def _inside(inner: Shape, outer: Shape, slack: float = 2.0) -> bool:
    return (
        inner.left >= outer.left - slack
        and inner.right <= outer.right + slack
        and inner.top >= outer.top - slack
        and inner.bottom <= outer.bottom + slack
    )


def _apart(shapes: list[Shape], slack: float = 1.0) -> bool:
    """One above another without covering each other."""
    return all(low.top >= high.bottom - slack for high, low in zip(shapes, shapes[1:], strict=False))


def _traffic_light(shapes) -> bool:
    found = _split(shapes, 3, 1)
    if not found:
        return False
    lights, (box,), _ = found
    return (
        box.high > box.wide
        and all(_inside(light, box) for light in lights)
        and _apart(lights)
        and _same(light.x for light in lights)
        and _same(light.wide for light in lights)
    )


def _bar_chart(shapes) -> bool:
    found = _split(shapes, 0, 4)
    if not found:
        return False
    bars = sorted(found[1], key=lambda s: s.x)
    side_by_side = all(b.left >= a.right - 1 for a, b in zip(bars, bars[1:], strict=False))
    growing = all(b.high > a.high for a, b in zip(bars, bars[1:], strict=False))
    return side_by_side and growing and _same(bar.bottom for bar in bars)


def _target(shapes) -> bool:
    found = _split(shapes, 3, 0)
    if not found:
        return False
    rings = found[0]
    return _same(r.x for r in rings) and _same(r.y for r in rings) and len({r.wide for r in rings}) == 3


def _flag(shapes) -> bool:
    found = _split(shapes, 0, 3)
    if not found:
        return False
    stripes = found[1]
    return (
        _apart(stripes)
        and all(s.wide > s.high for s in stripes)
        and all(_same(getattr(s, side) for s in stripes) for side in ("left", "wide", "high"))
    )


def _snowman(shapes) -> bool:
    found = _split(shapes, 3, 0)
    if not found:
        return False
    top, middle, bottom = found[0]
    return top.wide < middle.wide < bottom.wide and _same(s.x for s in found[0]) and top.y < middle.y < bottom.y


def _house(shapes) -> bool:
    found = _split(shapes, 0, 1, 1)
    if not found:
        return False
    _, (wall,), (roof,) = found
    return (
        len(set(roof.points)) == 3
        and _same((wall.wide, wall.high))
        and abs(roof.bottom - wall.top) <= 4
        and _same((roof.x, wall.x), 4)
    )


def _die(shapes) -> bool:
    found = _split(shapes, 5, 1)
    if not found:
        return False
    dots, (side,), _ = found
    if not (_same((side.wide, side.high)) and _same(d.wide for d in dots) and all(_inside(d, side) for d in dots)):
        return False
    places = {
        (0 if abs(d.x - side.x) <= 2 else d.x - side.x, 0 if abs(d.y - side.y) <= 2 else d.y - side.y) for d in dots
    }
    signs = {((x > 0) - (x < 0), (y > 0) - (y < 0)) for x, y in places}
    return signs == {(0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)}


def _window(shapes) -> bool:
    found = _split(shapes, 0, 4)
    if not found:
        return False
    panes = found[1]
    upper, lower = sorted(panes[:2], key=lambda s: s.x), sorted(panes[2:], key=lambda s: s.x)
    return (
        all(_same((p.wide, p.high)) for p in panes)
        and _same(p.wide for p in panes)
        and all(_same(p.y for p in row) and row[1].left >= row[0].right - 1 for row in (upper, lower))
        and all(_same(p.x for p in column) and _apart(list(column)) for column in zip(upper, lower, strict=True))
    )


def _no_entry(shapes) -> bool:
    found = _split(shapes, 1, 1)
    if not found:
        return False
    (disc,), (bar,), _ = found
    return _inside(bar, disc) and bar.wide > 2 * bar.high and _same((bar.x, disc.x), 3) and _same((bar.y, disc.y), 3)


def _face(shapes) -> bool:
    found = _split(shapes, 3, 0, 1)
    if not found or found[2][0].kind != "line":
        return False
    head, *eyes = sorted(found[0], key=lambda s: -s.wide)
    mouth = found[2][0]
    return (
        _same(e.wide for e in eyes)
        and _same(e.y for e in eyes)
        and eyes[0].wide < head.wide / 2
        and all(_inside(e, head) and e.y < head.y for e in eyes)
        and (eyes[0].x - head.x) * (eyes[1].x - head.x) < 0
        and _inside(mouth, head)
        and mouth.y > head.y
    )


def _cart(shapes) -> bool:
    found = _split(shapes, 2, 1)
    if not found:
        return False
    wheels, (box,), _ = found
    left, right = sorted(wheels, key=lambda s: s.x)
    return (
        box.wide > box.high
        and _same(w.wide for w in wheels)
        and _same(w.y for w in wheels)
        and left.x < box.x < right.x
        and left.right <= right.left + 1
        and all(w.y >= box.bottom - 2 and w.top <= box.bottom + 4 for w in wheels)
        and all(box.left - 4 <= w.x <= box.right + 4 for w in wheels)
    )


def _letter_t(shapes) -> bool:
    found = _split(shapes, 0, 2)
    if not found:
        return False
    top, stem = found[1]
    return (
        top.wide > top.high
        and stem.high > stem.wide
        and top.wide > stem.wide
        and _same((top.x, stem.x), 3)
        and abs(stem.top - top.bottom) <= 4
    )


TESTS: dict[str, Callable[[list[Shape]], bool]] = {
    "traffic light": _traffic_light,
    "bar chart": _bar_chart,
    "target": _target,
    "flag": _flag,
    "snowman": _snowman,
    "house": _house,
    "die": _die,
    "window": _window,
    "no entry": _no_entry,
    "face": _face,
    "cart": _cart,
    "letter T": _letter_t,
}


FRAME = Shape("rect", 0, 0, SIZE, SIZE, "none", "none", 0)


def shows(subject: str, shapes: list[Shape]) -> bool:
    """The drawing has exactly the parts that were asked for, in the right places, and none reaches outside."""
    return TESTS[subject](shapes) and all(_inside(shape, FRAME, slack=0) for shape in shapes)


def draw(ax, shapes: list[Shape]) -> None:
    """Paint the shapes with matplotlib. Nothing in a reply is run or opened in a browser."""
    from matplotlib import colors, patches

    def paint(value: str) -> str:
        return value if value != "none" and colors.is_color_like(value) else "none"

    points = ax.get_window_extent().width / ax.figure.dpi * 72 / SIZE
    for s in shapes:
        look = {"facecolor": paint(s.fill), "edgecolor": paint(s.stroke), "linewidth": s.width * points}
        if s.stroke == "none":
            look["linewidth"] = 0
        if s.kind == "rect":
            ax.add_patch(patches.Rectangle((s.left, s.top), s.wide, s.high, **look))
        elif s.kind in ("circle", "ellipse"):
            ax.add_patch(patches.Ellipse((s.x, s.y), s.wide, s.high, **look))
        elif s.kind == "polygon":
            ax.add_patch(patches.Polygon(s.points, **look))
        else:
            ax.plot(*zip(*s.points, strict=True), color=paint(s.stroke), linewidth=s.width * points)
    ax.set(xlim=(0, SIZE), ylim=(SIZE, 0), xticks=[], yticks=[], aspect="equal")
