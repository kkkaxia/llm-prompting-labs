"""How much of a picture has the colours that its prompt asked for."""

from __future__ import annotations

from pathlib import Path

import numpy as np

NEAR = (
    15.0  # distance in CIELAB; about 2 can just be seen, two different colours of a flat drawing are 40 or more apart
)


def lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB from 0 to 255 to CIELAB (white D65), where distances are close to what an eye sees."""
    share = np.asarray(rgb, dtype=float) / 255
    linear = np.where(share <= 0.04045, share / 12.92, ((share + 0.055) / 1.055) ** 2.4)
    to_xyz = np.array(
        [[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.072175], [0.0193339, 0.119192, 0.9503041]]
    )
    xyz = linear @ to_xyz.T / to_xyz.sum(axis=1)
    root = np.where(xyz > (6 / 29) ** 3, np.cbrt(xyz), xyz / (3 * (6 / 29) ** 2) + 4 / 29)
    x, y, z = np.moveaxis(root, -1, 0)
    return np.stack([116 * y - 16, 500 * (x - y), 200 * (y - z)], axis=-1)


def rgb(code: str) -> tuple[int, int, int]:
    code = code.lstrip("#")
    return int(code[:2], 16), int(code[2:4], 16), int(code[4:], 16)


def pixels(file: Path, side: int = 256) -> np.ndarray:
    """Colours of a smaller copy of the picture, one row for a pixel."""
    from PIL import Image

    with Image.open(file) as image:
        return np.asarray(image.convert("RGB").resize((side, side), Image.Resampling.NEAREST)).reshape(-1, 3)


def shares(colours: np.ndarray, wanted: dict[str, str], near: float = NEAR) -> dict[str, float]:
    """Share of pixels near to each wanted colour, and of those near to none of them."""
    codes = np.array([rgb(code) for code in wanted.values()])
    away = np.linalg.norm(lab(colours)[:, None] - lab(codes)[None], axis=2)
    closest = np.where(away.min(axis=1) <= near, away.argmin(axis=1), len(wanted))
    counts = np.bincount(closest, minlength=len(wanted) + 1) / len(colours)
    return dict(zip([*wanted, "other"], map(float, counts), strict=True))


def main_colours(colours: np.ndarray, count: int = 3) -> list[tuple[str, float]]:
    """The most frequent colours, rounded to steps of 16, with their shares."""
    steps, amounts = np.unique(colours // 16, axis=0, return_counts=True)
    order = np.argsort(-amounts, kind="stable")[:count]
    # The mean of the pixels in a step, because the middle of the step may not occur in the picture.
    found = [colours[(colours // 16 == steps[i]).all(axis=1)].mean(axis=0) for i in order]
    return [
        ("#" + "".join(f"{round(c):02x}" for c in f), float(amounts[i] / len(colours)))
        for f, i in zip(found, order, strict=True)
    ]
