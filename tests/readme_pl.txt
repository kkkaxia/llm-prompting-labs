mały model poprawnie rozwiązuje {steps} zadań tekstowych zamiast {direct}
Rozwiązane zadania tekstowe przy temperaturze 0, 0,7 i 1,5: Qwen 1.5B {big0}, {big07} i {big15}, Qwen 0.5B {right0}, {right07} i {right15}
utrzymuje swoje {big07}, różnica mieści się w szumie, a przy 1,5 spada do {big15}
{big_word_cold} przy 0 i {big_word_hot} przy 1,5, też w granicach szumu
zadania tekstowe {bielik_problems} i {qwen_problems}, angielskie polecenia {bielik_en} i {qwen_en}, zachowane 3-4 zdania {bielik_kept} i {qwen_kept}
Bielik rozwiązuje więcej zadań tekstowych, {bielik_problems} do {qwen_problems}, a Qwen sortuje więcej angielskich poleceń, {qwen_en} do {bielik_en}
GPT-2 {gpt2}, gpt-oss {oss}, Bielik v3 {bielik}
zajmują w gpt-oss {oss} raza więcej tokenów, a w Bieliku, którego tokenizer powstał dla polskiego, tylko {bielik}
Qwen 1.5B {big_direct} i {big_steps}, Qwen 0.5B {direct} i {steps}
We wszystkich {problems} zadaniach zgadza się {same0}, {same07} i {same15} par odpowiedzi, a dobrych jest {right0}, {right07} i {right15}
ta sama temperatura daje {cut} dobrych odpowiedzi zamiast zera
porównano na {asked} zadaniach tekstowych i na {asked} poleceniach głosowych w każdym języku (dla większego modelu na {big_asked})
Kroki podnoszą wynik mniejszego modelu z {direct} do {steps}, a większego z {big_direct} do {big_steps}.
z {en} do {en_examples} po angielsku i z {pl} do {pl_examples} po polsku. Większy bez przykładów ma {big_en} i {big_pl}
dobra odpowiedź wychodzi taniej: {bill_steps} USD za tysiąc zamiast {bill_direct}
dziesięć odpowiedzi na {all_questions} pytań
inaczej zmienia się {moved_low} lub {moved_high} tekstów ze 100
{loading} s z {cold_reply} s
stosunek {requests} zamiast {texts} dla tej samej pary zdań | liczony sam tekst, {pairs} par
