"""Runs a function written by a model: first a check of the text, then a separate process with limits.

This keeps out mistakes such as endless loops and careless calls. It is not a prison for hostile code, so a program
should still be read before it is run.
"""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SECONDS = 5  # of processor time, so a busy computer does not turn a right function into a failed one
PATIENCE = 6  # times SECONDS on the clock, the only limit on Windows
MODULES = {
    "bisect", "calendar", "collections", "csv", "datetime", "decimal", "fractions", "functools", "heapq", "itertools",
    "math", "operator", "re", "statistics", "string", "textwrap", "typing", "__future__",
}  # fmt: skip
FORBIDDEN = {
    "__builtins__", "__import__", "breakpoint", "compile", "delattr", "eval", "exec", "exit", "getattr", "globals",
    "help", "input", "locals", "memoryview", "open", "quit", "setattr", "vars",
}  # fmt: skip

INSIDE = {"sys", "_sys", "os", "_os", "modules", "builtins"}  # allowed modules hold these, statistics.sys for example

_RUNNER = """
import json, sys
try:
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, ({seconds}, {seconds}))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
except (ImportError, ValueError):
    pass
job = json.loads(sys.stdin.read())
space, results = {{"__name__": "written"}}, []
try:
    exec(compile(job["code"], "written.py", "exec"), space)
    function = space[job["function"]]
except BaseException as error:
    results = [["error", type(error).__name__ + ": " + str(error)]] * len(job["calls"])
else:
    for call in job["calls"]:
        try:
            value = function(*call)
            json.dumps(value)
            results.append(["value", value])
        except BaseException as error:
            results.append(["error", type(error).__name__ + ": " + str(error)])
sys.__stdout__.write("\\n<results>" + json.dumps(results))
"""


class Refused(ValueError):
    """The text is not a program that may be run here."""


def code_of(reply: str) -> str:
    """The longest fenced block of a reply, or the whole reply when it is code without a fence."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)(?:```|\Z)", reply, re.S)
    return max(blocks, key=len).strip() if blocks else reply.strip()


def check(code: str, function: str) -> None:
    """Refuse code with other modules, with calls that reach outside, or without the asked function."""
    try:
        tree = ast.parse(code)
    except (SyntaxError, ValueError) as error:
        raise Refused(f"SyntaxError: {error.args[0]}") from error
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.Import):
            names = [alias.name.split(".")[0] for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names = [(node.module or ".").split(".")[0], *(alias.name for alias in node.names if alias.name in INSIDE)]
        for name in names:
            if name not in MODULES:
                raise Refused(f"module {name} is not allowed")
        if isinstance(node, ast.Name) and node.id in FORBIDDEN:
            raise Refused(f"{node.id} is not allowed")
        hidden = isinstance(node, ast.Attribute) and node.attr.startswith("__") and node.attr != "__name__"
        if hidden or isinstance(node, ast.Attribute) and node.attr in INSIDE:
            raise Refused(f"attribute {node.attr} is not allowed")
    if not any(isinstance(node, ast.FunctionDef) and node.name == function for node in tree.body):
        raise Refused(f"there is no function {function}")


def without_calls(code: str) -> str:
    """Keep imports, definitions and constants. Examples that a model adds under the function are not run."""
    tree = ast.parse(code)
    kept = (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.ClassDef, ast.Assign, ast.AnnAssign)
    return ast.unparse(ast.Module([node for node in tree.body if isinstance(node, kept)], []))


def run(code: str, function: str, calls: Sequence[Sequence], seconds: int = SECONDS) -> list[tuple[str, object]]:
    """Results of the calls as ("value", result) or ("error", text). JSON makes tuples into lists.

    When the time runs out, every call gets a process of its own, so one endless call does not spoil the others.
    """
    try:
        check(code, function)
    except Refused as error:
        return [("error", str(error))] * len(calls)
    job = json.dumps({"code": without_calls(code), "function": function, "calls": list(calls)})
    with tempfile.TemporaryDirectory() as empty:
        runner = Path(empty) / "runner.py"
        runner.write_text(_RUNNER.format(seconds=seconds), encoding="utf-8")
        try:
            done = subprocess.run(
                [sys.executable, "-I", str(runner)],
                input=job, capture_output=True, text=True, encoding="utf-8", timeout=seconds * PATIENCE, cwd=empty,
                env={"PYTHONHASHSEED": "0", "PYTHONIOENCODING": "utf-8"},
            )  # fmt: skip
            printed = done.stdout
        except subprocess.TimeoutExpired:
            printed = ""
    _, mark, text = printed.rpartition("<results>")
    if not mark and len(calls) > 1:
        with ThreadPoolExecutor(4) as pool:
            return [
                found for one in pool.map(lambda call: run(code, function, [call], seconds), calls) for found in one
            ]
    if not mark:
        return [("error", f"no result after {seconds} seconds")] * len(calls)
    return [(kind, value) for kind, value in json.loads(text)]


def failures(code: str, function: str, cases: Sequence[Sequence], seconds: int = SECONDS) -> list[str]:
    """One line for every case ([arguments], expected) with another result, in words that a model can read."""
    results = run(code, function, [arguments for arguments, _ in cases], seconds)
    lines = []
    for (arguments, expected), (kind, value) in zip(cases, results, strict=True):
        if kind == "value" and same(value, expected):
            continue
        call = f"{function}({', '.join(map(repr, arguments))})"
        lines.append(
            f"{call} should be {expected!r}, but it " + (f"gave {value!r}" if kind == "value" else f"failed: {value}")
        )
    return lines


def same(value, expected) -> bool:
    """Equal, with a small tolerance for decimals. True is not 1."""
    if isinstance(value, bool) or isinstance(expected, bool):
        return value is expected
    if isinstance(value, float) or isinstance(expected, float):
        return isinstance(value, int | float) and isinstance(expected, int | float) and abs(value - expected) < 1e-6
    if isinstance(value, list) and isinstance(expected, list | tuple):
        return len(value) == len(expected) and all(map(same, value, expected))
    return type(value) is type(expected) and value == expected
