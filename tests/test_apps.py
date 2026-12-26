"""The three applications, clicked through with a prepared model. No Ollama and no network."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from promptlab import chat

LABS = Path(__file__).parents[1] / "labs"


def open_app(lab: str, monkeypatch, reply, installed=("gemma3:1b", "llama3.1")) -> tuple[AppTest, chat.FakeChatModel]:
    model = chat.FakeChatModel(reply)
    monkeypatch.setattr(chat, "ChatModel", lambda name: model)
    monkeypatch.setattr(chat, "installed", lambda: list(installed))
    app = AppTest.from_file(str(LABS / lab / "app.py"), default_timeout=30).run()
    assert not app.exception
    return app, model


def by_label(elements, label: str):
    return next(element for element in elements if element.label == label)


@pytest.mark.parametrize("lab", ["10_study_assistant", "11_code_assistant", "12_review_pipeline"])
def test_without_ollama_the_page_says_what_to_do(lab, monkeypatch):
    app, _ = open_app(lab, monkeypatch, lambda chat, settings: "", installed=())
    assert "Ollama does not answer" in app.error[0].value


def test_study_assistant_searches_remembers_and_forgets(monkeypatch):
    app, model = open_app("10_study_assistant", monkeypatch, lambda chat, settings: "It is 9 metres high.")
    assert by_label(app.selectbox, "Model").value == "llama3.1"
    app.chat_input[0].set_value("How high is the mast?").run()
    assert "9 metres high" in model.asked[0][0]["content"]  # the fragment was sent
    assert [m.markdown[0].value for m in app.chat_message] == ["How high is the mast?", "It is 9 metres high."]
    assert "01_mast" in app.expander[0].markdown[0].value
    app.chat_input[0].set_value("And the rope?").run()
    assert [m["content"] for m in model.asked[1][1:]] == [
        "How high is the mast?", "It is 9 metres high.", "And the rope?",
    ]  # fmt: skip
    by_label(app.slider, "Messages remembered").set_value(0).run()
    by_label(app.text_area, "Pinned facts, sent with every question").set_value("My exam is on Friday").run()
    app.chat_input[0].set_value("When is my exam?").run()
    assert len(model.asked[2]) == 2 and "My exam is on Friday" in model.asked[2][0]["content"]
    by_label(app.button, "New conversation").click().run()
    assert len(app.chat_message) == 0


def test_study_assistant_can_add_search_words(monkeypatch):
    def reply(chat, settings):
        return "mast, metres" if "search program" in chat[0]["content"] else "Nine metres."

    app, model = open_app("10_study_assistant", monkeypatch, reply)
    by_label(app.toggle, "Let the model add search words").set_value(True).run()
    app.chat_input[0].set_value("How tall is the pole?").run()
    assert len(model.asked) == 2 and "[01_mast]" in model.asked[1][0]["content"]


def test_code_assistant_runs_only_code_that_was_read_and_repairs_it(monkeypatch):
    right = "```python\ndef ranges(numbers):\n    return ''\n```"
    app, model = open_app("11_code_assistant", monkeypatch, lambda chat, settings: right)
    by_label(app.button, "Write the function").click().run()
    assert "def ranges" in app.code[0].value
    assert by_label(app.button, "Run the tests").disabled
    app.checkbox[0].check().run()
    by_label(app.button, "Run the tests").click().run()
    assert "ranges([1, 2, 3, 5]) should be '1-3,5', but it gave ''" in app.error[0].value
    by_label(app.button, "Send the results back to the model").click().run()
    assert "should be '1-3,5'" in model.asked[1][-1]["content"]
    assert [title.value for title in app.subheader] == ["Version 1", "Version 2"]
    assert by_label(app.button, "Run the tests").disabled  # the new version has to be read again


def test_code_assistant_sends_the_whole_file(monkeypatch):
    app, model = open_app("11_code_assistant", monkeypatch, lambda chat, settings: "It adds.")
    app.file_uploader[0].set_value(("sum.py", b"RATE = 7\n\ndef add(a):\n    return a + RATE\n", "text/x-python")).run()
    app.chat_input[0].set_value("What does add do?").run()
    sent = model.asked[0][-1]["content"]
    assert sent.startswith("Explain step by step") and "RATE = 7" in sent


def test_review_sorter_leaves_doubtful_cases_to_a_person(monkeypatch):
    def reply(chat, settings):
        said = chat[-1]["content"]
        sentiment = "neutral" if "hard" in said and settings.seed else "negative"
        return json.dumps({"topic": "product", "sentiment": sentiment, "urgent": False, "confidence": 95})

    app, model = open_app("12_review_pipeline", monkeypatch, reply)
    app.file_uploader[0].set_value(("r.csv", b"id,review\na,broken\nb,hard to say\nc,\n", "text/csv")).run()
    by_label(app.button, "Sort the reviews").click().run()
    assert {m.label: m.value for m in app.metric} == {
        "Sorted by the program": "1", "Left for a person": "2", "Negative": "1", "Urgent": "0",
    }  # fmt: skip
    asked = len(model.asked)
    assert asked == 6  # three replies to each of the two reviews that are not empty
    next(box for box in app.selectbox if box.key == "sb").set_value("negative")
    next(button for button in app.button if button.key == "db").click().run()
    assert {m.label: m.value for m in app.metric}["Negative"] == "2"
    assert len(model.asked) == asked
    table = app.dataframe[0].value
    assert list(table["decided by"]) == ["program", "person", "waiting"]


def test_review_sorter_goes_on_after_a_broken_connection(monkeypatch):
    working = True

    def reply(chat, settings):
        if not working and "late" not in chat[-1]["content"]:
            raise ConnectionError("Ollama is gone")
        return json.dumps({"topic": "delivery", "sentiment": "negative", "urgent": False, "confidence": 95})

    app, model = open_app("12_review_pipeline", monkeypatch, reply)
    table = "id,review\n" + "".join(f"{i},{'late' if i in (1, 3) else 'box'} {i}\n" for i in range(1, 11))
    app.file_uploader[0].set_value(("r.csv", table.encode(), "text/csv")).run()
    working = False
    by_label(app.button, "Sort the reviews").click().run()
    assert any("10 reviews, 2 sorted" in caption.value for caption in app.caption)
    assert "Ollama is gone" in app.error[0].value and "Sorted and kept: 2 reviews" in app.error[0].value
    assert list(app.dataframe[0].value["id"]) == ["1", "3"]
    working, asked = True, len(model.asked)
    by_label(app.button, "Go on").click().run()
    assert not app.error and len(app.dataframe[0].value) == 10
    assert len(model.asked) - asked == 3 * 8  # the two sorted reviews are not sent again


def test_review_sorter_refuses_another_file(monkeypatch):
    app, _ = open_app("12_review_pipeline", monkeypatch, lambda chat, settings: "")
    app.file_uploader[0].set_value(("r.csv", b"name\nx\n", "text/csv")).run()
    assert "needs the columns id and review" in app.error[0].value
