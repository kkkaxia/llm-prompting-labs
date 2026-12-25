"""Lab 1: the same question asked again and again at three temperatures, as a GIF for the main README.

python labs/01_temperature/animation.py      # uses the saved answers, no model needed

The question is the first problem of the test part, whatever the answers to it look like. Every cell shows the last line
of a saved reply, letter for letter; a long line keeps its end. Characters missing in the font are drawn as empty boxes.
The replies appear at a speed chosen for reading, which has nothing to do with the speed of the model.
The finished page comes first for a second, because it is the picture seen where a GIF does not play.
"""

from pathlib import Path

from PIL import Image, ImageColor, ImageDraw, ImageFont

from promptlab import collect, evaluate, report, tasks
from promptlab import style as kz

HERE = Path(__file__).parent
OUT = HERE.parents[1] / "docs" / "temperature.gif"
FONTS = Path(kz.__file__).parent / "fonts"
MODEL, TEMPERATURES = "qwen-0.5b", ("0", "0.7", "1.5")
WIDTH, HEIGHT, EDGE, GAP = 900, 664, 28, 18
SCALE = 2  # drawn larger and reduced, so that small letters stay smooth
TOP, ROW, REPEATS = 150, 40, 10
WHOLE, FIRST, STEP, LAST = 1000, 1100, 750, 3500  # milliseconds
COLORS = {tasks.RIGHT: kz.SERIES[2], tasks.WRONG: kz.SERIES[1], tasks.UNREAD: kz.MUTED}


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    # By default Pillow places letters in another way where the library fribidi is installed, as on GitHub.
    layout = ImageFont.Layout.BASIC
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), round(size * SCALE), layout_engine=layout)


class Page:
    """A picture with coordinates in final pixels."""

    def __init__(self) -> None:
        self.image = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), kz.PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def text(
        self, x: float, y: float, text: str, kind: ImageFont.FreeTypeFont, color: str = kz.INK, anchor="ls"
    ) -> None:
        self.draw.text((x * SCALE, y * SCALE), text, font=kind, fill=color, anchor=anchor)

    def box(self, x: float, y: float, w: float, h: float, color: str) -> None:
        self.draw.rectangle([x * SCALE, y * SCALE, (x + w) * SCALE - 1, (y + h) * SCALE - 1], fill=color)


def wrap(text: str, kind: ImageFont.FreeTypeFont, width: float) -> list[str]:
    lines = [""]
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if kind.getlength(longer) <= width * SCALE:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def last_line(reply: str) -> str:
    lines = [line for line in reply.splitlines() if any(character.isalnum() for character in line)]
    return "".join(c if c.isprintable() else " " for c in lines[-1]).strip() if lines else ""


def keep_end(text: str, kind: ImageFont.FreeTypeFont, width: float) -> str:
    if kind.getlength(text) <= width * SCALE:
        return text
    while kind.getlength("..." + text) > width * SCALE:
        text = text[1:]
    return "..." + text


def frame(shown: int, question: tasks.Example, columns: dict[str, list[dict]], results: dict) -> Image.Image:
    """The page with the first `shown` replies in every column."""
    page = Page()
    title, bold, body = font("Archivo-SemiBold", 23), font("Archivo-SemiBold", 15), font("Archivo-Regular", 15)
    mono, big = font("IBMPlexMono-Regular", 12), font("Archivo-SemiBold", 25)
    page.text(EDGE, 40, "One question, ten replies at three temperatures", title)
    for i, line in enumerate(wrap(f"{question.text} (right answer: {question.answer})", body, WIDTH - 2 * EDGE)):
        page.text(EDGE, 68 + 21 * i, line, body, kz.MUTED)
    width = (WIDTH - 2 * EDGE - 2 * GAP) / 3
    bottom = TOP + ROW * REPEATS + 14
    for number, name in enumerate(TEMPERATURES):
        x = EDGE + number * (width + GAP)
        page.box(x, TOP - 36, width, 26, kz.INK)
        page.text(x + 9, TOP - 18, f"temperature {name}", font("IBMPlexMono-Medium", 14), kz.PAPER)
        for i, row in enumerate(columns[name][:shown]):
            y, grade = TOP + ROW * i, evaluate.grade(row)
            page.box(x, y + 1, 4, ROW - 7, COLORS[grade])
            verdict = {tasks.UNREAD: "no clear answer"}.get(grade, f"{evaluate.read(row)}  {grade}")
            page.text(x + 12, y + 14, verdict, bold, COLORS[grade])
            page.text(x + 12, y + 30, keep_end(last_line(row["text"]), mono, width - 14), mono, kz.INK)
        found = results[name]
        for shift, value, label in (
            (0, found["same answer"], "same answers"),
            (width / 2, found["right"]["value"], "right answers"),
        ):
            page.text(x + shift, bottom + 48, f"{report.whole(value)}%", big)
            page.text(x + shift, bottom + 67, label, body, kz.MUTED)
    page.box(EDGE, bottom, WIDTH - 2 * EDGE, 1, kz.INK)
    questions = report.load(HERE)["questions"]["problems"]
    page.text(EDGE, bottom + 20, f"All {questions} problems, {REPEATS} replies to each, Qwen2.5 0.5B", body, kz.MUTED)
    return page.image.resize((WIDTH, HEIGHT), Image.LANCZOS)


def palette() -> Image.Image:
    """Every colour of the page in 16 steps from the paper, so that all frames share the same colours."""
    paper = ImageColor.getrgb(kz.PAPER)
    colors = [ImageColor.getrgb(color) for color in (kz.INK, *COLORS.values())]
    shades = [
        round(p + (c - p) * step / 15)
        for color in colors
        for step in range(16)
        for p, c in zip(paper, color, strict=True)
    ]
    image = Image.new("P", (1, 1))
    image.putpalette(shades)
    return image


def chosen() -> tuple[tasks.Example, dict[str, list[dict]]]:
    """The first test problem and its replies in the order in which they were asked."""
    question = tasks.problems("test")[0]
    rows = evaluate.select(
        collect.read("temperature", MODEL), set="problems", id=question.id, sampling=collect.OPEN_SAMPLING
    )
    return question, {
        name: sorted((r for r in rows if r["temperature"] == float(name)), key=lambda r: r["repeat"])
        for name in TEMPERATURES
    }


def totals() -> dict:
    return report.load(HERE)["results"][MODEL]["problems"]


def main() -> None:
    question, columns = chosen()
    frames = [frame(shown, question, columns, totals()) for shown in (REPEATS, *range(1, REPEATS + 1))]
    small = [picture.quantize(palette=palette(), dither=Image.Dither.NONE) for picture in frames]
    times = [WHOLE, FIRST, *[STEP] * (REPEATS - 2), LAST]
    small[0].save(OUT, save_all=True, append_images=small[1:], duration=times, loop=0, optimize=True, disposal=1)
    print(f"{OUT.name}: {OUT.stat().st_size / 1e6:.2f} MB, {sum(times) / 1000:.1f} s, {len(small)} frames")


if __name__ == "__main__":
    main()
