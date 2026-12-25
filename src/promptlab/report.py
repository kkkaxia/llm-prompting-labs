"""Saves the numbers of a lab next to its script, so that a change in the results shows up in git."""

from __future__ import annotations

import json
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path


def save(folder: Path, results: dict) -> None:
    text = json.dumps(_rounded(results), indent=2, ensure_ascii=False)
    (folder / "results.json").write_text(text + "\n", encoding="utf-8")
    print(text)


def load(folder: Path) -> dict:
    return json.loads((folder / "results.json").read_text(encoding="utf-8"))


def _rounded(value, digits: int = 4):
    if isinstance(value, dict):
        return {str(k): _rounded(v, digits) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [_rounded(v, digits) for v in value]
    if isinstance(value, bool | str | int) or value is None:
        return value
    return round(float(value), digits)


def whole(share: float) -> str:
    """A share as a whole percentage, with halves going up: 0.945 is 95. Formatting alone would give 94."""
    return str((Decimal(str(round(share, 4))) * 100).quantize(Decimal(1), ROUND_HALF_UP))
