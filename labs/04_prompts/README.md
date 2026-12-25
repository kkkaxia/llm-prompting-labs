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

- Steps help with word problems by 33 points (95% interval 28 to 38).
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

Steps help the larger model with word problems too, by 45 points (36 to 54). For commands the conclusion does not carry over. Asked directly,
the larger model is already right in 95% and 86% of replies, and no other way helps it:

- In English the other ways are 3 to 5 points lower. All three intervals end within one point of zero, the clearest one is for steps: 1.0 to 9.0
  points lower.
- In Polish examples and steps together are 9 points lower (0.0 to 16.5). The other two differences are within noise.

A difference whose interval ends within one point of zero is called "on the edge" here, because another set of questions could move it to either
side. The larger model may lose a little with the longer prompts, but this is not settled. A prompt that works for one model has to be measured
again on another.

## How a way is chosen

The best way is picked on other questions (60 problems and 96 commands in each language), and only its result on the test questions counts.
Steps were chosen for word problems, examples and steps for both sets of commands. On the test questions the chosen way is ahead of the
second best by 5.5 points on word problems (1.0 to 9.8) and 4.3 on Polish commands (0.5 to 8.2), both on the edge. On English commands the lead of
0.2 points is within noise. The choice between the two best ways is therefore not settled.

## What it costs

The replies come from small local models. If the same tokens were billed like gpt-oss-120b on Groq (24 December 2026):

- With steps, a word problem costs the smaller model four times as much as asked directly: 0.21 USD instead of 0.05 for a thousand. But a
  thousand right answers cost less, 0.54 USD instead of 0.83. For the larger model both ways cost about the same, 0.29 and 0.27.
- Eight examples make a message with a command eight times as long. A thousand English commands cost the smaller model 0.20 USD instead of
  0.03.

## How it was checked

- Half of the test questions were asked again on the processor with other random numbers. Steps raise word problems from 7% to 41%, which is
  34 points (95% interval 25 to 42). On English commands the gain is 9 points (-0.3 to 18.0), on the edge of noise, against 15 points (9 to 21) on
  all questions.
- An interval is made by drawing the questions again with repetition, each with the average of its replies. On made-up answers with a known
  difference such intervals contain the truth about 95 times in 100, which `tests/test_stats.py` repeats for the numbers of questions used here.
- There are many comparisons on these pages. When there is no difference at all, one in twenty still falls outside zero by chance.
- A reply is read by a rule: the last `\boxed{}` or the line after the last "Answer:". A category must be on the list, and "recipes" does not
  pass for "cooking". A reply that cannot be read is counted as "no clear answer" and is not right.
- With a looser rule, which takes the last number in a reply for the answer to a word problem, the gain from steps stays at 33 points.
- The labels were checked before use, see [`data/README.md`](../../data/README.md).

## Code

[`src/promptlab/prompts.py`](../../src/promptlab/prompts.py) builds the prompts, [`src/promptlab/tasks.py`](../../src/promptlab/tasks.py) reads
and grades replies. `python labs/04_prompts/run.py` counts everything from the saved replies.
