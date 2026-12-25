mały model poprawnie rozwiązuje {4:results/qwen-0.5b/problems/steps/right/value|%} zadań tekstowych zamiast {4:results/qwen-0.5b/problems/direct/right/value|%}
Dobrze posortowane polecenia głosowe przy temperaturze 0, 0,7 i 1,5: Qwen 1.5B {1:results/qwen-1.5b/commands en/0/right/value|%}, {1:results/qwen-1.5b/commands en/0.7/right/value|%} i {1:results/qwen-1.5b/commands en/1.5/right/value|%}, Qwen 0.5B {1:results/qwen-0.5b/commands en/0/right/value|%}, {1:results/qwen-0.5b/commands en/0.7/right/value|%} i {1:results/qwen-0.5b/commands en/1.5/right/value|%}
mniejszy model sortuje polecenia o {1:results/qwen-0.5b/commands en/0.7 against 0/value|p} punktów gorzej
zadania tekstowe {2:accuracy/bielik-1.5b/problems/value|%} i {2:accuracy/qwen-1.5b/problems/value|%}, angielskie polecenia {2:accuracy/bielik-1.5b/commands en/value|%} i {2:accuracy/qwen-1.5b/commands en/value|%}, 3-4 zdania po polsku {2:3-4 sentences/bielik-1.5b/pl/value|%} i {2:3-4 sentences/qwen-1.5b/pl/value|%}
Bielik rozwiązuje więcej zadań tekstowych, {2:accuracy/bielik-1.5b/problems/value|%} wobec {2:accuracy/qwen-1.5b/problems/value|%}, a Qwen poprawnie sortuje więcej angielskich poleceń, {2:accuracy/qwen-1.5b/commands en/value|%} wobec {2:accuracy/bielik-1.5b/commands en/value|%}
GPT-2 {3:ratio/GPT-2/news/value|f2}, gpt-oss {3:ratio/gpt-oss/news/value|f2}, Bielik v3 {3:ratio/Bielik v3/news/value|f2}
zajmują w gpt-oss {3:ratio/gpt-oss/news/value|f2} raza więcej tokenów, a w Bieliku, którego tokenizer powstał dla polskiego, tylko {3:ratio/Bielik v3/news/value|f2}
Qwen 1.5B {4:results/qwen-1.5b/problems/direct/right/value|%} i {4:results/qwen-1.5b/problems/steps/right/value|%}, Qwen 0.5B {4:results/qwen-0.5b/problems/direct/right/value|%} i {4:results/qwen-0.5b/problems/steps/right/value|%}
We wszystkich {1:questions/problems|f} zadaniach zgadza się {1:results/qwen-0.5b/problems/0/same answer|%}, {1:results/qwen-0.5b/problems/0.7/same answer|%} i {1:results/qwen-0.5b/problems/1.5/same answer|%} par odpowiedzi, a dobrych jest {1:results/qwen-0.5b/problems/0/right/value|%}, {1:results/qwen-0.5b/problems/0.7/right/value|%} i {1:results/qwen-0.5b/problems/1.5/right/value|%}
ta sama temperatura daje {1:results/qwen-0.5b/problems/1.5, Ollama limits/right/value|%} dobrych odpowiedzi zamiast zera
kosztuje mniejszego Qwena o {1:change of the smaller model minus change of the larger one/commands en/0.7 against 0/value|p} punktów więcej niż większego (95-procentowy przedział od {1:change of the smaller model minus change of the larger one/commands en/0.7 against 0|ci})
różnica między nimi, {1:change of the smaller model minus change of the larger one/problems/0.7 against 0/value|p} punktów, mieści się w szumie
spada tam także większy, z {1:results/qwen-1.5b/problems/0/right/value|%} do {1:results/qwen-1.5b/problems/1.5/right/value|%}
porównano na {4:questions of each kind/qwen-0.5b|f} zadaniach tekstowych i na {4:questions of each kind/qwen-0.5b|f} poleceniach głosowych w każdym języku (dla większego modelu na {4:questions of each kind/qwen-1.5b|f})
Kroki podnoszą wynik mniejszego modelu z {4:results/qwen-0.5b/problems/direct/right/value|%} do {4:results/qwen-0.5b/problems/steps/right/value|%}, a większego z {4:results/qwen-1.5b/problems/direct/right/value|%} do {4:results/qwen-1.5b/problems/steps/right/value|%}.
z {4:results/qwen-0.5b/commands en/direct/right/value|%} do {4:results/qwen-0.5b/commands en/examples/right/value|%} po angielsku i z {4:results/qwen-0.5b/commands pl/direct/right/value|%} do {4:results/qwen-0.5b/commands pl/examples/right/value|%} po polsku. Większy zapytany wprost ma {4:results/qwen-1.5b/commands en/direct/right/value|%} i {4:results/qwen-1.5b/commands pl/direct/right/value|%}
wyniki są od {4:results/qwen-1.5b/commands pl/examples and steps/against direct/value|p} punktów niższe do {4:results/qwen-1.5b/commands pl/steps/against direct/value|p} punktu wyższe
dobra odpowiedź wychodzi taniej: {4:results/qwen-0.5b/problems/steps/USD for 1000 right answers|f2} USD za tysiąc zamiast {4:results/qwen-0.5b/problems/direct/USD for 1000 right answers|f2}
odpowiedzi na {1:all questions|f} pytań
inaczej zmienia się {1:temperature 0/asked one by one/changed text|f} lub {1:temperature 0/on the processor/changed text|f} tekstów ze {1:temperature 0/problems|f}
{2:llama3.1 through Ollama/of that loading|f1} s z {2:llama3.1 through Ollama/seconds, model not loaded|f1} s
stosunek {3:coursework pair/ratio of requests|f2} zamiast {3:coursework pair/ratio of texts|f2} dla tej samej pary zdań
liczony sam tekst, {3:pairs/news|f} par
zbiera {plan:prompts|n} odpowiedzi
