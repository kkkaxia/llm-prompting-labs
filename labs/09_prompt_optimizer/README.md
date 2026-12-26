# Lab 9: does a prompt optimizer earn its place?

[DSPy](https://github.com/stanfordnlp/dspy) can look for a better prompt by itself: it tries instructions and examples on labelled questions and keeps the
best one. The search is compared here with two things that cost nothing: eight examples taken at random by DSPy, and the plain prompt of lab 4, which has a short instruction written by hand and one random example of every category.

![Left: right answers of six kinds of prompts on test commands. Right: score of every tried prompt during the search against its result on test commands](figure.png)

## What came out

Qwen2.5 0.5B sorted 200 Polish voice commands into eight categories, three replies to each. No search has seen these commands.

| Prompt | Right | 95% interval | Tokens in |
|---|---:|---:|---:|
| plain instruction | 32% | 26 to 37 | 77 |
| DSPy, no examples | 33% | 29 to 38 | 169 |
| plain, 1 random example of each category | 62% | 56 to 69 | 635 |
| DSPy, 8 random examples | 54% | 50 to 59 | 513 |
| DSPy, random search | 59% | 54 to 63 | 523 |
| DSPy, MIPROv2 | 60% | 56 to 65 | 615 |

- **Most of the gain comes from examples, not from the search.** Eight random ones already add 21 points (95% interval 16 to 26).
- **The searches add 4 and 6 points on average, and this is not settled.** Every search was done four times, each time on another half of the
  labelled commands. Compared with random examples from the same half, random search gave a result from 1 point lower to 9 points higher, and
  MIPROv2 from 8 lower to 21 higher.
- **Neither search beats the plain prompt** with one random example of every category: the differences of 4 and 2 points in its favour are within
  noise. It is ahead of random examples by 8 points (3 to 13). This lead cannot be put down to the choice of examples alone, because the
  templates differ too: one prompt is the short instruction of lab 4, the other is built by DSPy. The random and the found prompts also never
  show all eight categories, only four to seven of them. Which of the two matters was not tested.

## How much of the lead is luck?

Each search tried twelve prompts on 48 commands and kept the one with the highest score. All 96 prompts were later asked about 100 test commands.

The chosen prompts lead the average of their search by 15 points during the search and by 11 on the test commands. So the choice is useful, but
part of the lead was luck, and a score from a search is too good to be reported as the result. In three of the eight searches the chosen prompt
is also the best of its twelve on the test commands, in the others it comes second to fourth.

## What the optimizer writes

MIPROv2 asks a second model, here Llama 3.1 8B, to propose instructions. Two of the four winning prompts have an instruction that a person would
not leave in:

- one ends with "respond with the correct category (email, lists, or news)", which are three of the eight categories,
- one still contains the unfilled places of a template: "Given the {dataset_description} and the module {module}, construct an instruction".

The first of them is the worst of all found prompts, 48% on the test commands. The second gets 60%, not far from the others, probably because the
examples that follow carry most of the information. A found prompt has to be read before it is used.

## How it was checked

- The 96 saved prompts contain no test command, and the examples in each come only from its own half of the labelled commands. Both are tests in
  `tests/test_optimizer.py`.
- Replies are read by one rule in the search and in the comparison. DSPy alone counts a bare "email" as a failure, because the name of the field
  is missing.
- A test on made-up results shows what choosing does: twelve prompts that are all right in 70% of cases, compared on 48 questions, give a winner
  that looks about 10 points better than the average.
- The intervals in the table count the choice of test commands. They do not count another division of the labelled commands, so the results of
  the four divisions are given separately.

## Code

[`src/promptlab/optimizer.py`](../../src/promptlab/optimizer.py) runs the searches and saves every tried prompt as plain messages.
`python labs/09_prompt_optimizer/run.py` counts everything from them and from the saved replies. A new search needs
`pip install -e ".[optimizer]"` and a running Ollama: `python -m promptlab collect 09_programs --model qwen2.5:0.5b --out my_answers`.
