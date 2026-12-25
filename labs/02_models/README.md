# Lab 2: comparing models

Every model gets the same questions, the same settings and several replies to each question. The answers are graded by a rule and not by eye.

![Five bar charts: right answers of four models on word problems, English and Polish commands, and the share of Polish and English explanations with 3-4 sentences](figure.png)

## What came out

100 questions of each kind and ten explanations in each language at temperature 0.7. Right answers, and in the last two columns replies that keep
to 3-4 sentences:

| Model | Word problems | English commands | Polish commands | 3-4 sentences, Polish | 3-4 sentences, English |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 0.5B | 41% | 56% | 39% | 4% | 58% |
| Qwen2.5 1.5B | 58% | 95% | 86% | 28% | 80% |
| Bielik v3 1.5B | 68% | 79% | 80% | 76% | 68% |
| Llama 3.1 8B | 74% | 96% | 98% | 98% | 100% |

- Bielik and the larger Qwen have the same number of parameters, and neither is better at everything. Bielik solves 10 points more word
  problems (95% interval 3 to 18). Qwen sorts English commands better by 16 points (10 to 23). On Polish commands the difference of 6 points is
  within noise.
- Bielik keeps to the length more often in Polish, by 48 points (28 to 68). In English Qwen is ahead by 12 points, which is within noise.
- An explanation could have 240 tokens. This limit cut 42 of 50 Polish replies of Qwen 0.5B and 21 of 50 of Qwen 1.5B, against 1 of 50 of Bielik
  and of Llama. A cut reply does not count as 3-4 sentences.
- Bielik was trained on Polish texts and sorts Polish commands as well as English ones: the difference of 2 points is within noise. The
  two Qwen models lose 16 points (9 to 25) and 9 points (3 to 16) on Polish.

## What would one question say?

Take any of the 100 word problems and one reply from each Qwen model. In 60% of such trials both are right or both are wrong, in 28.5% the
larger model wins and in 11.5% the smaller one does. On all questions the larger model is ahead by 17 points (95% interval 8 to 26).

## Mistakes in the first version

- One question, one reply from each model, and marks from 1 to 5 given by eye. The cloud model got 4.5 and the local one 4 for keeping to the
  limit of 3-4 sentences, although both replies kept to it.
- The cloud model was asked with temperature 0.7 and a limit of 1000 tokens. The local one got neither, so Ollama used its own settings:
  temperature 0.8, top-k 40, top-p 0.9.
- The time of the first local reply includes loading the model. Measured five times with Llama 3.1 8B on an
  Apple M5 with 32 GB of memory, the median is 4.8 s, of which 1.1 s is loading. With the model already in memory it is 3.6 s. The times spread
  widely, from 3.0 to 8.3 s and from 2.1 to 6.8 s, because every reply has another length.

## A model that spoke nonsense

Bielik first answered with random pieces of words. Its file in the GGUF format holds 515 tables of numbers, but its description leaves out that
some of them are biases, and transformers 5.27 skipped those without a message. With the biases switched on all 515 tables are used and the replies
make sense. The fix is in [`src/promptlab/local.py`](../../src/promptlab/local.py).

## How it was checked

- A category counts only when the reply names exactly one from the list. Sentences are counted by code tested on abbreviations and lists.
- Ten explanations are few. In a simulation with ten questions the 95% intervals contained the truth in about 90% of cases, so the ones for 3-4
  sentences are a little too narrow.
- Bielik runs from an 8-bit file and Llama from a 4-bit one, Qwen at full 16-bit precision. The table compares these files, not the
  models at their best.

## Code

`python labs/02_models/run.py` counts everything from the saved replies. `python labs/02_models/time_loading.py` measures loading and needs a
running Ollama with `llama3.1`.
