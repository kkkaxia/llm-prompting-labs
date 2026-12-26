# Lab 5: settings besides temperature

Top-p and top-k limit the choice of the next token, a seed fixes the draw, a token limit ends the reply, and a schema forces its form. Each
setting is compared with what it should do, and then with its effect on questions with known answers. All models run in Ollama.

![Three charts: limits at two temperatures, problems solved within a limit of tokens for two ways of reasoning, and JSON replies with the right form, category and number of words](figure.png)

## What came out

- **Top-p makes a high temperature usable, top-k hardly does.** At temperature 1.5 Qwen2.5 1.5B in Ollama solves 2% of word problems. With top-p
  0.9 it solves 60%, which is within noise of its result at 0.7. With top-k 40 it stays at 11%.
- **Hidden reasoning needs room.** Qwen3 1.7B solves 85% of 60 word problems when it may reason first, and 58% with steps written in the reply.
  But within 256 tokens the order is reversed: 35% against 58%.
- **A schema gives the form, not the truth.** With a schema every reply of Qwen2.5 0.5B is valid JSON with the two asked fields, instead of 1%
  when the form is only described. The number of words in it is right in 7% of replies, and the category and the number together in 6%.
- **The same seed does not always give the same text.** Asked again in the same way, 100 replies of 100 are identical. Asked four at a time, 57
  are.

## Limits on the choice of a token

A model gives every token a chance. Top-k 5 keeps the five likeliest, top-p 0.8 keeps the fewest tokens that together reach 80%. Ten questions
such as "Name one fruit" were asked 300 times with each setting, and the drawn first tokens were compared with the chances computed by hand from
the model's own list. "Distance" is the share of draws that would have to change to match the computed chances.

| Setting | Tokens outside the limit | Distance | Distance by luck alone |
|---|---:|---:|---:|
| no limit | - | 5.2% | 4.9% |
| top-k 5 | 0 of 3000 | 3.0% | 3.2% |
| top-p 0.5 | 0 of 3000 | 1.4% | 1.5% |
| top-p 0.8 | 0 of 3000 | 2.5% | 2.5% |
| top-p 0.8, temperature 0.5 | 0 of 3000 | 1.9% | 2.1% |
| top-p 0.8, temperature 1.5 | 0 of 3000 | 3.3% | 2.7% |

In 4 of 60 comparisons (ten questions, six settings) the distance is larger than luck gives in 95 cases of 100. Three would be expected, so the
limits work as computed.

The last two rows show the order: Ollama applies top-p first and the temperature after it. In the other order a temperature of 1.5 would let more
tokens in, and 11% of the draws would fall outside the computed set. There were none. A temperature of 0.5 would keep fewer tokens, yet 161 draws
are tokens which that order would have removed. So with a low top-p a high temperature only mixes the few tokens that were kept.

## What the limits do to long replies

One hundred word problems with steps, two replies each, Qwen2.5 1.5B:

| Temperature | No limit | Top-p 0.9 | Top-k 40 |
|---|---:|---:|---:|
| 0.7 | 64% | 61% | 64% |
| 1.5 | 2% | 60% | 11% |

At 0.7 neither limit changes anything that can be measured. At 1.5 top-p brings back 58 points (95% interval 50 to 66) and top-k only 10 (5 to
15). The two limits differ where the model is almost sure of the next token, for example inside a number. Top-p then keeps one token, and the
temperature has nothing to mix. Top-k keeps forty in every place, and one odd token spoils the rest of a solution.

## A fixed seed

One hundred word problems were asked again with the same seed at temperature 0.7:

| Compared with the first run | Same text | Same answer | Right |
|---|---:|---:|---:|
| first run | - | - | 60 |
| the same question twice in a row | 92 | 96 | 60 |
| after all the other questions | 100 | 100 | 60 |
| four questions at a time | 57 | 87 | 61 |
| another seed | 0 | 55 | 63 |

A seed fixes the random numbers, not the chances. When a question is repeated at once, Ollama reuses its memory of the prompt, and in a batch of
four the numbers are added in another order. Both change the chances a little (by at most 1.1 points for a first token), and sometimes another
token wins. A seed repeats an experiment only when the requests are sent in the same way.

## Room for reasoning

Qwen3 1.7B can write its reasoning into a separate field before it answers. It was asked 60 word problems, twice each:

| Way | Right | Tokens written, median | Right within 128 | within 256 | within 512 | within 1024 |
|---|---:|---:|---:|---:|---:|---:|
| answer at once | 10% | 6 | 10% | 10% | 10% | 10% |
| steps in the reply | 58% | 88 | 37% | 58% | 58% | 58% |
| hidden reasoning | 85% | 316 | 7% | 35% | 68% | 83% |

Hidden reasoning beats steps by 28 points (95% interval 15 to 40) when it may take as long as it needs, and writes 521 tokens on average instead
of 97. Within 256 tokens it is 23 points behind (10 to 35). When the limit comes too early, nothing is left for the user: in a separate run with
a limit of 512 tokens, 15 replies of 60 were cut, and all 15 were empty, because every token went into the reasoning.

## Replies in JSON

The model gets a voice command and returns its category and the number of its words. One hundred commands, three replies each:

| Model | Form | Fits the schema | Right category | Right number of words |
|---|---|---:|---:|---:|
| Qwen2.5 0.5B | asked in the prompt | 1% | 62% | 0% |
| | JSON mode | 3% | 59% | 0% |
| | schema | 100% | 73% | 7% |
| Qwen2.5 1.5B | asked in the prompt | 99% | 93% | 11% |
| | JSON mode | 100% | 94% | 10% |
| | schema | 100% | 95% | 14% |

Asked only in the prompt, the small model names categories that are not on the list ("recipe") and puts a word where a number should be ("words":
"tuna"). JSON mode guarantees that the reply can be parsed, nothing more. The schema leaves only the eight categories to choose from, and the
right one comes up 12 points more often than without it (95% interval 6 to 17). For the larger model the schema changes nothing that can be
measured.

The number of words shows the other side. A field with a whole number in it looks like a measurement, but both models are worse at it than a
constant: always writing the most common number would be right in 22% of cases. What can be computed should be computed by the program, not asked
for in the schema.

## How it was checked

- All replies come from Ollama 0.40.24 with 4-bit weights. Another version may add up the numbers differently and give other texts for a seed.
- The computed sets of tokens are tested on made-up chances counted by hand (`tests/test_sampling.py`). There is also a test of the test: draws
  from a sampler with a wrong temperature are recognised in more than 90% of cases, draws from a right one are rejected in about 5%.
- "Within a limit" is counted from replies with a limit of 3000 tokens: a reply that needed more than the limit counts as unsolved. This was
  checked by really asking with a limit of 512 and the same seeds: 59 of 60 replies ended or were cut as the count says.
- A reply wrapped in a Markdown code block is accepted as JSON in the table. Read strictly, almost no reply without JSON mode can be parsed at
  once: 1% for the smaller model and 0% for the larger one.

## Code

[`src/promptlab/sampling.py`](../../src/promptlab/sampling.py) computes the limits, checks the JSON and holds the plans,
[`src/promptlab/gather.py`](../../src/promptlab/gather.py) asks and saves. `python labs/05_sampling/run.py` counts everything from the saved replies.
