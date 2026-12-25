"""Lab 3, first step: count tokens of the same sentences in Polish and in English.

python labs/03_tokens/count.py          # downloads five tokenizers and FLORES-200 (45 MB in total)
python labs/03_tokens/count.py FOLDER   # keeps the FLORES-200 archive in a folder

Writes counts.csv: one row for each pair of sentences. The sentences themselves are not copied into the repository.
"""

import csv
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

import tiktoken

from promptlab import prompts, tasks, tokens

HERE = Path(__file__).parent
FLORES = "https://dl.fbaipublicfiles.com/nllb/flores200_dataset.tar.gz"
SHA256 = "b8b0b76783024b85797e5cc75064eb83fc5288b41e9654dabc7be6ae944011f6"

# The pair from the coursework script licz_tokeny.py.
COURSEWORK = (
    "Sztuczna inteligencja zmienia współczesną informatykę.",
    "Artificial intelligence is changing modern computing.",
)


def flores() -> list[tuple[str, str]]:
    """1012 sentences from Wikinews, Wikijunior and Wikivoyage, translated by professionals."""
    kept = Path(sys.argv[1]) / "flores200_dataset.tar.gz" if len(sys.argv) > 1 else None
    if kept and kept.exists():
        data = kept.read_bytes()
    else:
        with urllib.request.urlopen(FLORES) as reply:
            data = reply.read()
        if kept:
            kept.write_bytes(data)
    if hashlib.sha256(data).hexdigest() != SHA256:
        raise SystemExit("The FLORES-200 archive has changed.")
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        polish, english = (
            archive.extractfile(f"./flores200_dataset/devtest/{name}.devtest").read().decode("utf-8").splitlines()
            for name in ("pol_Latn", "eng_Latn")
        )
    return list(zip(polish, english, strict=True))


def main() -> None:
    pairs = [("news", *pair) for pair in flores()]
    for part in ("dev", "test"):
        both = zip(tasks.commands(part, "pl"), tasks.commands(part, "en"), strict=True)
        pairs += [("commands", pl.text, en.text) for pl, en in both]
    pairs.append(("coursework", *COURSEWORK))

    rows = [{"set": name, "characters pl": len(pl), "characters en": len(en)} for name, pl, en in pairs]
    for name in tokens.TOKENIZERS:
        tokenizer = tokens.load(name)
        for language, side in (("pl", 1), ("en", 2)):
            for row, number in zip(rows, tokens.count(tokenizer, [pair[side] for pair in pairs]), strict=True):
                row[f"{name} {language}"] = number

    # gpt-oss once more: the whole request with the hidden part, and the same text counted by another program.
    tokenizer, second = tokens.load("gpt-oss"), tiktoken.get_encoding("o200k_base")
    for language, side in (("pl", 1), ("en", 2)):
        texts = [pair[side] for pair in pairs]
        chats = [tokens.gpt_oss_request(prompts.ask_plainly(text)[1:]) for text in texts]
        for row, number, text in zip(rows, tokens.count(tokenizer, chats), texts, strict=True):
            row[f"request {language}"] = number
            row[f"tiktoken {language}"] = len(second.encode(text))

    with (HERE / "counts.csv").open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(f"counts.csv: {len(rows)} pairs")


if __name__ == "__main__":
    main()
