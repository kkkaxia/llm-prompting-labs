# Data

Two small labelled sets, rebuilt by `python data/build.py` from the published files. The script checks the SHA-256 of every
download.

| File | Rows | Source | Licence |
|---|---:|---|---|
| `problems.jsonl` | 264 | [GSM8K](https://github.com/openai/grade-school-math), Cobbe et al. 2021 | MIT, text in [`LICENSE-GSM8K.txt`](LICENSE-GSM8K.txt) |
| `commands.jsonl` | 304 | [MASSIVE 1.1](https://github.com/alexa/massive), FitzGerald et al. 2022, built on [SLURP](https://github.com/pswietojanski/slurp), Bastianelli et al. 2020 | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) |
| `meanings.json` | 8 | written for this repository | MIT |

Changes to the originals: a random sample was taken, fields that are not used were left out, and MASSIVE commands were joined into
Polish and English pairs.

## Parts

| Part | Problems | Commands | Used for |
|---|---:|---:|---|
| `shots` | 4 | 8 | worked examples shown in a prompt, taken from the training parts of both sets |
| `dev` | 60 | 96 | choosing a prompt |
| `test` | 200 | 200 | the number that is reported |

## Are the labels right?

- Every GSM8K solution keeps its calculations as notes such as `<<48/2=24>>`. The script recalculates all notes and compares the last
  one with the answer. 1203 of the 1319 test problems pass, and only these are used. The rest may be right too, but their notes do not
  end with the answer. `tests/test_tasks.py` repeats the check for the saved rows.
- A MASSIVE command is used when all its judges confirmed the category, and the same category is given in English and in Polish.
  The categories have equal shares, so guessing one of them gives 12.5%.
- Polish commands are localised, not translated word for word: another shop or city may appear in them.

FLORES-200 ([CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)) is downloaded by `labs/03_tokens/count.py`. Its sentences
are not copied here, only the numbers of tokens.
