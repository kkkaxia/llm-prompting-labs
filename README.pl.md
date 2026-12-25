<a id="readme-top"></a>

<p align="right"><a href="README.md">English</a> | <b>Polski</b></p>

<img src="docs/banner.png" alt="Baner z tytułem i rzędami kolorowych kwadratów: dobre, złe i niejasne odpowiedzi modelu przy temperaturze 0,3, 0,7 i 1" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/llm-prompting-labs/ci.yml?style=for-the-badge&label=testy&color=1e2648)](https://github.com/kkkaxia/llm-prompting-labs/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-b5470f?style=for-the-badge)](LICENSE)

# Laboratoria z promptowania modeli językowych

Prompty są tu sprawdzane tak jak kod: na pytaniach ze znaną odpowiedzią, z kilkoma powtórzeniami, z regułą, która odczytuje wynik, i z przedziałem
ufności dla każdej różnicy. Poproszony o rozwiązanie krok po kroku mały model poprawnie rozwiązuje 39% zadań tekstowych zamiast 6%.

Wszystkie liczby pochodzą z otwartych modeli uruchomionych na jednym komputerze (Apple M5, 32 GB pamięci): Qwen2.5 0.5B i 1.5B, Bielik v3 1.5B i Llama 3.1 8B. Wyników
z modelu w chmurze tu nie ma. Klient Groq jest sprawdzony tylko na przygotowanych odpowiedziach, bo brakowało klucza.

[Laboratoria](#laboratoria) | [Temperatura](#jedno-pytanie-dziesięć-odpowiedzi) | [Sposoby pytania](#kroki-czy-przykłady) | [Znalezione błędy](#błędy-znalezione-przy-przepisywaniu) | [Uruchomienie](#uruchomienie) | [Struktura](#struktura)

## Laboratoria

Opisy laboratoriów są po angielsku.

<table>
<tr>
<td width="50%"><a href="labs/01_temperature/README.md"><img src="docs/cards/01_temperature.jpg" alt="Dobrze posortowane polecenia głosowe przy temperaturze 0, 0,7 i 1,5: Qwen 1.5B 95%, 96% i 94%, Qwen 0.5B 65%, 56% i 34%" width="100%"></a><br><b><a href="labs/01_temperature/README.md">1. Temperatura</a></b><br>Przy temperaturze 0,7 mniejszy model sortuje polecenia o 10 punktów gorzej, a u większego spadku nie widać. Przy 1,5 długie odpowiedzi obu się rozpadają.</td>
<td width="50%"><a href="labs/02_models/README.md"><img src="docs/cards/02_models.jpg" alt="Bielik i Qwen po 1,5 miliarda parametrów: zadania tekstowe 68% i 58%, angielskie polecenia 79% i 95%, 3-4 zdania po polsku 76% i 28%" width="100%"></a><br><b><a href="labs/02_models/README.md">2. Porównanie modeli</a></b><br>Dwa modele tej samej wielkości: Bielik rozwiązuje więcej zadań tekstowych, 68% wobec 58%, a Qwen poprawnie sortuje więcej angielskich poleceń, 95% wobec 79%.</td>
</tr>
<tr>
<td><a href="labs/03_tokens/README.md"><img src="docs/cards/03_tokens.jpg" alt="Polskie tokeny na jeden angielski: GPT-2 2,68, gpt-oss 1,64, Bielik v3 0,69" width="100%"></a><br><b><a href="labs/03_tokens/README.md">3. Tokeny i koszt</a></b><br>Te same wiadomości po polsku zajmują w gpt-oss 1,64 raza więcej tokenów, a w Bieliku, którego tokenizer powstał dla polskiego, tylko 0,69.</td>
<td><a href="labs/04_prompts/README.md"><img src="docs/cards/04_prompts.jpg" alt="Rozwiązane zadania tekstowe przy odpowiedzi od razu i krok po kroku: Qwen 1.5B 14% i 58%, Qwen 0.5B 6% i 39%" width="100%"></a><br><b><a href="labs/04_prompts/README.md">4. Sposoby pytania</a></b><br>Praca krok po kroku pomaga obu modelom w zadaniach tekstowych. Przykłady pomagają tylko mniejszemu i tylko przy poleceniach.</td>
</tr>
</table>

## Jedno pytanie, dziesięć odpowiedzi

<img src="docs/temperature.gif" alt="Animacja: jedno zadanie tekstowe zadane dziesięć razy przy temperaturze 0, 0,7 i 1,5. We wszystkich 40 zadaniach zgadza się 99%, 33% i 0% par odpowiedzi, a dobrych jest 55%, 42% i 0%" width="100%">

Pytanie jest pierwsze w części testowej, a każda linia to koniec zapisanej odpowiedzi. Odpowiedzi pojawiają się w tempie czytania, a nie w tempie
modelu. Przy 1,5 tekst się rozpada, a kwadraciki to znaki, których nie ma w użytym kroju pisma. Z ograniczeniami, które Ollama dodaje sama (top-k 40, top-p 0,9), ta sama temperatura daje 21% dobrych
odpowiedzi zamiast zera.

Czy to zależy od modelu? W sortowaniu poleceń tak: przejście z 0 na 0,7 kosztuje mniejszego Qwena o 10 punktów więcej niż większego (95-procentowy
przedział od 4 do 17). W zadaniach tekstowych różnica między nimi, 13 punktów, mieści się w szumie. Przy 1,5 spada tam także większy, z 60% do 3%.

## Kroki czy przykłady

<img src="labs/04_prompts/figure.png" alt="Trzy wykresy z odsetkiem dobrych odpowiedzi dwóch modeli przy czterech sposobach pytania: kroki pomagają w zadaniach tekstowych, przykłady w sortowaniu poleceń" width="100%">

Cztery sposoby pytania porównano na 200 zadaniach tekstowych i na 200 poleceniach głosowych w każdym języku (dla większego modelu na 100).
Najlepszy sposób był wybierany na innych pytaniach.

- **Zadania tekstowe.** Kroki podnoszą wynik mniejszego modelu z 6% do 39%, a większego z 14% do 58%.
- **Polecenia.** Osiem przykładów podnosi wynik mniejszego modelu z 55% do 81% po angielsku i z 36% do 67% po polsku. Większy zapytany wprost ma 95%
  i 86%, a żaden inny sposób mu nie pomaga: wyniki są od 9 punktów niższe do 1 punktu wyższe.

Odpowiedź zależy więc od modelu, a po jego zmianie prompt trzeba zmierzyć jeszcze raz.

Notatnik [`notebooks/tour.ipynb`](notebooks/tour.ipynb) prowadzi to porównanie od jednej odpowiedzi do dwustu pytań i do rachunku. U mniejszego
modelu pytanie z krokami kosztuje cztery razy więcej, ale dobra odpowiedź wychodzi taniej: 0,54 USD za tysiąc zamiast 0,83 według cen
gpt-oss-120b. U większego oba sposoby kosztują prawie tyle samo.

## Błędy znalezione przy przepisywaniu

Pierwsze wersje były skryptami, które pytały raz i wypisywały odpowiedź.

| Lab | Błąd | Skutek | Teraz |
|---|---|---|---|
| 1 | jedna odpowiedź przy każdej temperaturze | nie było widać ani powtarzalności, ani poprawności | dziesięć odpowiedzi na 108 pytań |
| 1 | „temperatura 0 jest deterministyczna”, bez sprawdzenia | prawda tylko przy tej samej partii pytań i tym samym układzie: inaczej zmienia się 14 lub 15 tekstów ze 100 | pytania zadane na cztery sposoby |
| 2 | różne ustawienia dwóch modeli | porównanie obejmowało też ustawienia | te same ustawienia, wszystkie zapisane |
| 2 | ładowanie modelu wliczone w czas odpowiedzi | 1,1 s z 4,8 s | mierzone osobno |
| 3 | języki porównane na całych zapytaniach | stosunek 1,14 zamiast 2,43 dla tej samej pary zdań | liczony sam tekst, 1012 par |

## Modele

| Model | Wersja | Licencja |
|---|---|---|
| [Qwen2.5 0.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct) | `7ae5576`, 16 bitów | Apache 2.0 |
| [Qwen2.5 1.5B Instruct](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct) | `989aa79`, 16 bitów | Apache 2.0 |
| [Bielik v3 1.5B Instruct](https://huggingface.co/speakleash/Bielik-1.5B-v3.0-Instruct-GGUF) | `d3f4357`, 8 bitów | Apache 2.0 |
| [Llama 3.1 8B Instruct](https://huggingface.co/meta-llama/Llama-3.1-8B-Instruct) | `llama3.1` w Ollamie, `46e0c10c039e`, 4 bity | [Llama 3.1 Community License](https://github.com/meta-llama/llama-models/blob/main/models/llama3_1/LICENSE) |

Pliki w [`answers/`](answers/README.md) to odpowiedzi tych czterech modeli. Built with Llama.

## Uruchomienie

```bash
git clone https://github.com/kkkaxia/llm-prompting-labs.git
cd llm-prompting-labs
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -m venv .venv, .venv\Scripts\activate
pip install -e ".[dev]"
python labs/04_prompts/run.py
```

Każde laboratorium ma własny `run.py`, który jeszcze raz przelicza zapisane odpowiedzi i zapisuje obok siebie `figure.png` oraz `results.json`. Nie
potrzebuje modelu, klucza ani sieci. Animację rysuje od nowa `python labs/01_temperature/animation.py`.

Żeby samodzielnie zapytać model, trzeba zainstalować `pip install -e ".[local]"` (PyTorch i transformers, wagi w ustalonej wersji pobierają się raz):

```bash
python -m promptlab ask "Czym jest rekurencja?" --with local
python -m promptlab collect prompts --model qwen-0.5b --out my_answers
```

Pierwsze polecenie pobiera 1 GB wag. Drugie zbiera 10 224 odpowiedzi, zapisuje je na bieżąco i po przerwie zaczyna tam, gdzie skończyło.

`--with ollama` pyta uruchomioną Ollamę, a `--with groq` pyta Groq z kluczem z `GROQ_API_KEY`. Do obu potrzebne jest `pip install -e ".[cloud]"`.

Testy: `pytest`. Notatnik uruchamia `pytest --nbmake notebooks`.

## Struktura

```text
labs/            osobny folder na każde laboratorium: opis, skrypt, rysunek, liczby
answers/         wszystkie odpowiedzi modeli z wersjami i ustawieniami
notebooks/       tour.ipynb, czy kroki są warte swoich tokenów
src/promptlab/
  models.py      wspólny interfejs, klienci Ollamy i Groq, model zastępczy do testów
  local.py       małe modele w transformers, wagi w ustalonych wersjach
  tasks.py       pytania, odczytywanie i ocena odpowiedzi
  prompts.py     cztery sposoby pytania
  collect.py     plany eksperymentów, zapisywanie i wznawianie po przerwie
  evaluate.py, stats.py   tabele, zgodność, przedziały
  tokens.py      tokenizery i ceny
data/            zadania tekstowe i polecenia głosowe ze źródłami i licencjami
tests/           odpowiedzi ze znanym wynikiem, liczby w tekstach
```

## Ograniczenia

- Modele są małe. Wyniki nie mówią, jak na te same prompty reaguje duży model w chmurze.
- Są tu dwa rodzaje zadań z jedną dobrą odpowiedzią: szkolna arytmetyka i sortowanie poleceń głosowych. Jakość stylu nie jest mierzona.
- Nawet gdy różnicy nie ma wcale, jedno porównanie na dwadzieścia przypadkiem wygląda na prawdziwą różnicę. Jeśli przedział kończy się bliżej niż
  jeden punkt od zera, strony laboratoriów piszą „on the edge” i nie wyciągają z tego wniosku.
- GSM8K to publiczny zbiór, więc modele mogły widzieć część zadań podczas uczenia.
- Ceny pochodzą od jednego dostawcy i z jednego dnia, 24 grudnia 2026.

## O projekcie

Zadania z przedmiotu Prompt Engineering na Politechnice Lubelskiej, semestr zimowy 2026/2027. Pierwsze skrypty są
w [historii repozytorium](https://github.com/kkkaxia/llm-prompting-labs/commits/main), kod został przepisany w grudniu 2026. Źródła i licencje pytań
opisuje [`data/README.md`](data/README.md).

Kontakt: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">do góry</a>)</p>
