# Lab 11: a code assistant and its tests

An assistant writes a function that looks right. This lab measures how often it is right, whether a second try helps, whether a model notices a
mistake in code, and what it loses when it sees only a part of a file.

![Three charts. A second try repairs a quarter of failed functions or fewer, a mistake is reported about as often in right code as in wrong code, and the value of a call is found only with the whole file](figure.png)

## Writing functions

24 small tasks, such as joining overlapping intervals or splitting a line of a CSV file, come with 175 tests. Three tests of every task may be
shown to the model, the others stay hidden. Llama 3.1 8B wrote every function 3 times.

- 28% of the 72 functions pass all tests (95% interval 14 to 43).
- 29 functions pass the three shown tests, and 9 of these fail a hidden one. A few examples are not enough to trust a function.
- 4 tasks come out right each time: merging intervals, the median, the smallest number of coins and names of spreadsheet columns. 13 tasks were
  never solved. In one of them two lists are compared, and the rule "repeats count" was ignored in all three tries.

## A second try

43 functions failed a shown test. Each was tried once more in three ways:

| Second try | Repaired | 95% interval |
|---|---:|---:|
| the failed tests with their results are sent back | 25% | 10 to 45 |
| the model is only told that the function fails | 12% | 0 to 27 |
| the same task is asked again from the beginning | 19% | 5 to 37 |

The last row is the one to compare with, because a function may also get better by luck. Test results repair 6 points more than asking anew,
which is within noise (-14 to 28). With one repair the share of right functions goes from 28% to 38%. One kind of mistake was corrected every
time: brackets between quotes, where the failed test shows exactly what was forgotten.

## Finding a mistake by reading

Every task has a right solution and one with a planted mistake that fails a test. Each was shown with its description and the question whether
they agree.

| Model | Mistakes found | False alarms on right code |
|---|---:|---:|
| Llama 3.1 8B | 39% | 32% |
| Gemma 3 1B | 0% | 0% |

Llama reports a mistake almost as often where there is none: the difference of 7 points is within noise (-11 to 25). Gemma calls all code
correct. A review by these models says nothing about the code, a test does.

## A function without its file

12 short files have a function that uses a constant or another function from the same file. The question is what one call returns, and "unknown"
is an allowed answer.

| What the model sees | Llama: right | Llama: unknown | Llama: wrong | Gemma: right | Gemma: unknown | Gemma: wrong |
|---|---:|---:|---:|---:|---:|---:|
| the function alone | 3% | 67% | 31% | 0% | 6% | 94% |
| the whole file | 39% | 0% | 61% | 3% | 0% | 97% |

With the function alone the honest reply is "unknown", and Llama gives it in 67% of replies. Otherwise it makes up the missing part. With the
whole file it can work the value out, but it is right in only 39% of replies (17 to 61). A value that matters should come from running the code.

## The application

![The application writes a function that ignores brackets between quotes, a test fails, its result goes back to the model twice, and the third version passes](app.gif)

In this recording one repair was not enough: the second version fails the same test, the third passes.

The page has two parts. The first writes a function, shows it, runs the tests from the table after you confirm that you have read it, and sends
the failed ones back to the model. The second talks about a pasted fragment or a whole file. It needs [Ollama](https://ollama.com) with
`llama3.1`.

## Is it safe to run code from a model?

Before a run, [`src/promptlab/sandbox.py`](../../src/promptlab/sandbox.py) reads the code and refuses modules such as `os`, also when
another module leads to them, calls such as `open` and `eval`, and a program without the asked function. Then the code runs in a separate
process, in an empty folder, with at most 5 seconds of processor time. This stops accidents such as an endless loop. It does not stop
somebody who writes harmful code on purpose, so the page asks to read the code first. All functions saved here were read before they were
run.

## How it was checked

- The right solutions pass all tests and the planted mistakes fail at least one, which `tests/test_coding.py` repeats.
- A test runs all saved functions again and compares the failed tests with [`outcomes.json`](outcomes.json).
- Every task counts once with the average of its functions, so three tries of one task are not three tasks. With 24 tasks and 12 files the
  intervals are wide.
- Gemma wrote no functions here, it only read them.

## Code

```bash
python labs/11_code_assistant/run.py      # counts everything from the saved replies, runs no code of a model
python labs/11_code_assistant/check.py    # runs the saved functions again
streamlit run labs/11_code_assistant/app.py
```
