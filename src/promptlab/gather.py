"""Asks a running Ollama for the replies of labs 5 to 12 and saves them as they come.

A plan is a list of requests. Every request carries its own name, chat and settings, so a plan may use what an earlier
plan has already collected. An interrupted run goes on from the same place.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable, Iterable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path

from promptlab import collect
from promptlab.models import Answer, Chat, Model, Settings

AT_ONCE = 4  # requests sent together; Ollama has to run with OLLAMA_NUM_PARALLEL=4 to answer them together


@dataclass(frozen=True)
class Request:
    name: dict  # what tells this reply apart from all others, saved in front of it
    chat: Chat
    settings: Settings
    seed: int | None = None  # None: a number made from the name, different for every request
    at_once: int = AT_ONCE


Plan = Callable[[str, Path], Iterable[Request]]


def folder_name(model: str) -> str:
    return model.replace(":", "-")


def read(plan: str, model: str, folder: Path = collect.ANSWERS) -> list[dict]:
    return collect.read(plan, folder_name(model), folder)


def chunks(requests: Iterable[Request], size: int = 10) -> Iterable[list[Request]]:
    """Neighbours that are sent in the same way, a few rounds at a time, so that little is lost in a break."""
    chunk: list[Request] = []
    for request in requests:
        if chunk and (request.at_once != chunk[0].at_once or len(chunk) == size * chunk[0].at_once):
            yield chunk
            chunk = []
        chunk.append(request)
    if chunk:
        yield chunk


def gather(name: str, plan: Plan, model: Model, folder: Path = collect.ANSWERS, *, minutes: float | None = None) -> int:
    """Ask for everything that is not saved yet and return how many requests are left when the time is up."""
    file = collect.path(name, folder_name(model.name), folder)
    file.parent.mkdir(parents=True, exist_ok=True)
    saved = read(name, model.name, folder)
    file.write_text("".join(line(row) for row in saved), encoding="utf-8")
    requests = list(plan(model.name, folder))
    size = len(requests[0].name)
    done = {json.dumps(dict(list(row.items())[:size])) for row in saved}
    waiting = [request for request in requests if json.dumps(request.name) not in done]
    if hasattr(model, "about"):
        file.with_suffix(".about.json").write_text(json.dumps(model.about(), indent=2) + "\n", encoding="utf-8")
    start, left = time.monotonic(), len(waiting)
    for chunk in chunks(waiting):
        if minutes is not None and time.monotonic() - start > minutes * 60:
            break
        with ThreadPoolExecutor(chunk[0].at_once) as pool:
            rows = list(pool.map(lambda request: request.name | reply(model, name, request), chunk))
        with file.open("a", encoding="utf-8") as out:
            out.write("".join(line(row) for row in rows))
        left -= len(chunk)
        print(f"{name} {model.name}: {left} left", flush=True)
    return left


def reply(model: Model, plan: str, request: Request) -> dict:
    seed = request.seed
    if seed is None:
        seed = collect._seed(plan, model.name, json.dumps(request.name))
    answer: Answer = model.ask([request.chat], replace(request.settings, seed=seed))[0]
    thought = {"thinking": answer.thinking} if answer.thinking else {}
    counts = {"in": answer.input_tokens, "out": answer.output_tokens, "finished": answer.finished}
    return {"text": answer.text} | thought | counts


def line(row: dict) -> str:
    return json.dumps(row, ensure_ascii=False) + "\n"
