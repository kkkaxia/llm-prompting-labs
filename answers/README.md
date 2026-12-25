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
| `explain` | lab 2: explanations in 3-4 sentences | all four |
| `timing` | lab 2: loading time | Llama 3.1 8B |
| `again` | lab 4: the main comparison once more, on the processor | Qwen2.5 0.5B |

## Whose texts are these?

The replies are output of the four models, not texts by a person, and they contain mistakes. At a high temperature many of
them are random pieces of words. No weights are kept here.

- Qwen2.5 and Bielik v3: Apache 2.0.
- Llama 3.1: [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE), Copyright Meta Platforms,
  Inc. Built with Llama. Whoever trains a model on these replies has to begin its name with "Llama", and the
  [use policy](https://llama.meta.com/llama3_1/use-policy) applies.

The questions inside the replies come from GSM8K and MASSIVE, see [`data/README.md`](../data/README.md).
