"""Runs the functions that the model wrote and saves which tests they fail. Read the functions before running this.

python labs/11_code_assistant/check.py
"""

import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from promptlab import gather, sandbox
from promptlab.functions import BY_NAME

FILE = Path(__file__).parent / "outcomes.json"
MODEL = "llama3.1"


def outcome(row: dict) -> dict:
    task, code = BY_NAME[row["task"]], sandbox.code_of(row["text"])
    failed = {
        name: len(sandbox.failures(code, task.name, cases))
        for name, cases in (("shown", task.shown), ("hidden", task.hidden))
    }
    names = {name: row[name] for name in ("task", "repeat", "way") if name in row}
    return names | failed


def outcomes() -> dict[str, list[dict]]:
    with ThreadPoolExecutor(4) as pool:
        return {plan: list(pool.map(outcome, gather.read(plan, MODEL))) for plan in ("11_write", "11_second")}


def main() -> None:
    lines = [
        f'"{plan}": [\n' + ",\n".join(json.dumps(row) for row in rows) + "\n]" for plan, rows in outcomes().items()
    ]
    FILE.write_text("{\n" + ",\n".join(lines) + "\n}\n", encoding="utf-8")
    print(f"saved {FILE.name}")


if __name__ == "__main__":
    main()
