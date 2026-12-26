"""Lab 9: prompts found by DSPy against the plain prompts of lab 4, compared on questions that no search has seen.

Only `search` needs DSPy. It saves every prompt it tried as plain messages, so all of them can be asked again, compared
and tested without DSPy.
"""

from __future__ import annotations

import json
import random
import time
from collections import Counter
from collections.abc import Callable, Iterator
from pathlib import Path

from promptlab import collect, prompts, tasks
from promptlab.gather import Request, folder_name
from promptlab.models import Chat, Model, Settings

LANGUAGE = "pl"
SETTINGS = Settings(temperature=collect.EVERYDAY, max_tokens=60)
SPLITS = 4  # the 96 labelled commands are divided in halves four times, and every search is done on each division
TRIED = 12  # prompts tried in one search
SHOTS = 8
PLACE = "<<command>>"
INSTRUCTIONS = "Decide which category a voice command belongs to."
FIELD = "[[ ## category ## ]]"


def split(number: int) -> tuple[list[tasks.Example], list[tasks.Example]]:
    """Examples that may be shown in a prompt, and examples on which prompts are compared during the search."""
    examples = tasks.commands("dev", LANGUAGE)
    random.Random(number).shuffle(examples)
    return examples[: len(examples) // 2], examples[len(examples) // 2 :]


def read(reply: str) -> str | None:
    """The category after its field name, or in the whole reply when the name is missing."""
    if FIELD in reply:
        reply = reply.split(FIELD)[1].split("[[ ##")[0]
    return tasks.read_label(reply)


# Search


def tidy(reply: str) -> str:
    """The reply as DSPy wants it, with the category that `read` finds in it.

    DSPy alone takes a bare "email" for a failure, because the name of the field is missing. Then the search would
    follow another rule than the final comparison.
    """
    return f"{FIELD}\n{read(reply) or 'unclear'}\n\n[[ ## completed ## ]]"


def _engine(model: Model, settings: Settings, clean: Callable[[str], str] = str):
    """Lets DSPy talk to a model of this package, so that its replies are asked for with the same open settings."""
    from dspy.lm15 import Message, Response, TextPart, Usage

    def plain(parts) -> str:
        return parts if isinstance(parts, str) else "".join(p.text for p in parts if isinstance(p, TextPart))

    class Engine:
        seen: Counter = Counter()

        def complete(self, request):
            chat = [{"role": "system", "content": plain(request.system)}] if request.system else []
            chat += [{"role": message.role, "content": plain(message.parts)} for message in request.messages]
            text = json.dumps(chat)
            self.seen[text] += 1
            seed = collect._seed("search", text, self.seen[text])
            answer = model.ask([chat], Settings(settings.temperature, settings.max_tokens, seed=seed))[0]
            usage = Usage(answer.input_tokens, answer.output_tokens, answer.input_tokens + answer.output_tokens)
            message = Message.assistant([TextPart(clean(answer.text))])
            return Response(id=None, model=model.name, message=message, finish_reason="stop", usage=usage)

        def close(self) -> None:
            pass

    return Engine()


class _Recorder:
    """Stands in for a model to see what a program would send."""

    name = "recorder"

    def ask(self, chats, settings):
        from promptlab.models import Answer

        self.chat = chats[0]
        return [Answer(f"{FIELD}\nalarm\n\n[[ ## completed ## ]]", 0, 0, True)]


def rendered(program) -> Chat:
    """Messages of a DSPy program, with PLACE where the command will stand."""
    import dspy

    recorder = _Recorder()
    with dspy.context(lm=dspy.BaseLM("recorder", cache=False, engine=_engine(recorder, SETTINGS))):
        program(command=PLACE)
    return recorder.chat


def search(model: Model, writer: Model, folder: Path = collect.ANSWERS, at_once: int = 4, minutes=None) -> None:
    """Two optimizers of DSPy on every division of the examples. `writer` proposes instructions for MIPROv2."""
    import dspy

    class Sort(dspy.Signature):
        __doc__ = INSTRUCTIONS
        command: str = dspy.InputField()
        category: str = dspy.OutputField(desc="one of: " + ", ".join(tasks.LABELS))

    def metric(example, prediction, trace=None) -> bool:
        return prediction.category == example.category

    def examples(chosen):
        return [dspy.Example(command=e.text, category=e.answer).with_inputs("command") for e in chosen]

    def lm(which: Model, settings: Settings, clean=str):
        return dspy.BaseLM(which.name, cache=False, engine=_engine(which, settings, clean))

    dspy.configure(lm=lm(model, SETTINGS, tidy), adapter=dspy.ChatAdapter(use_json_adapter_fallback=False))
    file = collect.path("09_programs", folder_name(model.name), folder).with_suffix(".json")
    file.parent.mkdir(parents=True, exist_ok=True)
    found = json.loads(file.read_text(encoding="utf-8")) if file.exists() else []
    done = {(row["optimizer"], row["split"]) for row in found}
    common = {"metric": metric, "max_labeled_demos": SHOTS, "num_threads": at_once, "max_errors": 10_000}
    start = time.monotonic()
    for number in range(SPLITS):
        shown, compared = map(examples, split(number))
        for name in ("random search", "MIPROv2"):
            late = minutes is not None and time.monotonic() - start > minutes * 60
            if (name, number) in done or late:
                continue
            if name == "random search":
                # Three fixed candidates come first: no examples, labelled ones, and the first ones that worked.
                tool = dspy.BootstrapFewShotWithRandomSearch(num_candidate_programs=TRIED - 3, **common)
                best = tool.compile(dspy.Predict(Sort), trainset=shown, valset=compared)
            else:
                tool = dspy.MIPROv2(prompt_model=lm(writer, Settings(1.0, 600)), task_model=dspy.settings.lm,
                                    auto=None, num_candidates=6, seed=number, **common)  # fmt: skip
                best = tool.compile(dspy.Predict(Sort), trainset=shown, valset=compared, num_trials=TRIED - 1,
                                    minibatch=False)  # fmt: skip
            left = [rendered(best)]  # a prompt tried twice is marked as chosen only once
            tried = best.candidate_programs
            for place, candidate in enumerate(sorted(tried, key=lambda c: c.get("seed", 0))):
                chat = rendered(candidate["program"])
                found.append(
                    {
                        "optimizer": name,
                        "split": number,
                        "candidate": place,
                        "score": round(candidate["score"] / 100, 4),
                        "chosen": chat in left,
                        "chat": chat,
                    }
                )
                left = [] if chat in left else left
            file.write_text(json.dumps(found, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
            print(f"{name}, division {number}: {len(tried)} prompts tried", flush=True)


def programs(model: str, folder: Path = collect.ANSWERS) -> list[dict]:
    file = collect.path("09_programs", folder_name(model), folder).with_suffix(".json")
    return json.loads(file.read_text(encoding="utf-8"))


# Comparison

# The plain prompts of lab 4 under the names that stand in the saved replies. The instruction was written by hand, but
# nobody chose the eight examples: data/build.py draws one of every category at random from the training part.
PLAIN = {"by hand": "direct", "by hand, 8 examples": "examples"}


def arms(model: str, folder: Path = collect.ANSWERS) -> dict[str, Chat]:
    """Everything that is compared: its name and the messages with PLACE where the command goes."""
    blank, shots = tasks.Example("", "", PLACE, ""), tasks.commands("shots", LANGUAGE)
    found = {name: prompts.build("commands", variant, blank, shots) for name, variant in PLAIN.items()}
    for row in programs(model, folder):
        if row["optimizer"] == "random search" and row["candidate"] == 0:
            found["DSPy, no examples"] = row["chat"]  # the same in every division
        if row["optimizer"] == "random search" and row["candidate"] == 1:
            found[f"8 random examples {row['split']}"] = row["chat"]
        if row["chosen"]:
            found[f"{row['optimizer']} {row['split']}"] = row["chat"]
    return found


def filled(chat: Chat, command: str) -> Chat:
    return [message | {"content": message["content"].replace(PLACE, command)} for message in chat]


def test_plan(model: str, folder: Path) -> Iterator[Request]:
    """The comparison itself: every arm on the 200 test commands, three times."""
    for arm, chat in arms(model, folder).items():
        for example in tasks.commands("test", LANGUAGE):
            for repeat in range(3):
                yield Request({"arm": arm, "id": example.id, "repeat": repeat}, filled(chat, example.text), SETTINGS)


def tried_plan(model: str, folder: Path) -> Iterator[Request]:
    """Every prompt that a search tried, once on the first 100 test commands."""
    for row in programs(model, folder):
        for example in tasks.commands("test", LANGUAGE)[:100]:
            name = {key: row[key] for key in ("optimizer", "split", "candidate")} | {"id": example.id}
            yield Request(name, filled(row["chat"], example.text), SETTINGS)


PLANS = {"09_test": test_plan, "09_tried": tried_plan}
