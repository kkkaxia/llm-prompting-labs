"""Simple counts for free text: words and sentences."""

from __future__ import annotations

import re
from collections import Counter
from collections.abc import Sequence
from math import comb

_WORD = re.compile(r"[^\W\d_]+(?:['’-][^\W\d_]+)*")
_END = re.compile(r"[.!?…]+[\"'”’)\]*_]*(?=\s+[\"'„“(\[*_]*[A-ZĄĆĘŁŃÓŚŹŻ]|\s*$)")
_SHORT = re.compile(r"\b(?:np|ang|skr|tzw|tzn|tj|itd|itp|m\.in|dr|prof|e\.g|i\.e|etc|vs)\.", re.IGNORECASE)


def words(text: str) -> list[str]:
    return [word.lower() for word in _WORD.findall(text)]


def sentences(text: str) -> int:
    """Number of sentences: endings followed by a capital letter or by the end of the text.

    Common abbreviations do not end a sentence. A last sentence without a full stop counts too.
    """
    text = _SHORT.sub(lambda m: m.group(0).replace(".", ""), text.strip())
    text = re.sub(r"\n+", " ", text)
    ends = list(_END.finditer(text))
    rest = text[ends[-1].end() :] if ends else text
    return len(ends) + bool(words(rest))


def distinct_words(replies: Sequence[str], draw: int) -> float:
    """Different words to be expected among `draw` words taken at random from all replies together.

    The same number of words is taken every time, because a longer text always has more different words.
    A word used c times among n is missing from the draw with the chance C(n - c, draw) / C(n, draw).
    """
    counts = Counter(word for reply in replies for word in words(reply))
    total = counts.total()
    if total < draw:
        raise ValueError(f"{total} words, {draw} needed")
    return sum(1 - comb(total - count, draw) / comb(total, draw) for count in counts.values())
