a small model solves {4:results/qwen-0.5b/problems/steps/right/value|%} of word problems instead of {4:results/qwen-0.5b/problems/direct/right/value|%}
Voice commands sorted right at temperatures 0, 0.7 and 1.5: Qwen 1.5B {1:results/qwen-1.5b/commands en/0/right/value|%}, {1:results/qwen-1.5b/commands en/0.7/right/value|%} and {1:results/qwen-1.5b/commands en/1.5/right/value|%}, Qwen 0.5B {1:results/qwen-0.5b/commands en/0/right/value|%}, {1:results/qwen-0.5b/commands en/0.7/right/value|%} and {1:results/qwen-0.5b/commands en/1.5/right/value|%}
Temperature 0.7 costs the smaller model {1:results/qwen-0.5b/commands en/0.7 against 0/value|p} points in sorting commands
word problems {2:accuracy/bielik-1.5b/problems/value|%} and {2:accuracy/qwen-1.5b/problems/value|%}, English commands {2:accuracy/bielik-1.5b/commands en/value|%} and {2:accuracy/qwen-1.5b/commands en/value|%}, 3-4 sentences in Polish {2:3-4 sentences/bielik-1.5b/pl/value|%} and {2:3-4 sentences/qwen-1.5b/pl/value|%}
Bielik solves more word problems, {2:accuracy/bielik-1.5b/problems/value|%} against {2:accuracy/qwen-1.5b/problems/value|%}, and Qwen sorts more English commands, {2:accuracy/qwen-1.5b/commands en/value|%} against {2:accuracy/bielik-1.5b/commands en/value|%}
GPT-2 {3:ratio/GPT-2/news/value|f2}, gpt-oss {3:ratio/gpt-oss/news/value|f2}, Bielik v3 {3:ratio/Bielik v3/news/value|f2}
needs {3:ratio/gpt-oss/news/value|f2} times as many tokens in gpt-oss, and only {3:ratio/Bielik v3/news/value|f2} in Bielik
Qwen 1.5B {4:results/qwen-1.5b/problems/direct/right/value|%} and {4:results/qwen-1.5b/problems/steps/right/value|%}, Qwen 0.5B {4:results/qwen-0.5b/problems/direct/right/value|%} and {4:results/qwen-0.5b/problems/steps/right/value|%}
On all {1:questions/problems|f} problems the replies agree in {1:results/qwen-0.5b/problems/0/same answer|%}, {1:results/qwen-0.5b/problems/0.7/same answer|%} and {1:results/qwen-0.5b/problems/1.5/same answer|%} of pairs, and {1:results/qwen-0.5b/problems/0/right/value|%}, {1:results/qwen-0.5b/problems/0.7/right/value|%} and {1:results/qwen-0.5b/problems/1.5/right/value|%} of them are right
the same temperature gives {1:results/qwen-0.5b/problems/1.5, Ollama limits/right/value|%} of right answers instead of none
going from 0 to 0.7 costs the smaller Qwen {1:change of the smaller model minus change of the larger one/commands en/0.7 against 0/value|p} points more than the larger one (95% interval {1:change of the smaller model minus change of the larger one/commands en/0.7 against 0|ci})
the gap between the two, {1:change of the smaller model minus change of the larger one/problems/0.7 against 0/value|p} points, is within noise
the larger one falls there as well, from {1:results/qwen-1.5b/problems/0/right/value|%} to {1:results/qwen-1.5b/problems/1.5/right/value|%}
compared on {4:questions of each kind/qwen-0.5b|f} word problems and {4:questions of each kind/qwen-0.5b|f} voice commands in each language ({4:questions of each kind/qwen-1.5b|f} for the larger model)
Steps raise the smaller model from {4:results/qwen-0.5b/problems/direct/right/value|%} to {4:results/qwen-0.5b/problems/steps/right/value|%} and the larger one from {4:results/qwen-1.5b/problems/direct/right/value|%} to {4:results/qwen-1.5b/problems/steps/right/value|%}.
from {4:results/qwen-0.5b/commands en/direct/right/value|%} to {4:results/qwen-0.5b/commands en/examples/right/value|%} in English and from {4:results/qwen-0.5b/commands pl/direct/right/value|%} to {4:results/qwen-0.5b/commands pl/examples/right/value|%} in Polish. The larger model gets {4:results/qwen-1.5b/commands en/direct/right/value|%} and {4:results/qwen-1.5b/commands pl/direct/right/value|%}
between {4:results/qwen-1.5b/commands pl/examples and steps/against direct/value|p} points lower and {4:results/qwen-1.5b/commands pl/steps/against direct/value|p} point higher
a right answer costs less: {4:results/qwen-0.5b/problems/steps/USD for 1000 right answers|f2} USD for a thousand instead of {4:results/qwen-0.5b/problems/direct/USD for 1000 right answers|f2}
ten replies to {1:all questions|f} questions
otherwise {1:temperature 0/asked one by one/changed text|f} or {1:temperature 0/on the processor/changed text|f} texts of {1:temperature 0/problems|f} change
{2:llama3.1 through Ollama/of that loading|f1} s of {2:llama3.1 through Ollama/seconds, model not loaded|f1} s
ratio {3:coursework pair/ratio of requests|f2} instead of {3:coursework pair/ratio of texts|f2} for the same pair of sentences
texts counted alone, {3:pairs/news|f} pairs
collects {plan:prompts|n} replies
