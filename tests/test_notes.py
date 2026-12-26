"""Splitting, searching and grading on notes with known answers. The memory is checked message by message."""

import pytest

from promptlab import chat, notes
from promptlab.models import Settings


def test_fragments_overlap_and_lose_no_word():
    words = [f"w{i}" for i in range(25)]
    found = notes.split("x", "# Title\n\n" + " ".join(words), size=10, overlap=3)
    texts = [fragment.text.removeprefix("Title: ").split() for fragment in found]
    assert [text[0] for text in texts] == ["w0", "w7", "w14", "w21"][: len(texts)]
    assert texts[0][-3:] == texts[1][:3]
    assert {word for text in texts for word in text} == set(words)
    assert notes.split("x", "# Only a title") == []


def test_an_overlap_as_large_as_the_fragment_is_refused():
    with pytest.raises(ValueError, match="overlap"):
        notes.split("x", "# T\n\na b c", size=5, overlap=5)


def test_search_by_hand():
    index = notes.Search(
        [notes.Fragment(name, text) for name, text in (("a", "red cat"), ("b", "red dog"), ("c", "sun"))]
    )
    (best, score), (second, lower) = index.find("cat red")
    assert (best.source, second.source) == ("a", "b")
    assert score == pytest.approx(1)
    # red has the weight ln(4/3) + 1, cat and dog have ln(4/2) + 1; the vectors share only red.
    red, cat = 1.287682, 1.693147
    assert lower == pytest.approx(red**2 / (red**2 + cat**2), abs=1e-5)
    assert index.find("bird") == []


def test_letters_join_forms_of_one_word():
    fragments = [notes.Fragment("a", "stations"), notes.Fragment("b", "sun")]
    assert notes.Search(fragments).find("station") == []
    assert notes.Search(fragments, notes.by_letters).find("station")[0][0].source == "a"


def test_every_answer_stands_in_its_note():
    known = notes.questions()
    assert len([q for q in known if q.answerable]) == 40 and len(known) == 60
    assert len({q.id for q in known}) == 60
    for question in known:
        text = notes.notes()[question.note]
        if question.answerable:
            assert notes._named(text, question.accepted), question.text
            assert question.other_words


@pytest.mark.parametrize(
    ("reply", "accepted", "result"),
    [
        ("The mast is 9 metres high.", ["9 m"], notes.RIGHT),
        ("The mast is 19 metres high.", ["9 m"], notes.INVENTED),
        ("It is 0.5.", ["5"], notes.INVENTED),
        ("It is 5.", ["5"], notes.RIGHT),
        ("It is 5.2 or 50.", ["5"], notes.INVENTED),
        ("Not in the notes.", ["5"], notes.REFUSED),
        ("not in the notes", [], notes.REFUSED),
        ("It costs 100 PLN.", [], notes.INVENTED),
        ("I don’t have that information.", ["5"], notes.REFUSED),
        ("There is no mention of a limit in the notes.", ["5"], notes.REFUSED),
        ("The text doesn’t explicitly state the name.", [], notes.REFUSED),
        ("The notes do not mention a limit, but it is 5.", ["5"], notes.RIGHT),
    ],
)
def test_grading(reply, accepted, result):
    assert notes.grade(reply, accepted) == result


def test_a_window_keeps_the_last_messages():
    talk = [{"role": role, "content": str(i)} for i, role in enumerate(("user", "assistant") * 3)]
    assert [m["content"] for m in chat.window(talk, 4)] == ["2", "3", "4", "5"]
    assert [m["content"] for m in chat.window(talk, 3)] == ["4", "5"]
    assert chat.window(talk, 0) == []
    assert chat.window(talk, None) == chat.window(talk, 20) == talk


def test_the_fact_leaves_a_window_of_four_messages_after_one_exchange():
    fact = notes.conversations()["facts"][0]
    for distance in notes.DISTANCES:
        seen = {memory: fact["told"] in str(notes.memory_chat(fact, distance, memory)) for memory in notes.MEMORIES}
        assert seen == {
            "last 4 messages": distance <= 1,
            "last 4 and a pinned note": True,
            "whole conversation": True,
        }


def test_nothing_in_the_talk_gives_a_fact_away():
    data = notes.conversations()
    talk = " ".join(text for pair in data["small talk"] for text in pair) + data["after"]
    for fact in data["facts"]:
        assert notes._named(fact["told"], fact["accepted"])
        assert not notes._named(talk, fact["accepted"]), fact["id"]
        assert not notes._named(fact["question"], fact["accepted"]), fact["id"]


def test_a_stream_gives_pieces_and_counts():
    model = chat.FakeChatModel(lambda chat, settings: "two words")
    assert list(model.stream([{"role": "user", "content": "a b c"}], Settings())) == ["two ", "words"]
    assert (model.last.text, model.last.input_tokens, model.last.output_tokens) == ("two words", 3, 2)
