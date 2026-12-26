"""How long a reader waits for the first words when a reply is shown in pieces. Needs a running Ollama.

python labs/10_study_assistant/time_stream.py
"""

import json

from promptlab import chat, collect, notes
from promptlab.models import Settings

MODEL = "llama3.1"
QUESTIONS = 20


def main() -> None:
    model = chat.ChatModel(MODEL)
    settings = Settings(temperature=0.7, max_tokens=300, context=notes.CONTEXT)
    chosen = [question for question in notes.questions() if question.answerable][::2][:QUESTIONS]
    file = collect.path("10_stream", MODEL)
    file.parent.mkdir(parents=True, exist_ok=True)
    list(model.stream(notes.asked("How high is the mast?", "search"), settings))  # puts the weights into memory
    rows = []
    for number, question in enumerate(chosen):
        request = notes.asked(f"{question.text} Explain it in five sentences.", "search")
        request[0]["content"] = request[0]["content"].replace("Answer in one short sentence. ", "")
        pieces = list(model.stream(request, Settings(**(vars(settings) | {"seed": number}))))
        rows.append(
            {
                "id": question.id,
                "text": "".join(pieces),
                "in": model.last.input_tokens,
                "out": model.last.output_tokens,
                "finished": model.last.finished,
                "first": round(model.first_piece, 3),
                "seconds": round(model.last.seconds, 3),
                "load": round(model.last.load_seconds, 3),
            }
        )
        print(number, rows[-1]["first"], rows[-1]["seconds"], flush=True)
    file.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")
    file.with_suffix(".about.json").write_text(json.dumps(model.about(), indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
