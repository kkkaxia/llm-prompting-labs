# Lab 4: four ways of asking

The same question is asked directly, with worked examples, with a request for steps, and with both. Which way is best depends on the task
and on the model.

![Three charts with the share of right answers for four ways of asking: steps lift word problems, examples lift sorting of commands](figure.png)

## What came out

Right answers of Qwen2.5 0.5B on 200 test questions of each kind, three replies to each:

| Way of asking | Word problems | English commands | Polish commands |
|---|---:|---:|---:|
| direct | 6% | 55% | 36% |
| examples | 4% | 81% | 67% |
| steps | 39% | 70% | 52% |
| examples and steps | 34% | 81% | 71% |

- Steps help with word problems by 33 points (95% interval 27 to 39).
- Examples help with commands by 25 points in English (20 to 31) and 31 in Polish (25 to 37). In English, wrong categories fall from
  34% to 10% of replies, while replies without a clear category stay at 11% and 10%.
- On word problems examples of bare answers change nothing that can be measured: the difference of 2 points is within noise.

The same was repeated on Qwen2.5 1.5B, on 100 questions of each kind with two replies:

| Way of asking | Word problems | English commands | Polish commands |
|---|---:|---:|---:|
| direct | 14% | 95% | 86% |
| examples | 13% | 90% | 82% |
| steps | 58% | 90% | 86% |
| examples and steps | 55% | 92% | 77% |

Steps help the larger model with word problems too, by 45 points (34 to 55). For commands the conclusion does not carry over. Asked directly,
the larger model is already right in 95% and 86% of replies, and no other way is better: all six differences are within noise. A prompt that
works for one model has to be measured again on another.

## How a way is chosen

The best way is picked on other questions (60 problems and 96 commands in each language), and only its result on the test questions counts.
Steps were chosen for word problems, examples and steps for both sets of commands. On the test questions the chosen way is ahead of the
second best by 6, 0 and 4 points, each time within noise, so the choice between these two ways is not settled.

## What it costs

The replies come from small local models. If the same tokens were billed like gpt-oss-120b on Groq (24 December 2026):

- With steps, a word problem costs the smaller model four times as much as asked directly: 0.21 USD instead of 0.05 for a thousand. But a
  thousand right answers cost less, 0.54 USD instead of 0.83. For the larger model both ways cost about the same, 0.29 and 0.27.
- Eight examples make a message with a command eight times as long. A thousand English commands cost the smaller model 0.20 USD instead of
  0.03.

## How it was checked

- Half of the test questions were asked again on the processor with other random numbers. Steps raise word problems from 7% to 41%, which is
  34 points (95% interval 24 to 43). On English commands the gain is 9 points and within noise, against 15 on all questions.
- A reply is read by a rule: the last `\boxed{}` or the line after the last "Answer:". A category must be on the list, and "recipes" does not
  pass for "cooking". A reply that cannot be read is counted as "no clear answer" and is not right.
- With a looser rule, which takes the last number in a reply for the answer to a word problem, the gain from steps stays at 33 points.
- The labels were checked before use, see [`data/README.md`](../../data/README.md).

## Code

[`src/promptlab/prompts.py`](../../src/promptlab/prompts.py) builds the prompts, [`src/promptlab/tasks.py`](../../src/promptlab/tasks.py) reads
and grades replies. `python labs/04_prompts/run.py` counts everything from the saved replies.
