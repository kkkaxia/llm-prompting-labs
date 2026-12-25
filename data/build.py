"""Rebuilds problems.jsonl and commands.jsonl from the published datasets.

python data/build.py          # downloads about 45 MB
python data/build.py FOLDER   # keeps the downloaded files in a folder and uses them the next time

Only entries whose label can be confirmed are used:
- GSM8K: every calculator note in the solution is recalculated and the last one must equal the answer;
- MASSIVE: all judges confirmed the category, and the English and the Polish entry carry the same one.
"""

import hashlib
import io
import json
import random
import sys
import tarfile
import urllib.request
from pathlib import Path

from promptlab.tasks import LABELS, label_holds

HERE = Path(__file__).parent
GSM8K = "https://raw.githubusercontent.com/openai/grade-school-math/3101c7d5072418e28b9008a6636bde82a006892c/grade_school_math/data/"
MASSIVE = "https://amazon-massive-nlu-dataset.s3.amazonaws.com/amazon-massive-dataset-1.1.tar.gz"
SHA256 = {
    GSM8K + "train.jsonl": "17f347dc51477c50d4efb83959dbb7c56297aba886e5544ee2aaed3024813465",
    GSM8K + "test.jsonl": "3730d312f6e3440559ace48831e51066acaca737f6eabec99bccb9e4b3c39d14",
    MASSIVE: "4cba5faa11c71437928e17cb1b9b3d8b8e727e7ea363a3a9a8045e19c0491577",
}
PROBLEMS = {"dev": 60, "test": 200}
COMMANDS = {"dev": 12, "test": 25}  # for each of the eight categories

# What the user wants, in one sentence. Shown only by the prompts with worked examples.
MEANINGS = json.loads((HERE / "meanings.json").read_text(encoding="utf-8"))


def download(url: str) -> bytes:
    kept = Path(sys.argv[1]) / url.rsplit("/", 1)[-1] if len(sys.argv) > 1 else None
    if kept and kept.exists():
        data = kept.read_bytes()
    else:
        with urllib.request.urlopen(url) as reply:
            data = reply.read()
        if kept:
            kept.parent.mkdir(parents=True, exist_ok=True)
            kept.write_bytes(data)
    if hashlib.sha256(data).hexdigest() != SHA256[url]:
        raise SystemExit(f"The file has changed: {url}")
    return data


def problems() -> list[dict]:
    rng = random.Random(2026)
    kept = {}
    for name in ("train", "test"):
        rows = [json.loads(line) for line in download(f"{GSM8K}{name}.jsonl").decode("utf-8").splitlines()]
        kept[name] = []
        for i, row in enumerate(rows):
            solution, answer = (part.strip() for part in row["answer"].split("####"))
            answer = answer.replace(",", "")
            if label_holds(solution, answer):
                entry = {"id": f"gsm8k-{name}-{i}", "question": row["question"], "answer": answer, "solution": solution}
                kept[name].append(entry)
        print(f"GSM8K {name}: {len(kept[name])} of {len(rows)} labels confirmed")
    short = [r for r in kept["train"] if r["solution"].count("\n") == 2 and len(r["question"]) < 220]
    chosen = [{"part": "shots", **r} for r in rng.sample(short, 4)]
    rows = rng.sample(kept["test"], sum(PROBLEMS.values()))
    return chosen + [{"part": "dev" if i < PROBLEMS["dev"] else "test", **r} for i, r in enumerate(rows)]


def commands() -> list[dict]:
    rng = random.Random(2026)
    texts = {}
    with tarfile.open(fileobj=io.BytesIO(download(MASSIVE))) as archive:
        for language, locale in (("en", "en-US"), ("pl", "pl-PL")):
            lines = archive.extractfile(f"1.1/data/{locale}.jsonl").read().decode("utf-8").splitlines()
            texts[language] = {row["id"]: row for row in map(json.loads, lines)}
    seen, groups = set(), {}
    for key, polish in texts["pl"].items():
        english = texts["en"][key]
        sure = all(judge["intent_score"] == 1 for judge in polish["judgments"])
        pair = {english["utt"], polish["utt"]}
        if not sure or english["scenario"] != polish["scenario"] or pair & seen or polish["scenario"] not in LABELS:
            continue
        seen |= pair
        row = {"id": f"massive-{key}", "label": polish["scenario"], "en": english["utt"], "pl": polish["utt"]}
        groups.setdefault((polish["partition"], polish["scenario"]), []).append(row)
    chosen = [{"part": "shots", **rng.choice(groups["train", label])} for label in LABELS]
    for row in chosen:
        row["meaning"] = MEANINGS.get(row["id"], "")
        if not row["meaning"]:
            print("needs a sentence in meanings.json:", row)
    for part, number in COMMANDS.items():
        rows = [row for label in LABELS for row in rng.sample(groups[part, label], number)]
        rng.shuffle(rows)
        chosen += [{"part": part, **row} for row in rows]
    return chosen


def main() -> None:
    for name, rows in (("problems", problems()), ("commands", commands())):
        text = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        (HERE / f"{name}.jsonl").write_text(text, encoding="utf-8")
        print(f"{name}.jsonl: {len(rows)} rows")


if __name__ == "__main__":
    main()
