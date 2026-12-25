import pytest

from promptlab import texts


@pytest.mark.parametrize(
    ("text", "number"),
    [
        ("One. Two! Three?", 3),
        ("Jest to np. sieć neuronowa. Uczy się na danych.", 2),
        ("Rekurencja (ang. Recursion) to metoda.", 1),
        ("Version 3.5 is out. It works.", 2),
        ("No full stop at the end", 1),
        ("**Bold.** Next one... Last (really).", 3),
        ("First line.\nSecond line without a stop", 2),
        ("Ćma leci. Żaba siedzi.", 2),
        ("", 0),
    ],
)
def test_counting_sentences(text, number):
    assert texts.sentences(text) == number


def test_words_keep_polish_letters():
    assert texts.words("Zażółć gęślą jaźń, 3 razy!") == ["zażółć", "gęślą", "jaźń", "razy"]


def test_distinct_words_by_hand():
    # Two words drawn from a, a, b: a is always among them, b is missing in one draw of three.
    assert texts.distinct_words(["A a", "b"], 2) == pytest.approx(1 + 2 / 3)
    assert texts.distinct_words(["a b c d", "a b x y"], 8) == 6


def test_distinct_words_need_enough_words():
    with pytest.raises(ValueError, match="2 words, 3 needed"):
        texts.distinct_words(["a b"], 3)
