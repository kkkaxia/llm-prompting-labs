from promptlab import report


def test_halves_go_up():
    assert [report.whole(share) for share in (0.945, 0.805, 0.0633, 1, 0)] == ["95", "81", "6", "100", "0"]
