# Saved replies

Every line of a `.jsonl` file is one reply: the number of the question, the repeat, the settings, the text, tokens in and out, and whether the reply ended before
the limit. The `.about.json` file next to it names the weights, their version and the programs. The labs count everything from these files.

| Folder | What was asked | Models |
|---|---|---|
| `temperature`, `temperature_short` | lab 1: the same questions at five temperatures, ten and four repeats | Qwen2.5 0.5B, Qwen2.5 1.5B |
| `greedy`, `twice`, `alone`, `cpu` | lab 1: one hundred word problems at temperature 0 in four ways | Qwen2.5 0.5B |
| `first_tokens` | lab 1: two hundred drawn first tokens for a question | Qwen2.5 0.5B |
| `prompts`, `prompts_short` | labs 2 and 4: four ways of asking | Qwen2.5 0.5B, Qwen2.5 1.5B |
| `others` | lab 2: the same questions for the other models | Bielik v3 1.5B, Llama 3.1 8B |
| `explain` | lab 2: explanations in 3-4 sentences | Qwen2.5 0.5B, Qwen2.5 1.5B, Bielik v3 1.5B, Llama 3.1 8B |
| `timing` | lab 2: loading time | Llama 3.1 8B |
| `again` | lab 4: the main comparison once more, on the processor | Qwen2.5 0.5B |
| `05_first`, `05_limits`, `05_seed` | lab 5: first tokens under top-k and top-p, word problems with these limits, the same seed five times | Qwen2.5 1.5B |
| `05_thinking`, `05_json` | lab 5: hidden reasoning, a form asked for in three ways | Qwen3 1.7B; Qwen2.5 0.5B, Qwen2.5 1.5B |
| `06_votes`, `06_traps` | lab 6: fifteen replies to word problems, Polish commands and trap problems | Qwen2.5 1.5B, traps also Llama 3.1 8B |
| `07_sql`, `07_repair`, `07_words` | lab 7: queries, second tries after an error, results said in a sentence | Qwen2.5 Coder 1.5B, Llama 3.1 8B |
| `08_drawings`, `08_slides`, `08_repairs` | lab 8: twelve drawings in three styles, slides from ten texts, second tries for bad slides | Llama 3.1 8B, Gemma 3 1B |
| `09_programs`, `09_tried`, `09_test` | lab 9: prompts from the searches, all of them asked again, the comparison | Qwen2.5 0.5B |
| `10_questions`, `10_words`, `10_widened`, `10_memory` | lab 10: sixty questions about the notes, added search words, answers with them, facts from a conversation | Llama 3.1 8B, Gemma 3 1B |
| `10_stream` | lab 10: twenty replies shown in pieces, with times | Llama 3.1 8B |
| `11_write`, `11_second` | lab 11: functions for 24 tasks and three kinds of a second try | Llama 3.1 8B |
| `11_review`, `11_files` | lab 11: is this code right, and what does this call return | Llama 3.1 8B, Gemma 3 1B |
| `12_reviews`, `12_marked`, `12_orders`, `12_counts` | lab 12: records of sixty reviews, the same with the review marked as data, reviews with a hidden order, counting a list | Llama 3.1 8B, Gemma 3 1B |

The numbers at the beginning of a folder name are the number of the lab. Labs 1 to 4 ran Qwen and
Bielik with transformers and Llama in Ollama, labs 5 to 12 ran all models in Ollama 0.40.24 with 4-bit weights.

## Models

| Model | Version | Labs | Licence |
|---|---|---|---|
| [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | `7ae5576`, 16-bit; `a8b0c51577010a27`, 4-bit | 1, 2, 4; 5, 9 | Apache 2.0 |
| [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | `989aa79`, 16-bit; `65ec06548149b04c`, 4-bit | 1, 2, 4; 5, 6 | Apache 2.0 |
| [Qwen2.5 Coder 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-Coder-1.5B-Instruct) | `d7372fd828518a4d`, 4-bit | 7 | Apache 2.0 |
| [Qwen3 1.7B](https://huggingface.co/Qwen/Qwen3-1.7B) | `8f68893c685c3ddf`, 4-bit | 5 | Apache 2.0 |
| [Bielik v3 1.5B Instruct](https://huggingface.co/speakleash/Bielik-1.5B-v3.0-Instruct-GGUF) | `d3f4357`, 8-bit | 2 | Apache 2.0 |
| [Gemma 3 1B](https://huggingface.co/google/gemma-3-1b-it) | `97558784bdc91750`, 4-bit | 8, 10, 11, 12 | [Gemma Terms of Use](https://ai.google.dev/gemma/terms) |
| [Llama 3.1 8B Instruct](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) | `46e0c10c039e0191`, 4-bit | 2, 6 to 12 | [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE) |

The 4-bit versions are those of Ollama, the others come from Hugging Face.

## Whose texts are these?

The replies are output of models, not texts by a person, and they contain mistakes. At a high temperature many of
them are random pieces of words. No weights are kept here.

- Qwen2.5, Qwen2.5 Coder 1.5B, Qwen3 and Bielik v3: Apache 2.0.
- Llama 3.1: [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE), Copyright Meta Platforms,
  Inc. Built with Llama. Whoever trains a model on these replies has to begin its name with "Llama", and the
  [use policy](https://llama.meta.com/llama3_1/use-policy) applies.
- Gemma 3: [Gemma Terms of Use](https://ai.google.dev/gemma/terms) with its
  [prohibited uses](https://ai.google.dev/gemma/prohibited_use_policy). Google claims no rights to the replies.

The questions inside the replies come from GSM8K, MASSIVE and from texts written for this repository, see [`data/README.md`](../data/README.md).
