a small model solves {steps} of word problems instead of {direct}
Word problems solved at temperatures 0, 0.7 and 1.5: Qwen 1.5B {big0}, {big07} and {big15}, Qwen 0.5B {right0}, {right07} and {right15}
keeps its {big07} at temperature 0.7, a difference within noise, and drops to {big15} at 1.5
{big_word_cold} at 0 and {big_word_hot} at 1.5, also within noise
word problems {bielik_problems} and {qwen_problems}, English commands {bielik_en} and {qwen_en}, 3-4 sentences kept {bielik_kept} and {qwen_kept}
Bielik solves more word problems, {bielik_problems} to {qwen_problems}, and Qwen sorts more English commands, {qwen_en} to {bielik_en}
GPT-2 {gpt2}, gpt-oss {oss}, Bielik v3 {bielik}
needs {oss} times as many tokens in gpt-oss, and only {bielik} in Bielik
Qwen 1.5B {big_direct} and {big_steps}, Qwen 0.5B {direct} and {steps}
On all {problems} problems the replies agree in {same0}, {same07} and {same15} of pairs, and {right0}, {right07} and {right15} of them are right
the same temperature gives {cut} of right answers instead of none
compared on {asked} word problems and {asked} voice commands in each language ({big_asked} for the larger model)
Steps raise the smaller model from {direct} to {steps} and the larger one from {big_direct} to {big_steps}.
from {en} to {en_examples} in English and from {pl} to {pl_examples} in Polish. The larger model gets {big_en} and {big_pl}
a right answer costs less: {bill_steps} USD for a thousand instead of {bill_direct}
ten replies to {all_questions} questions
otherwise {moved_low} or {moved_high} texts of 100 change
{loading} s of {cold_reply} s
ratio {requests} instead of {texts} for the same pair of sentences | texts counted alone, {pairs} pairs
