"""Lab 2: how much of the first answer of a local model is loading the weights into memory.

python labs/02_models/time_loading.py [MODEL]      # needs a running Ollama with the model already pulled

Asks the question from the coursework script porownanie_modeli.py, five times after unloading the model and
five times right after another answer. Saves the times in answers/timing/.
"""

import json
import sys

from promptlab import collect, prompts
from promptlab.models import OllamaModel, Settings

ROUNDS = 5


def main() -> None:
    model = OllamaModel(sys.argv[1] if len(sys.argv) > 1 else "llama3.1")
    chat = prompts.ask_plainly(prompts.EXPLAIN["pl"].format(term=prompts.TERMS["pl"][0]))[1:]
    rows = []
    for number in range(ROUNDS):
        model.client.generate(model=model.name, keep_alive=0)  # unload
        for loaded in (False, True):
            answer = model.ask([chat], Settings(temperature=collect.EVERYDAY, max_tokens=1000, seed=number))[0]
            rows.append(
                {
                    "loaded before": loaded,
                    "seconds": round(answer.seconds, 3),
                    "loading": round(answer.load_seconds, 3),
                    "tokens": answer.output_tokens,
                    "text": answer.text,
                }
            )
            print(rows[-1])
    file = collect.ANSWERS / "timing" / f"{model.name}.jsonl"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


if __name__ == "__main__":
    main()
