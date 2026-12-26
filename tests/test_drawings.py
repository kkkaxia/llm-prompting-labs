"""Drawings with a known content: right ones pass their test, slightly changed ones do not."""

import matplotlib.pyplot as plt
import numpy as np
import pytest

from promptlab import drawings

RIGHT = {
    "traffic light": '<rect x="30" y="5" width="40" height="90"/><circle cx="50" cy="20" r="10"/>'
    '<circle cx="50" cy="50" r="10"/><circle cx="50" cy="80" r="10"/>',
    "bar chart": '<rect x="10" y="70" width="15" height="20"/><rect x="30" y="60" width="15" height="30"/>'
    '<rect x="50" y="45" width="15" height="45"/><rect x="70" y="20" width="15" height="70"/>',
    "target": '<circle cx="50" cy="50" r="40"/><circle cx="50" cy="50" r="25"/><circle cx="50" cy="50" r="10"/>',
    "flag": '<rect x="10" y="20" width="80" height="20"/><rect x="10" y="40" width="80" height="20"/>'
    '<rect x="10" y="60" width="80" height="20"/>',
    "snowman": '<circle cx="50" cy="75" r="20"/><circle cx="50" cy="42" r="14"/><circle cx="50" cy="20" r="9"/>',
    "house": '<rect x="25" y="45" width="50" height="50"/><polygon points="20,45 80,45 50,15"/>',
    "die": '<rect x="10" y="10" width="80" height="80"/><circle cx="25" cy="25" r="7"/><circle cx="75" cy="25" r="7"/>'
    '<circle cx="50" cy="50" r="7"/><circle cx="25" cy="75" r="7"/><circle cx="75" cy="75" r="7"/>',
    "window": '<rect x="10" y="10" width="40" height="40"/><rect x="50" y="10" width="40" height="40"/>'
    '<rect x="10" y="50" width="40" height="40"/><rect x="50" y="50" width="40" height="40"/>',
    "no entry": '<circle cx="50" cy="50" r="40"/><rect x="25" y="43" width="50" height="14"/>',
    "face": '<circle cx="50" cy="50" r="40"/><circle cx="35" cy="40" r="5"/><circle cx="65" cy="40" r="5"/>'
    '<line x1="35" y1="70" x2="65" y2="70" stroke="#000"/>',
    "cart": '<rect x="15" y="30" width="70" height="30"/><circle cx="30" cy="68" r="8"/>'
    '<circle cx="70" cy="68" r="8"/>',
    "letter T": '<rect x="20" y="10" width="60" height="15"/><rect x="42" y="25" width="16" height="60"/>',
}


def svg(inside: str) -> str:
    return f'Here it is:\n```svg\n<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">{inside}</svg>\n```'


@pytest.mark.parametrize("subject", drawings.SUBJECTS)
def test_a_right_drawing_passes_only_its_own_test(subject):
    shapes = drawings.read(svg(RIGHT[subject]))
    assert [name for name in drawings.SUBJECTS if drawings.shows(name, shapes)] == [subject]


@pytest.mark.parametrize("subject", drawings.SUBJECTS)
def test_one_shape_too_many_or_too_few_is_noticed(subject):
    more = RIGHT[subject] + '<circle cx="5" cy="5" r="3"/>'
    fewer = RIGHT[subject][: RIGHT[subject].rindex("<")]
    assert not drawings.shows(subject, drawings.read(svg(more)))
    assert not drawings.shows(subject, drawings.read(svg(fewer)))


@pytest.mark.parametrize(
    ("subject", "old", "new"),
    [
        ("traffic light", 'cx="50" cy="80"', 'cx="60" cy="80"'),
        ("bar chart", 'y="45" width="15" height="45"', 'y="65" width="15" height="25"'),
        ("target", 'cx="50" cy="50" r="10"', 'cx="55" cy="50" r="10"'),
        ("snowman", 'r="14"', 'r="22"'),
        ("snowman", 'cy="75" r="20"', 'cy="85" r="20"'),  # the lowest circle does not fit into the picture
        ("house", 'points="20,45 80,45 50,15"', 'points="20,30 80,30 50,5"'),
        ("die", 'cx="75" cy="75"', 'cx="75" cy="50"'),
        ("window", 'x="50" y="50"', 'x="60" y="50"'),
        ("face", 'y1="70" x2="65" y2="70"', 'y1="30" x2="65" y2="30"'),
        ("cart", 'cx="70" cy="68"', 'cx="70" cy="20"'),
        ("letter T", 'x="42"', 'x="20"'),
    ],
)
def test_a_part_in_the_wrong_place_is_noticed(subject, old, new):
    assert old in RIGHT[subject]
    assert not drawings.shows(subject, drawings.read(svg(RIGHT[subject].replace(old, new))))


@pytest.mark.parametrize(
    ("reply", "reason"),
    [
        ("I cannot draw.", "no complete svg"),
        ("<svg><rect x='1'", "no complete svg"),
        (svg('<rect width="5" height="5">'), "broken XML"),
        (svg(""), "empty"),
        (svg("<text>hi</text>"), "text is not allowed"),
        (svg('<script href="x"/>'), "script is not allowed"),
        (svg('<circle cx="5" cy="5"/>'), "without a proper place"),
        (svg('<polygon points="1,2 3,4"/>'), "without a proper place"),
        (svg('<rect width="5" height="5" style="fill:red"/>'), "style"),
    ],
)
def test_replies_that_are_not_a_plain_drawing(reply, reason):
    with pytest.raises(drawings.BadDrawing, match=reason):
        drawings.read(reply)


def test_colours_and_outlines():
    shapes = drawings.read(drawings.EXAMPLE)
    assert drawings.colours(shapes) == drawings.PALETTE
    assert drawings.in_palette(shapes) and drawings.outlined(shapes)
    other = drawings.read(svg('<circle cx="5" cy="5" r="3" fill="#FFF" stroke="red" stroke-width="0"/>'))
    assert drawings.colours(other) == {"#ffffff"}
    assert not drawings.in_palette(other) and not drawings.outlined(other)


def test_the_example_gives_away_no_answer():
    shapes = drawings.read(drawings.EXAMPLE)
    assert not any(drawings.shows(subject, shapes) for subject in drawings.SUBJECTS)


def test_drawing_with_matplotlib_paints_the_right_colour():
    fig = plt.figure(figsize=(1, 1), dpi=100)
    ax = fig.add_axes((0, 0, 1, 1), facecolor="white")
    drawings.draw(ax, drawings.read(svg('<rect x="0" y="0" width="50" height="100" fill="#f28c28" stroke="none"/>')))
    fig.canvas.draw()
    pixels = np.asarray(fig.canvas.buffer_rgba())
    side = len(pixels)  # a screen with double density gives twice as many pixels
    assert tuple(pixels[side // 2, side // 4][:3]) == (0xF2, 0x8C, 0x28)
    assert tuple(pixels[side // 2, side * 3 // 4][:3]) == (255, 255, 255)
    plt.close(fig)
