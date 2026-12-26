# Lab 10: a study assistant that knows your notes

An assistant should answer from the notes of a course, say when the notes hold no answer, and remember what the student has said. The notes here
describe a weather station that does not exist, so a right answer cannot come from the training of the model.

![Two charts. Left: with a search the models answer questions in the words of the notes, and lose most of them when the question uses other words. Right: Llama forgets a fact when it leaves the last four messages, and a pinned note keeps it](figure.png)

## Answers from the notes

The notes have ten pages and 1,830 words. 40 questions have an answer in them, 20 have none. A search program cuts the notes into fragments and
sends the three best with the question. Every question was asked 2 times.

| What the model gets | Llama 3.1 8B | Gemma 3 1B | Tokens sent |
|---|---:|---:|---:|
| no notes | 1% | 0% | 63 |
| three fragments, question in the words of the notes | 100% | 80% | 368 |
| three fragments, question in other words | 39% | 16% | 336 |
| the same, but the model first adds eight search words | 50% | 25% | 357 |
| all notes, question in the words of the notes | 100% | 75% | 2,307 |
| all notes, question in other words | 85% | 34% | 2,307 |

- The search compares words. "How high is the mast?" finds its fragment, "How tall is the pole that carries the instruments?" does not. With
  questions in other words the right fragment is among the three in 40% of cases.
- When the fragment is found, Llama is right in 97% of replies. When it is not, Llama mostly says that the answer is not in the notes (94%). For
  Llama the weak part is therefore the search. Gemma is right in only 41% of replies with the right fragment in the request.
- Search words added by Llama find 14 points more fragments (1 to 26). The gain in right answers, 11 points, is within noise (-1 to 23). Gemma
  gains 9 points in right answers (1 to 18), but reaches only 25%.
- Ten pages still fit into one request. Sending all of them gives Llama 46 points more (30 to 61) on questions in other words, for about seven
  times as many tokens. Gemma gains 18 points (1 to 33) and then makes up 55% of its answers.

## When there is no answer

| What the model gets | Llama: admits it | Llama: makes up an answer | Gemma: admits it | Gemma: makes up an answer |
|---|---:|---:|---:|---:|
| no notes | 83% | 18% | 85% | 15% |
| three fragments | 98% | 3% | 75% | 25% |
| all notes | 100% | 0% | 20% | 80% |

The models were told to reply "Not in the notes." when there is no answer. Llama does so almost always when it has notes. Gemma follows this with
short requests, but with all ten pages it makes up 80% of the answers. For the small model a longer request is therefore not safer.

## Cutting the notes

No model takes part in this table. It shows how often a fragment with the answer is among the first three, for questions in other words:

| Words in a fragment | Whole words compared | Groups of four letters compared |
|---|---:|---:|
| 40 | 40% | 40% |
| 80 | 40% | 50% |
| 160 | 55% | 68% |

Larger fragments find more, but three of them are already a large part of these short notes. Comparing groups of letters joins forms such as
"station" and "stations". The application uses 80 words and whole words. This was chosen before the table was made, and with 40 questions the
best of six settings would look better than it is.

## Memory

A model remembers nothing between requests. The application sends the earlier messages again, and it can send all of them or only the last few.
12 facts such as "My statistics exam is on 14 February" were told at the start, then up to eight exchanges about something else followed, and
then came a question about the fact.

- With the last four messages Llama knows the fact after one other exchange, and after two or more it never does. It then says that it was not
  told in 83% of replies and makes something up in 17%.
- A pinned note, sent with every question, brings the fact back in all replies. After eight exchanges such a request has 154 tokens, the whole
  conversation 384.
- Gemma fails in another way. It mostly replies "You have not told me", even when the fact stands right before the question: it is right in 8% of
  replies then, and in 17% after eight exchanges with a pinned note. Both models had the rule to admit a gap. Whether Gemma would remember more
  without it was not tested.

## Waiting for a reply

20 replies of about 84 tokens were shown piece by piece. The first words came after 1.44 s and the whole reply after 7.4 s (medians, Llama 3.1 8B
in memory, Apple M5). Showing a reply in pieces does not make it faster, but the reader begins to read earlier.

## The application

![A question about the notes, the reply appears word by word, the fragments it comes from are opened, and a question without an answer in the notes is refused](app.gif)

The page answers from the example notes or from your own `.md` and `.txt` files, shows the fragments and the number of tokens, and lets you
choose how many messages are remembered, what is pinned, and whether the model adds search words. A conversation can be saved. The replies above
were collected at temperature 0.7, the page asks at 0.2. It needs [Ollama](https://ollama.com) with `llama3.1`.

## How it was checked

- An answer is right when it names the value from the notes as a separate number or word: 5 is not found in 15 or 5.2. "Not in the notes" and
  similar sentences count as an admission.
- A test checks that every answer stands in its note, and that nothing in the talk between a fact and its question gives the fact away.
- The questions in other words were written to avoid the words of the notes. Real questions probably lie somewhere between the two kinds.
- Every question counts once with the average of its replies, and the 95% intervals come from drawing questions.

## Code

```bash
python labs/10_study_assistant/run.py           # counts everything from the saved replies
python labs/10_study_assistant/time_stream.py   # measures the waiting time, needs Ollama
streamlit run labs/10_study_assistant/app.py
```

The search is in [`src/promptlab/notes.py`](../../src/promptlab/notes.py), the memory and the stream in
[`src/promptlab/chat.py`](../../src/promptlab/chat.py).
