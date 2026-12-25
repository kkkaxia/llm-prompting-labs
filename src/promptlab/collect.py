"""Asks the models and saves every answer at once, so that an interrupted run can go on from the same place.

python -m promptlab collect temperature --model qwen-0.5b
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Iterable, Iterator
from dataclasses import asdict, dataclass, replace
from pathlib import Path

import numpy as np

from promptlab import prompts, stats, tasks
from promptlab.models import OLLAMA_DEFAULTS, Chat, Model, Settings

ANSWERS = Path(__file__).resolve().parents[2] / "answers"
BATCH = 80
OPEN_SAMPLING, CUT_SAMPLING = "full", "ollama"  # no limits, and the top-k and top-p that Ollama adds by itself


@dataclass(frozen=True)
class Job:
    """One answer to collect. All fields together are its name."""

    set: str  # problems, commands en, commands pl, open, explain en, explain pl
    variant: str
    id: str
    repeat: int
    temperature: float
    sampling: str = OPEN_SAMPLING

    def settings(self) -> Settings:
        cut = self.sampling == CUT_SAMPLING
        # The same limit for every way of asking, so that a cut answer never favours one of them.
        limit = {"problems": 400, "commands": 60, "open": 120, "explain": 240}
        return Settings(
            temperature=self.temperature,
            max_tokens=limit[self.set.split()[0]],
            top_p=OLLAMA_DEFAULTS.top_p if cut else 1.0,
            top_k=OLLAMA_DEFAULTS.top_k if cut else 0,
        )


def _examples(name: str, part: str) -> list[tasks.Example]:
    kind, _, language = name.partition(" ")
    return tasks.problems(part) if kind == "problems" else tasks.commands(part, language)


def chats(jobs: Iterable[Job]) -> list[Chat]:
    known, shots, result = {}, {}, []
    for job in jobs:
        kind, _, language = job.set.partition(" ")
        if kind == "open":
            result.append(prompts.ask_plainly(prompts.OPEN[job.id]))
            continue
        if kind == "explain":
            text = prompts.EXPLAIN[language].format(term=prompts.TERMS[language][int(job.id)])
            result.append(prompts.ask_plainly(text))
            continue
        if job.set not in known:
            known[job.set] = {e.id: e for part in ("dev", "test") for e in _examples(job.set, part)}
            shots[job.set] = _examples(job.set, "shots")
        result.append(prompts.build(kind, job.variant, known[job.set][job.id], shots[job.set]))
    return result


SETS = ("problems", "commands en", "commands pl")
TEMPERATURES = (0.3, 0.7, 1.0, 1.5)
EVERYDAY = 0.7  # the temperature used in the coursework scripts


def temperature_plan(repeats: int = 10, cut: bool = True) -> Iterator[Job]:
    """Lab 1: the same questions repeated at every temperature, and at the highest one also with Ollama's limits."""
    asked = [("commands en", "direct", e.id) for e in tasks.commands("test", "en")[:60]]
    asked += [("open", "plain", name) for name in prompts.OPEN]
    asked += [("problems", "steps", e.id) for e in tasks.problems("test")[:40]]
    settings = [(t, OPEN_SAMPLING) for t in (0.0, *TEMPERATURES)] + [(1.5, CUT_SAMPLING)] * cut
    for temperature, sampling in settings:
        for name, variant, key in asked:
            for repeat in range(repeats):
                yield Job(name, variant, key, repeat, temperature, sampling)


def temperature_short_plan() -> Iterator[Job]:
    """Lab 1: the check on a second model, with four repeats."""
    return temperature_plan(repeats=4, cut=False)


def prompts_plan() -> Iterator[Job]:
    """Labs 2 and 4: every way of asking, on the part for choosing and on the part for the final number."""
    for name in SETS:
        for variant in prompts.VARIANTS:
            for part in ("dev", "test"):
                for example in _examples(name, part):
                    for repeat in range(3):
                        yield Job(name, variant, example.id, repeat, EVERYDAY)


def prompts_short_plan() -> Iterator[Job]:
    """Labs 2 and 4: the check on a second model, on the first 100 test questions and with two repeats."""
    for name in SETS:
        for variant in prompts.VARIANTS:
            for example in _examples(name, "test")[:100]:
                for repeat in range(2):
                    yield Job(name, variant, example.id, repeat, EVERYDAY)


def explain_plan() -> Iterator[Job]:
    """Lab 2: does the model keep to "3-4 sentences"? Counted, not judged."""
    for language in ("pl", "en"):
        for i in range(len(prompts.TERMS[language])):
            for repeat in range(5):
                yield Job(f"explain {language}", "plain", str(i), repeat, EVERYDAY)


def again_plan() -> Iterator[Job]:
    """The two main comparisons of lab 4 once more, with other random numbers and on another processor."""
    for name in ("problems", "commands en"):
        for variant in ("direct", "steps"):
            for example in _examples(name, "test")[:100]:
                for repeat in range(3):
                    yield Job(name, variant, example.id, repeat, EVERYDAY)


