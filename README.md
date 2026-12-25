<a id="readme-top"></a>

<p align="right"><b>English</b> | <a href="README.pl.md">Polski</a></p>

<img src="docs/banner.png" alt="Banner with the title and rows of coloured squares: right, wrong and unclear replies of a model at temperatures 0.3, 0.7 and 1" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/llm-prompting-labs/ci.yml?style=for-the-badge&label=tests&color=1e2648)](https://github.com/kkkaxia/llm-prompting-labs/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/license-MIT-b5470f?style=for-the-badge)](LICENSE)

# LLM prompting labs

Prompts are tested here like code: questions with known answers, several replies to each, a rule that reads the answer and an interval for every
difference. Asked to work in steps, a small model solves 39% of word problems instead of 6%.

All numbers come from open models run on one computer: Qwen2.5 0.5B and 1.5B, Bielik v3 1.5B and Llama 3.1 8B. There are no results from a
cloud model. The Groq client is tested only on prepared replies, because there was no key.

[Labs](#labs) | [Temperature](#one-question-ten-replies) | [Ways of asking](#steps-or-examples) | [Mistakes found](#mistakes-found-while-rewriting) | [Run it](#run-it) | [Structure](#structure)

## Labs

<table>
<tr>
<td width="50%"><a href="labs/01_temperature/README.md"><img src="docs/cards/01_temperature.jpg" alt="Word problems solved at temperatures 0, 0.7 and 1.5: Qwen 1.5B 60%, 60% and 3%, Qwen 0.5B 55%, 42% and 0%" width="100%"></a><br><b><a href="labs/01_temperature/README.md">1. Temperature</a></b><br>Temperature 0.7 costs the smaller model right answers and the larger one none that can be measured. At 1.5 long replies of both fall apart.</td>
<td width="50%"><a href="labs/02_models/README.md"><img src="docs/cards/02_models.jpg" alt="Bielik and Qwen with 1.5 billion parameters: word problems 68% and 58%, English commands 79% and 95%, 3-4 sentences kept 76% and 28%" width="100%"></a><br><b><a href="labs/02_models/README.md">2. Comparing models</a></b><br>Two models of the same size: Bielik solves more word problems, 68% to 58%, and Qwen sorts more English commands, 95% to 79%.</td>
</tr>
<tr>
<td><a href="labs/03_tokens/README.md"><img src="docs/cards/03_tokens.jpg" alt="Polish tokens for one English token: GPT-2 2.68, gpt-oss 1.64, Bielik v3 0.69" width="100%"></a><br><b><a href="labs/03_tokens/README.md">3. Tokens and cost</a></b><br>The same news in Polish needs 1.64 times as many tokens in gpt-oss, and only 0.69 in Bielik, whose tokenizer was made for Polish.</td>
<td><a href="labs/04_prompts/README.md"><img src="docs/cards/04_prompts.jpg" alt="Word problems solved when answering at once and step by step: Qwen 1.5B 14% and 58%, Qwen 0.5B 6% and 39%" width="100%"></a><br><b><a href="labs/04_prompts/README.md">4. Ways of asking</a></b><br>Working in steps helps both models with word problems. Examples help only the smaller one, and only with commands.</td>
</tr>
</table>

## One question, ten replies

<img src="docs/temperature.gif" alt="Animation: one word problem asked ten times at temperatures 0, 0.7 and 1.5. On all 40 problems the replies agree in 99%, 33% and 0% of pairs, and 55%, 42% and 0% of them are right" width="100%">

The question is the first one of the test part, and every line is the end of a saved reply. The replies appear at a speed for reading, not at the
speed of the model. At 1.5 the text falls apart; boxes stand for characters that the font does not have. With the limits that Ollama adds by itself (top-k 40, top-p 0.9) the same temperature gives 21% of
right answers instead of none.

The larger Qwen keeps its 60% at temperature 0.7, a difference within noise, and drops to 3% at 1.5. Its one-word answers hold even there:
95% at 0 and 94% at 1.5, also within noise.

## Steps or examples

<img src="labs/04_prompts/figure.png" alt="Three charts with the share of right answers for four ways of asking two models: steps lift word problems, examples lift sorting of commands" width="100%">

Four ways of asking were compared on 200 word problems and 200 voice commands in each language (100 for the larger model). The best way was
chosen on other questions.

- **Word problems.** Steps raise the smaller model from 6% to 39% and the larger one from 14% to 58%.
- **Commands.** Eight examples raise the smaller model from 55% to 81% in English and from 36% to 67% in Polish. The larger model gets 95% and 86%
  without them, and no other way is better: all differences are within noise.

So the answer depends on the model, and a prompt has to be measured again when the model changes.

The notebook [`notebooks/tour.ipynb`](notebooks/tour.ipynb) follows this comparison from one reply to two hundred questions and to the bill. With
steps a question costs the smaller model four times as much, but a right answer costs less: 0.54 USD for a thousand instead of 0.83 at the prices
of gpt-oss-120b. For the larger model both ways cost about the same.

## Mistakes found while rewriting

The first versions were scripts that asked once and printed the reply.

| Lab | Mistake | Effect | Now |
|---|---|---|---|
| 1 | one reply at each temperature | sameness and correctness could not be seen | ten replies to 108 questions |
| 1 | "temperature 0 is deterministic", never checked | true only for the same batch and chip: otherwise 14 or 15 texts of 100 change | asked in four ways |
| 2 | different settings for the two models | a comparison of settings as well as of models | the same settings, all written down |
| 2 | loading counted as the time of an answer | 1.1 s of 4.8 s | measured separately |
| 3 | language compared by whole requests | ratio 1.14 instead of 2.43 for the same pair of sentences | texts counted alone, 1012 pairs |

## Run it

```bash
git clone https://github.com/kkkaxia/llm-prompting-labs.git
cd llm-prompting-labs
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -m venv .venv, .venv\Scripts\activate
pip install -e ".[dev]"
python labs/04_prompts/run.py
```

Every lab has its own `run.py`, which counts the saved replies again and writes `figure.png` and `results.json` next to itself. No model, key or
network is needed. `python labs/01_temperature/animation.py` draws the animation again.

To ask a model yourself, install `pip install -e ".[local]"` (PyTorch and transformers, the weights are downloaded once at a pinned version):

```bash
python -m promptlab ask "What is recursion?" --with local
python -m promptlab collect prompts --model qwen-0.5b --out my_answers
```

`--with ollama` asks a running Ollama and `--with groq` asks Groq with the key from `GROQ_API_KEY`. Both need `pip install -e ".[cloud]"`.

Tests: `pytest`. `pytest --nbmake notebooks` runs the notebook.

## Structure

```text
labs/            one folder per lab: page, script, figure, numbers
answers/         every reply of the models, with versions and settings
notebooks/       tour.ipynb, are the steps worth their tokens
src/promptlab/
  models.py      one interface, clients for Ollama and Groq, a stand-in for tests
  local.py       small models with transformers, weights at pinned versions
  tasks.py       questions, reading and grading of replies
  prompts.py     four ways of asking
  collect.py     plans of the experiments, saving and going on after a break
  evaluate.py, stats.py   tables, agreement, intervals
  tokens.py      tokenizers and prices
data/            word problems and voice commands with sources and licences
tests/           replies with known answers, numbers in the texts
```

## Limitations

- The models are small. The results do not say how a large cloud model reacts to the same prompts.
- Two kinds of tasks with one right answer: school arithmetic and sorting of voice commands. Good style is not measured.
- GSM8K is a public set, so the models may have seen some of its problems in training.
- The prices come from one provider and one day, 24 December 2026.

## About

Coursework from Prompt Engineering at Lublin University of Technology, autumn 2026. The first scripts are in the
[history](https://github.com/kkkaxia/llm-prompting-labs/commits/main), the code was rewritten in December 2026.
Sources and licences of the questions are listed in [`data/README.md`](data/README.md).

Contact: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">back to top</a>)</p>
