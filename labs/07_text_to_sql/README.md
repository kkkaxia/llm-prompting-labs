# Lab 7: from a question to SQL

A model gets the structure of a database and a question, writes a query, and the program runs it. When the database refuses the query, its
message can be sent back to the model. The lab measures how often the first query is right and what that message is worth.

![Left: one repair raises the share of right queries of Llama more than of Qwen, and the share of wrong ones that run grows too. Right: only for Llama the message repairs more queries than a new start](figure.png)

## What came out

48 questions about a made-up library of tools, five queries for each, at temperature 0.7. The library has four tables, 30 tools and 160 loans.

| Model | Right | Runs, but wrong | Refused by the database |
|---|---:|---:|---:|
| Qwen2.5 Coder 1.5B | 56% | 22% | 23% |
| Llama 3.1 8B | 66% | 12% | 23% |

- **Dates are the hard part.** Right queries by kind of question: one table 81% and 85%, several tables 56% and 71%, dates 30% and 41% (Qwen and
  Llama). Both write `DATEDIFF` or `YEAR` from other databases, which SQLite does not have, although the prompt says that this is SQLite.
- **A query that runs is not yet right.** 22% and 12% of all queries give a result without any warning, and the result is wrong. No message from
  the database can help there. Asked for the median price of a tool, Qwen writes `AVG(price)` and gets 467.88 instead of 455.50.
- **The message helps the larger model.** Llama repairs 37% of refused queries when it sees what the database said, and 22% when it is simply
  asked again. For Qwen the message is not better than a new start.

## What the message repairs

Every refused query got three new attempts in each of three ways:

| After a refusal | Qwen2.5 Coder: right | same query again | Llama 3.1: right | same query again |
|---|---:|---:|---:|---:|
| the question is asked again from the beginning | 22% | 5% | 22% | 4% |
| the model sees its query and hears that it failed | 4% | 58% | 22% | 6% |
| it also sees the message of the database | 13% | 38% | 37% | 3% |

The first row is the one to compare with, because a new query may be right by luck. For Llama the message adds 15 points to it (95% interval 2 to
28). For Qwen the difference of 9 points in favour of a new start is within noise. The small model holds on to its first query: told that it
failed, it sends the same one back in 58% of cases.

A repair can also hide a mistake. 31% of the queries that Llama wrote after a message run without an error and give a wrong result, more than
after a new start (14%). Over all 48 questions one repair with the message raises Llama from 66% to 74% right queries and Qwen from 56% to 59%.

## The result in words

The last step was measured alone: the model got the question with the right value and had to say it in one sentence. The value is in 95% of
replies of Qwen and 97% of Llama. The mistakes are of two kinds: another number ("7 loans" for 37, "1743" for the year 2023) and a name cut short
("the Ladder" for Ladder 4). An application should therefore show the number from the database next to the sentence.

## How it was checked

- Every question has a query written by hand, and a test finds all 48 answers a second time in Python, without SQL.
- A query counts as right only when it gives the right rows in three databases with the same tables and different rows. 3 queries of Qwen were
  right in the first database only.
- The order of rows and columns does not matter, and a column more than asked is accepted (2 and 6 queries). A row more or less is an error.
- New versions of SQLite have a function `median` and old ones do not. The program adds it, so a query is graded in the same way on every
  computer.
- The queries come from a model, so the connection can only read, and a query that does not end is stopped. `tests/test_sql.py` tries to delete,
  change and loop.
- A question counts once in the intervals, with the average of its queries. Refused queries come from only 23 and 16 questions, so the intervals
  for repairs are wide.

## Code

[`src/promptlab/toolshare.py`](../../src/promptlab/toolshare.py) generates the database and holds the questions, [`src/promptlab/sql.py`](../../src/promptlab/sql.py) runs and
grades queries. `python labs/07_text_to_sql/run.py` counts everything from the saved replies.
