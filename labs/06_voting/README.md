# Lab 6: does a vote of five replies help?

Self-consistency asks the same question several times and takes the answer that most replies give. The lab counts what this gains and costs, and
looks for questions where the vote makes the result worse.

![Three charts. Every dot is a question: how often one reply is right against how often a vote of five is right. Most word problems and traps lie above the diagonal, a few traps below it](figure.png)

## What came out

Fifteen replies to every question at temperature 0.7. The results are averages over every possible choice of one, five or fifteen of them.

| Model and questions | One reply | Vote of five | Vote of fifteen | One reply, temperature 0 |
|---|---:|---:|---:|---:|
| Qwen2.5 1.5B, 100 word problems | 61% | 76% | 79% | 63% |
| Qwen2.5 1.5B, 100 Polish commands | 87% | 88% | 89% | 87% |
| Qwen2.5 1.5B, 48 trap problems | 46% | 59% | 63% | 44% |
| Llama 3.1 8B, 48 trap problems | 53% | 63% | 63% | 54% |

- **A vote helps with word problems.** Five replies of Qwen are right in 76% of them instead of 61%, 15 points more (95% interval 12 to 17). Ten
  more replies add only 3 points, and this is on the edge.
- **It does little for commands.** One reply is already right in 87% of cases, and in 89% of votes all five replies agree. The gain of 1 point is
  on the edge.
- **It can repeat a mistake.** Among the traps the vote is worse than one reply for 8 problems of Qwen, and better for 33. Among the word
  problems this happens to 3 of 100.
- **A larger model falls into the same traps.** For Llama 3.1 8B the vote adds 11 points on traps (4 to 17), and makes 11 of 48 problems worse.

## When a vote repeats the mistake

If there were only one wrong answer, a vote would strengthen whatever most replies say. By the formula of Condorcet five independent replies
would then turn 60% into 68% and 30% into 16%. The grey curve in the chart is this formula.

To compare it with the replies of Qwen, the first five replies sorted the questions, and the other ten measured the vote:

| Questions | First five replies | Number of questions | One reply | Vote of five |
|---|---|---:|---:|---:|
| word problems | mostly right | 66 | 79% | 96% |
| word problems | mostly wrong | 34 | 26% | 37% |
| Polish commands | mostly right | 87 | 98% | 99% |
| Polish commands | mostly wrong | 13 | 18% | 21% |
| trap problems | mostly right | 23 | 70% | 90% |
| trap problems | mostly wrong | 25 | 25% | 29% |

Even where most replies to a word problem are wrong, the vote is better than one reply: 12 points (95% interval 6 to 18). The formula would
expect a loss. Mistakes in arithmetic differ from each other, and the right answer wins with two or three votes of five.

A trap invites one particular wrong answer. Qwen gives it in 18% of replies and Llama in 21%, and in 10 and 12 of 48 problems it wins the vote
more often than not. In the kind about brothers and sisters it wins nearly every vote of both models. More replies do not remove such a mistake,
because the replies agree on it. Where most replies to a trap are wrong, the change by a vote is within noise.

## Is agreement a sign of a right answer?

When all five replies to a word problem agree, the answer is right in 99.7% of cases, otherwise in 65%. For the traps it is 80% and 54%.
Agreement is a useful sign for a program that has to choose what a person should check, but five equal replies to a trap can all be wrong.

## Five small replies or one large

One reply of Llama 3.1 8B at the same temperature, saved in lab 2, solves 74% of the same word problems. Its difference from five votes of Qwen,
2 points, is within noise. Llama writes 121 tokens for a problem, and one reply of Qwen has 244, so the vote needs about ten times as many. Which
way is cheaper depends on the price of a token of each model.

## How it was checked

- The chance that five replies elect an answer is counted exactly, over all 3003 ways of choosing five of fifteen, and not by drawing. In a tie
  the winner is drawn, so each of the tied answers gets its share. Replies without a clear answer do not vote.
- 48 trap problems are 16 kinds with three sets of numbers. Three versions of one trap are not three independent questions, so the intervals for
  traps draw kinds, not problems.
- The traps, their right and their tempting answers are in [`src/promptlab/traps.py`](../../src/promptlab/traps.py). The kinds are known puzzles,
  so a model may remember the original with its numbers. The numbers here are different.

## Code

[`src/promptlab/voting.py`](../../src/promptlab/voting.py) counts the votes. `python labs/06_voting/run.py` counts everything from the saved replies.
