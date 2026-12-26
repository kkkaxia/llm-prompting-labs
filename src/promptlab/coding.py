"""Tasks of a code assistant with known answers: writing a function, repairing it, finding a mistake, reading a file."""

from __future__ import annotations

import ast
import json
import re
from collections.abc import Iterable
from functools import lru_cache
from pathlib import Path

from promptlab import gather, sandbox
from promptlab.functions import BY_NAME, TASKS, Task
from promptlab.gather import Request
from promptlab.models import Chat, Settings
from promptlab.tasks import DATA

REPEATS = 3
SECOND_TRIES = ("test results shown", "only told that it fails", "asked anew")
RIGHT, WRONG, UNKNOWN = "right", "wrong", "unknown"

# Work modes of the application: what is added before the message of the user.
MODES = {
    "Write": "Write the Python function described below. Use only the standard library. "
    "Reply with one code block and nothing else.",
    "Explain": "Explain step by step what the code below does, in plain words. Do not write new code.",
    "Find a mistake": "Compare the code below with its description. Say in at most three sentences whether they agree. "
    'End with the line "Verdict: correct" or "Verdict: mistake".',
    "Write tests": "Write pytest tests for the code below: usual cases, limits and wrong input. "
    "Reply with one code block.",
    "Repair": "Correct the function below. Change only what is needed. Reply with one code block and nothing else.",
}
SYSTEM = "You are a careful Python programmer who helps a student."

SETTINGS = Settings(temperature=0.7, max_tokens=700, context=4096)


def chat(mode: str, content: str, before: Chat = ()) -> Chat:
    message = f"{MODES[mode]}\n\n{content}" if mode else content
    return [{"role": "system", "content": SYSTEM}, *before, {"role": "user", "content": message}]


def write_chat(task: Task) -> Chat:
    return chat("Write", task.asked)


def write_plan(model: str, folder: Path) -> Iterable[Request]:
    for repeat in range(REPEATS):
        for task in TASKS:
            yield Request({"task": task.name, "repeat": repeat}, write_chat(task), SETTINGS)


def repair_request(failed: list[str]) -> str:
    listed = "\n".join(f"- {line}" for line in failed)
    return f"The function was run and some results are wrong:\n{listed}\n{MODES['Repair']}"


def second_plan(model: str, folder: Path) -> Iterable[Request]:
    """A second try for every function that fails one of the three tests that may be shown.

    A function gets better also by plain luck when it is written again. So the same task is asked anew as well.
    """
    for row in gather.read("11_write", model, folder):
        task = BY_NAME[row["task"]]
        failed = sandbox.failures(sandbox.code_of(row["text"]), task.name, task.shown)
        if not failed:
            continue
        before = [*write_chat(task), {"role": "assistant", "content": row["text"]}]
        told = f"The function does not pass its tests. {MODES['Repair']}"
        for way in SECOND_TRIES:
            asked = write_chat(task)
            if way != "asked anew":
                message = repair_request(failed) if way == "test results shown" else told
                asked = [*before, {"role": "user", "content": message}]
            yield Request({"task": task.name, "repeat": row["repeat"], "way": way}, asked, SETTINGS)


def review_plan(model: str, folder: Path) -> Iterable[Request]:
    """The right solution and the one with a planted mistake, each shown without saying which it is."""
    for repeat in range(REPEATS):
        for task in TASKS:
            for version, code in (("right", task.solution), ("mistake", task.wrong)):
                asked = chat("Find a mistake", f"Description: {task.asked}\n\nCode:\n```python\n{code}\n```")
                yield Request({"task": task.name, "version": version, "repeat": repeat}, asked, SETTINGS)


def verdict(reply: str) -> str | None:
    """correct or mistake, from the last line that gives a verdict."""
    found = re.findall(r"verdict\W*(correct|mistake)", reply.lower())
    return found[-1] if found else None


# Questions about a file

ASK_VALUE = (
    'What does {call} return? Think in short steps. End with the line "Answer: " and the value. '
    'If the code does not show enough to know it, end with "Answer: unknown".'
)
PARTS = ("function alone", "whole file")


@lru_cache
def files() -> tuple[dict, ...]:
    return tuple(json.loads((DATA / "files.json").read_text(encoding="utf-8")))


def function_alone(file: dict) -> str:
    tree = ast.parse(file["source"])
    node = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == file["function"])
    return ast.get_source_segment(file["source"], node)


def expected(file: dict):
    """The value that Python itself gives."""
    call = ast.parse(file["call"], mode="eval").body
    kind, value = sandbox.run(file["source"], file["function"], [[ast.literal_eval(a) for a in call.args]])[0]
    assert kind == "value", value
    return value


def file_chat(file: dict, part: str) -> Chat:
    code = file["source"].strip() if part == "whole file" else function_alone(file)
    return chat("", f"```python\n{code}\n```\n\n{ASK_VALUE.format(call=file['call'])}")


def file_plan(model: str, folder: Path) -> Iterable[Request]:
    for repeat in range(REPEATS):
        for part in PARTS:
            for file in files():
                yield Request({"file": file["id"], "part": part, "repeat": repeat}, file_chat(file, part), SETTINGS)


def grade_value(reply: str, value) -> str:
    """Compare what stands after the last "Answer:" with the known value. No answer at all is wrong."""
    found = re.findall(r"answer\W*:\s*(.+)", reply, re.IGNORECASE)
    if not found:
        return WRONG
    said = found[-1].strip().strip("*`'\". ")
    if said.lower().startswith("unknown"):
        return UNKNOWN
    if isinstance(value, str):
        return RIGHT if said == value.strip("*`'\". ") else WRONG
    try:
        return RIGHT if abs(float(said) - float(value)) < 1e-6 else WRONG
    except ValueError:
        return WRONG
