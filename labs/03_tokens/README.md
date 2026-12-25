# Lab 3: tokens and cost

A model is paid for by tokens, and the number of tokens depends on the tokenizer. The same text is counted here in Polish and in English.

![Bars with Polish tokens for one English token in five tokenizers, and a curve of the same ratio for a whole request](figure.png)

## What came out

Polish tokens for one English token, on 1012 professionally translated news sentences (FLORES-200) and 296 voice commands (MASSIVE):

| Tokenizer | News | 95% interval | Commands | 95% interval |
|---|---:|---:|---:|---:|
| GPT-2 | 2.68 | 2.65 to 2.72 | 2.45 | 2.36 to 2.53 |
| Qwen2.5 | 1.76 | 1.74 to 1.79 | 1.72 | 1.67 to 1.78 |
| gpt-oss | 1.64 | 1.62 to 1.66 | 1.57 | 1.52 to 1.62 |
| Mistral Nemo | 1.58 | 1.56 to 1.59 | 1.59 | 1.54 to 1.64 |
| Bielik v3 | 0.69 | 0.68 to 0.70 | 0.69 | 0.67 to 0.71 |

- The Polish sentences have only 6% more characters, so the difference comes from the tokenizers. Bielik v3 has one made for Polish. It
  needs fewer tokens for Polish than any other tokenizer here and more tokens for English.
- One pair of sentences says little. In the middle 90% of the news sentences the ratio for gpt-oss runs from 1.22 to 2.22.
- gpt-oss adds 67 hidden tokens to every request: a system message with the date and the reasoning level. For a voice command the whole
  Polish request is therefore only 6% longer, for a news sentence 18%, and for a text of 600 English tokens 57%.

## Mistakes in the first version

- The script compared one pair of sentences and read the counts from the API, so they included the hidden part. Its own pair has 17 and
  7 tokens (ratio 2.43), but the API counts 84 and 74 (ratio 1.14). Neither is close to 1.64, the ratio on a thousand sentences.
- The prices, 0.15 and 0.60 USD for a million tokens in and out, were marked in the script as examples. The
  [price list of Groq](https://console.groq.com/docs/models), read on 24 December 2026, gives 0.33 and 0.71 USD for the same model.
  Input costs 2.2 times as much as in the script.

## How it was checked

gpt-oss uses the same word pieces as `o200k_base` in tiktoken, a separate program. Both give the same number for all 2618 texts. The request
is built from the template published with the model. Groq was not asked, because there is no key here, and its server may add a few tokens
of its own.

## Code

[`src/promptlab/tokens.py`](../../src/promptlab/tokens.py). `python labs/03_tokens/count.py` counts everything again (it needs
`pip install -e ".[tokens]"`), `python labs/03_tokens/run.py` draws the figure from the saved `counts.csv`.
