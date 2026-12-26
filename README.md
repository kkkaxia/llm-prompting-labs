<a id="readme-top"></a>

<p align="right"><b>English</b> | <a href="README.pl.md">Polski</a></p>

<img src="docs/banner.png" alt="Banner with the title and rows of coloured squares: right, wrong and unclear replies of a model at temperatures 0.3, 0.7 and 1" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/llm-prompting-labs/ci.yml?style=for-the-badge&label=tests&color=1e2648)](https://github.com/kkkaxia/llm-prompting-labs/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![License: MIT](https://img.shields.io/badge/license-MIT-b5470f?style=for-the-badge)](LICENSE)

# LLM prompting labs

Prompts are tested here like code: questions with known answers, several replies to each, a rule that reads the answer and an interval for every
difference. Asked to work in steps, a small model solves 39% of word problems instead of 6%. Twelve labs go from the temperature to three small
applications.

All numbers come from open models with 0.5 to 8 billion parameters, run on one computer (Apple M5, 32 GB of memory). None of the measured replies
comes from a cloud model. Five pictures in lab 8 were drawn in the cloud by FLUX.1 schnell, and the shares of colours counted on one of them are
the only measurement of what a cloud model made. The Groq client is tested on prepared replies. The versions and licences of the seven models are
listed in [`answers/README.md`](answers/README.md). Built with Llama.

[Labs](#labs) | [Temperature](#one-question-ten-replies) | [Ways of asking](#steps-or-examples) | [Schemas](#a-schema-forces-the-form) | [Applications](#applications) | [Run it](#run-it) | [Structure](#structure)

## Labs

<table>
<tr>
<td width="50%"><a href="labs/01_temperature/README.md"><img src="docs/cards/01_temperature.jpg" alt="Voice commands sorted right at temperatures 0, 0.7 and 1.5: Qwen 1.5B 95%, 96% and 94%, Qwen 0.5B 65%, 56% and 34%" width="100%"></a><br><b><a href="labs/01_temperature/README.md">1. Temperature</a></b><br>Temperature 0.7 costs the smaller model 10 points in sorting commands and the larger one none that can be measured. At 1.5 long replies of both fall apart.</td>
<td width="50%"><a href="labs/02_models/README.md"><img src="docs/cards/02_models.jpg" alt="Bielik and Qwen with 1.5 billion parameters: word problems 68% and 58%, English commands 79% and 95%, 3-4 sentences in Polish 76% and 28%" width="100%"></a><br><b><a href="labs/02_models/README.md">2. Comparing models</a></b><br>Two models of the same size: Bielik solves more word problems, 68% against 58%, and Qwen sorts more English commands, 95% against 79%.</td>
</tr>
<tr>
<td><a href="labs/03_tokens/README.md"><img src="docs/cards/03_tokens.jpg" alt="Polish tokens for one English token: GPT-2 2.68, gpt-oss 1.64, Bielik v3 0.69" width="100%"></a><br><b><a href="labs/03_tokens/README.md">3. Tokens and cost</a></b><br>The same news in Polish needs 1.64 times as many tokens in gpt-oss, and only 0.69 in Bielik, whose tokenizer was made for Polish.</td>
<td><a href="labs/04_prompts/README.md"><img src="docs/cards/04_prompts.jpg" alt="Word problems solved when answering at once and step by step: Qwen 1.5B 14% and 58%, Qwen 0.5B 6% and 39%" width="100%"></a><br><b><a href="labs/04_prompts/README.md">4. Ways of asking</a></b><br>Working in steps helps both models with word problems. Examples help only the smaller one, and only with commands.</td>
</tr>
<tr>
<td><a href="labs/05_sampling/README.md"><img src="docs/cards/05_sampling.jpg" alt="Word problems solved by Qwen2.5 1.5B in Ollama at temperature 1.5: 2% without a limit, 11% with top-k 40, 60% with top-p 0.9" width="100%"></a><br><b><a href="labs/05_sampling/README.md">5. Other settings</a></b><br>Top-p 0.9 repairs a high temperature for Qwen2.5 1.5B in Ollama: 60% of word problems solved instead of 2%. Hidden reasoning solves more than written steps, but loses when the reply has to be short.</td>
<td><a href="labs/06_voting/README.md"><img src="docs/cards/06_voting.jpg" alt="Word problems solved by one reply of Qwen 61% and by a vote of five 76%, trap problems 46% and 59%" width="100%"></a><br><b><a href="labs/06_voting/README.md">6. Voting</a></b><br>The most frequent of five replies is right in 76% of word problems, one reply in 61%. When the wrong replies agree, as in some trap problems, the vote repeats the mistake.</td>
</tr>
<tr>
<td><a href="labs/07_text_to_sql/README.md"><img src="docs/cards/07_text_to_sql.jpg" alt="Refused queries repaired by Llama 3.1 8B: told that it failed 22%, asked again 22%, shown the message 37%" width="100%"></a><br><b><a href="labs/07_text_to_sql/README.md">7. Questions to SQL</a></b><br>56% and 66% of first queries are right for two models. The message of the database helps the larger one to repair a refused query. Queries that run and are wrong give no message.</td>
<td><a href="labs/08_images_and_slides/README.md"><img src="docs/cards/08_images_and_slides.jpg" alt="The same four drawings twice: with the style in words every navy and orange is different, with colour codes all are the same" width="100%"></a><br><b><a href="labs/08_images_and_slides/README.md">8. Pictures and slides</a></b><br>Colour codes and one example in the prompt cut a series of drawings from 18 colours to 3. Most drawings still have wrong parts. In slides that Llama 3.1 8B makes from a text the form and the numbers are right in 80% of cases, but invented sentences are not caught.</td>
</tr>
<tr>
<td><a href="labs/09_prompt_optimizer/README.md"><img src="docs/cards/09_prompt_optimizer.jpg" alt="Polish commands sorted right: no examples 32%, DSPy with 8 random examples 54%, DSPy MIPROv2 60%, plain instruction with one random example of each category 62%" width="100%"></a><br><b><a href="labs/09_prompt_optimizer/README.md">9. A prompt optimizer</a></b><br>DSPy looks for a better prompt by itself. Eight random examples already give most of the gain, and no search beats a plain instruction with one random example of each category.</td>
<td><a href="labs/10_study_assistant/README.md"><img src="docs/cards/10_study_assistant.jpg" alt="Right answers from the notes: 100% with a search and the words of the notes, 39% with other words, 85% when all notes are sent" width="100%"></a><br><b><a href="labs/10_study_assistant/README.md">10. A study assistant</a></b><br>An application that answers from course notes. A simple search fails when the question uses other words: 39% right instead of 100%.</td>
</tr>
<tr>
<td><a href="labs/11_code_assistant/README.md"><img src="docs/cards/11_code_assistant.jpg" alt="Of 72 functions by Llama 3.1 8B 29 pass the three shown tests, and 20 of these also the hidden ones" width="100%"></a><br><b><a href="labs/11_code_assistant/README.md">11. A code assistant</a></b><br>28% of the functions pass all tests. Reading code, the model reports a mistake about as often where there is none, so the application runs tests.</td>
<td><a href="labs/12_review_pipeline/README.md"><img src="docs/cards/12_review_pipeline.jpg" alt="Average error when counting negative reviews in lists of 10 to 60: the model alone is wrong by 4.1 at 60, the program by 1.4" width="100%"></a><br><b><a href="labs/12_review_pipeline/README.md">12. A batch of reviews</a></b><br>A model sorts, a program counts, a person looks at the doubtful cases. Asked to count 60 reviews itself, the model is wrong by 4.1 on average.</td>
</tr>
</table>

## One question, ten replies

<img src="docs/temperature.gif" alt="Animation: one word problem asked ten times at temperatures 0, 0.7 and 1.5. On all 40 problems the replies agree in 99%, 33% and 0% of pairs, and 55%, 42% and 0% of them are right" width="100%">

The question is the first one of the test part, and every line is the end of a saved reply. The replies appear at a speed for reading, not at the
speed of the model. At 1.5 the text falls apart; boxes stand for characters that the font does not have. With top-k 40 and top-p 0.9, the limits
that Ollama adds by itself, the same temperature gives 21% of right answers instead of none. This was measured in transformers, where the
temperature is applied before the limits. Ollama applies top-p first, and [lab 5](labs/05_sampling/README.md) shows what that changes.

Does it depend on the model? For sorting commands it does: going from 0 to 0.7 costs the smaller Qwen 10 points more than the larger one (95%
interval 4 to 17). For word problems the gap between the two, 13 points, is within noise. At 1.5 the larger one falls there as well, from 60% to
3%.

## Steps or examples

<img src="labs/04_prompts/figure.png" alt="Three charts with the share of right answers for four ways of asking two models: steps lift word problems, examples lift sorting of commands" width="100%">

Four ways of asking were compared on 200 word problems and 200 voice commands in each language (100 for the larger model). The best way was
chosen on other questions.

- **Word problems.** Steps raise the smaller model from 6% to 39% and the larger one from 14% to 58%.
- **Commands.** Eight examples raise the smaller model from 55% to 81% in English and from 36% to 67% in Polish. The larger model gets 95% and
  86% when asked directly, and no other way helps it: the results are between 9 points lower and 1 point higher.

So the answer depends on the model, and a prompt has to be measured again when the model changes.

The notebook [`notebooks/tour.ipynb`](notebooks/tour.ipynb) follows this comparison from one reply to two hundred questions and to the bill. With
steps a question costs the smaller model four times as much, but a right answer costs less: 0.54 USD for a thousand instead of 0.83 at the prices
of gpt-oss-120b. For the larger model both ways cost about the same.

## A schema forces the form

Ollama can force the form of a reply with a JSON schema. Three labs compare this with a form that is only described in the prompt:

| Task | Right form: described | schema | Checked content right too: described | schema |
|---|---:|---:|---:|---:|
| Category and number of words of a command, Qwen2.5 0.5B | 1% | 100% | 0% | 6% |
| Three fields about a review, Gemma 3 1B | 0% | 100% | 0% | 7% |
| Three fields about a review, Llama 3.1 8B | 100% | 100% | 76% | 76% |
| Five slides from a text, Llama 3.1 8B | 75% | 100% | 55% | 80% |
| Five slides from a text, Gemma 3 1B | 88% | 100% | 50% | 38% |

The content is checked against labels and by counting, on the slides only by the numbers of the text. For Gemma's slides the schema gives a lower
result, but the difference is within noise. With a schema a program can always read the reply. Whether the reply is true has to be checked in
another way: against labels, against the source text, or by a person.

## Applications

<img src="labs/10_study_assistant/app.gif" alt="A question about the notes, the reply appears word by word, the fragments it comes from are opened, and a question without an answer in the notes is refused" width="100%">

The study assistant answers from the notes and shows the fragments that it used. The code assistant writes a function, runs tests and sends the
failed ones back. The third application sorts a file of reviews and leaves the doubtful ones for a person. All three work with a model in Ollama:

```bash
pip install -e ".[apps]"
ollama pull llama3.1
streamlit run labs/10_study_assistant/app.py    # also 11_code_assistant, 12_review_pipeline
```

## Mistakes found while rewriting

The first versions of labs 1 to 3 were scripts that asked once and printed the reply.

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

The first command downloads 1 GB of weights. The second one collects 10,224 replies, saves them as they come and goes on after a break. The
replies of labs 5 to 12 are collected in the same way from Ollama, for example
`python -m promptlab collect 07_sql --model llama3.1 --out my_answers`.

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
  gather.py      saved plans for Ollama, labs 5 to 12
  sampling.py, voting.py, traps.py, toolshare.py, sql.py, optimizer.py   labs 5, 6, 7 and 9
  drawings.py, slides.py, notes.py, chat.py, functions.py, sandbox.py, reviews.py   labs 8, 10, 11 and 12
data/            word problems, voice commands, notes and reviews with sources and licences
tests/           replies with known answers, numbers in the texts
```

## Limitations

- The models are small. The results do not say how a large cloud model reacts to the same prompts.
- Almost all tasks have one right answer, such as a number, a category or the result of a query. Good style is not measured.
- The notes, the reviews, the database and the programming tasks were written for this repository. They are cleaner than real ones.
- When there is no difference at all, one comparison in twenty still looks real by chance. Differences with an interval that ends within one
  point of zero are called "on the edge" on the lab pages, and nothing is concluded from them.
- GSM8K is a public set and the trap problems of lab 6 are known puzzles, so the models may have seen some of them in training.
- The prices come from one provider and one day, 24 December 2026.

## About

Coursework from Prompt Engineering at Lublin University of Technology, autumn 2026. The first scripts are in the
[history](https://github.com/kkkaxia/llm-prompting-labs/commits/main), the code was rewritten in December 2026. Sources and licences of the
questions are listed in [`data/README.md`](data/README.md).

Contact: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">back to top</a>)</p>
