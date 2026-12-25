# Lab 1: temperature

Temperature decides how freely a model draws the next piece of a word. The same questions are asked several times at every temperature, and each
reply is compared with the known answer.

![Four line charts for two models: the smaller one gives fewer right answers already at 0.7, the larger one only in long replies at 1.5](figure.png)

## What came out

Qwen2.5 0.5B, ten replies to 60 voice commands (a one-word answer) and 40 word problems (a worked solution):

| Temperature | One word: same | right | not clear | Solution: same | right | not clear | Different words |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 100% | 65% | 10% | 99% | 55% | 12% | 32 |
| 0.3 | 85% | 60% | 12% | 47% | 52% | 9% | 61 |
| 0.7 | 71% | 56% | 15% | 33% | 42% | 7% | 71 |
| 1 | 57% | 53% | 17% | 21% | 34% | 16% | 82 |
| 1.5 | 24% | 34% | 38% | 0% | 0% | 96% | 99 |
| 1.5, Ollama limits | 43% | 48% | 18% | 10% | 21% | 22% | 79 |

"Same" is the chance that two replies to one question give the same answer. The last column concerns eight open questions, such as a slogan for a
cafe: how many of 100 words drawn from all replies are different.

Compared with temperature 0, the 0.7 from the coursework loses 10 points on commands (95% interval 3 to 16) and 13 points on problems
(1 to 26).

![Five grids of coloured squares, one square for a reply: rows are solid at temperature 0 and mixed at higher ones](replies.png)

- At 1.5 the long replies fall apart into random pieces of words. Every token is drawn separately, so one odd token spoils the rest of a
  solution, while a one-word answer has only a few places to go wrong.
- Ollama limits the choice to 40 tokens and 90% of the probability, unless told otherwise. With the same temperature of 1.5 this gives
  usable replies again. A temperature without the other settings does not describe an experiment.

## Does it depend on the model?

Yes. The same questions were asked four times at every temperature on Qwen2.5 1.5B:

| Temperature | One word: same | right | not clear | Solution: same | right | not clear | Different words |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 | 100% | 95% | 0% | 100% | 60% | 5% | 37 |
| 0.3 | 99% | 95% | 0% | 58% | 61% | 3% | 65 |
| 0.7 | 96% | 96% | 0% | 50% | 60% | 4% | 70 |
| 1 | 95% | 97% | 0% | 38% | 54% | 3% | 79 |
| 1.5 | 92% | 94% | 2% | 0% | 3% | 87% | 98 |

Going from 0 to 0.7 costs this model nothing that can be measured: both differences are within noise. Commands stay within noise even at 1.5.
The long solutions fall apart there as in the smaller model, which costs 57 points (95% interval 42 to 71).

So the everyday temperature of 0.7 costs right answers only in the smaller model, and 1.5 spoils long replies in both.

## Is temperature 0 always the same?

Only when everything else is the same too. One hundred word problems were asked at temperature 0 in four ways:

| Compared with the first run | Same text | Same answer | Right |
|---|---:|---:|---:|
| asked again in the same way | 100 | 100 | 50 |
| one question at a time instead of 80 at once | 86 | 92 | 49 |
| on the processor instead of the graphics card | 85 | 96 | 50 |

The model always takes the token with the highest score. Another batch or another chip rounds the scores differently, two nearly equal tokens
change places, and the rest of the reply goes another way. The number of right answers hardly moves.

## Mistakes in the first version

- One reply was read at each temperature: 0, 0.7 and 1.5. A single reply cannot show how much replies differ from each other.
- The report said that 0.0 forces deterministic behaviour. The script never asked twice.

## How it was checked

The first token of a reply can be computed exactly. The model gives a score to every token, and the chance that two draws agree is the sum of
squared probabilities. For 28 questions and four temperatures this was compared with 200 drawn tokens. The average difference is
0.004 and the largest 0.08.

## Code

[`src/promptlab/collect.py`](../../src/promptlab/collect.py) asks and saves, [`src/promptlab/stats.py`](../../src/promptlab/stats.py) counts
agreement and intervals. `python labs/01_temperature/run.py` draws both figures from the saved replies, `animation.py` the GIF for the main page.
