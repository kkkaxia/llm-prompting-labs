import csv
from pathlib import Path

import pytest

from promptlab.tokens import Price

COUNTS = Path(__file__).parents[1] / "labs" / "03_tokens" / "counts.csv"


def test_price_of_a_request_by_hand():
    # 1000 tokens in at 2 dollars for a million and 500 out at 8 dollars: 0.002 + 0.004
    assert Price(2, 8).cost(1000, 500) == pytest.approx(0.006)


def test_the_hidden_part_of_a_request_is_the_same_for_every_text():
    with COUNTS.open(encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    hidden = {int(r[f"request {k}"]) - int(r[f"gpt-oss {k}"]) for r in rows for k in ("pl", "en")}
    assert len(rows) == 1309
    assert hidden == {67}