def others_plan() -> Iterator[Job]:
    """Lab 2: the same 100 questions of each kind for the models that are only compared with Qwen."""
    for name, variant in (("commands en", "direct"), ("commands pl", "direct"), ("problems", "steps")):
        for example in _examples(name, "test")[:100]:
            for repeat in range(2):
                yield Job(name, variant, example.id, repeat, EVERYDAY)


def greedy_plan() -> Iterator[Job]:
    """Temperature 0 on problems with steps, to compare devices, batches and programs."""
    for example in tasks.problems("test")[:100]:
        yield Job("problems", "steps", example.id, 0, 0.0)


PLANS = {
    "temperature": temperature_plan,
    "temperature_short": temperature_short_plan,
    "prompts": prompts_plan,
    "prompts_short": prompts_short_plan,
    "explain": explain_plan,
    "others": others_plan,
    "again": again_plan,
    "greedy": greedy_plan,
}


def path(plan: str, model: str, folder: Path = ANSWERS) -> Path:
    return folder / plan / f"{model}.jsonl"


def read(plan: str, model: str, folder: Path = ANSWERS) -> list[dict]:
    """Saved answers. A last line cut by an interruption is left out."""
    file = path(plan, model, folder)
    if not file.exists():
        return []
    rows = []
    # Not splitlines(): a reply may hold other characters that Python takes for the end of a line.
    for line in file.read_text(encoding="utf-8").split("\n"):
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            break
    return rows


def _job(row: dict) -> Job:
    return Job(**{field: row[field] for field in Job.__dataclass_fields__})


def _seed(*parts: object) -> int:
    return int.from_bytes(hashlib.sha256(repr(parts).encode()).digest()[:4], "big")


def batches(jobs: Iterable[Job], size: int = BATCH) -> list[list[Job]]:
    """Jobs with the same settings go together. The split never depends on what is already done."""
    groups: dict[tuple, list[Job]] = {}
    for job in jobs:
        groups.setdefault((job.set, job.variant, job.settings()), []).append(job)
    return [group[i : i + size] for group in groups.values() for i in range(0, len(group), size)]


def collect(plan: str, model: Model, folder: Path = ANSWERS, *, seed: int = 0, size: int = BATCH, stop_after=None):
    """Ask for every answer that is not saved yet. `stop_after` limits the number of batches."""
    file = path(plan, model.name, folder)
    file.parent.mkdir(parents=True, exist_ok=True)
    saved = read(plan, model.name, folder)
    file.write_text("".join(_line(row) for row in saved), encoding="utf-8")
    if hasattr(model, "about"):
        about = json.dumps({**model.about(), "seed": seed, "batch": size}, indent=2)
        file.with_suffix(".about.json").write_text(about + "\n", encoding="utf-8")
    done = {_job(row) for row in saved}
    waiting = [batch for batch in batches(PLANS[plan](), size) if not done.issuperset(batch)]
    for number, batch in enumerate(waiting[:stop_after], 1):
        settings = replace(batch[0].settings(), seed=_seed(seed, plan, model.name, batch[0]))
        answers = model.ask(chats(batch), settings)
        rows = [
            {**asdict(job), "text": a.text, "in": a.input_tokens, "out": a.output_tokens, "finished": a.finished}
            | ({} if a.seconds is None else {"seconds": round(a.seconds, 3), "load": round(a.load_seconds, 3)})
            for job, a in zip(batch, answers, strict=True)
            if job not in done
        ]
        with file.open("a", encoding="utf-8") as out:
            out.write("".join(_line(row) for row in rows))
        print(f"{plan} {model.name}: batch {number} of {len(waiting)}, {batch[0].set}, {batch[0].variant}", flush=True)


def _line(row: dict) -> str:
    return json.dumps(row, ensure_ascii=False) + "\n"


def first_tokens(model, folder: Path = ANSWERS, draws: int = 200) -> None:
    """Lab 1: the share of equal first tokens, computed from the scores of the model and then drawn.

    Tokens that look the same after cleaning, such as "The" with and without a space, are one outcome.
    """
    examples = tasks.commands("test", "en")[:20]
    asked = chats([Job("commands en", "direct", e.id, 0, 1.0) for e in examples])
    asked += [prompts.ask_plainly(text) for text in prompts.OPEN.values()]
    texts, groups = np.unique(model.token_texts(), return_inverse=True)
    rows = []
    for number, chat in enumerate(asked):
        scores = model.next_token(chat)[: len(groups)]
        for temperature in TEMPERATURES:
            chances = np.bincount(groups, stats.softmax(scores, temperature), minlength=len(texts))
            settings = Settings(temperature=temperature, max_tokens=1, seed=_seed("first", number, temperature))
            drawn = [answer.text for answer in model.ask([chat] * draws, settings)]
            rows.append(
                {
                    "question": number,
                    "temperature": temperature,
                    "expected": round(float((chances**2).sum()), 6),
                    "drawn": drawn,
                }
            )
    file = path("first_tokens", model.name, folder)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("".join(_line(row) for row in rows), encoding="utf-8")
