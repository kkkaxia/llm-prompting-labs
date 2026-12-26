<a id="readme-top"></a>

<p align="right"><a href="README.md">English</a> | <b>Polski</b></p>

<img src="docs/banner.png" alt="Baner z tytułem i rzędami kolorowych kwadratów: dobre, złe i niejasne odpowiedzi modelu przy temperaturze 0,3, 0,7 i 1" width="100%">

[![CI](https://img.shields.io/github/actions/workflow/status/kkkaxia/llm-prompting-labs/ci.yml?style=for-the-badge&label=testy&color=1e2648)](https://github.com/kkkaxia/llm-prompting-labs/actions/workflows/ci.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11+-1e2648?style=for-the-badge)
[![Licencja: MIT](https://img.shields.io/badge/licencja-MIT-b5470f?style=for-the-badge)](LICENSE)

# Laboratoria z promptowania modeli językowych

Prompty są tu sprawdzane tak jak kod: na pytaniach ze znaną odpowiedzią, z kilkoma powtórzeniami, z regułą, która odczytuje wynik, i z
przedziałem ufności dla każdej różnicy. Poproszony o rozwiązanie krok po kroku mały model poprawnie rozwiązuje 39% zadań tekstowych zamiast 6%.

Dwanaście laboratoriów prowadzi od temperatury do trzech małych aplikacji.

Wszystkie liczby pochodzą z otwartych modeli, które mają od 0,5 do 8 miliardów parametrów i działały na jednym komputerze (Apple M5, 32 GB
pamięci). Żadna z mierzonych odpowiedzi nie pochodzi z modelu w chmurze. W chmurze powstało pięć obrazków do laboratorium 8, narysował je FLUX.1
schnell, a udziały kolorów policzone na jednym z nich to jedyny pomiar pracy modelu w chmurze. Klient Groq jest sprawdzony na przygotowanych
odpowiedziach. Wersje i licencje siedmiu modeli podaje [`answers/README.md`](answers/README.md). Built with Llama.

[Laboratoria](#laboratoria) | [Temperatura](#jedno-pytanie-dziesięć-odpowiedzi) | [Sposoby pytania](#kroki-czy-przykłady) | [Schematy](#schemat-wymusza-formę) | [Aplikacje](#aplikacje) | [Uruchomienie](#uruchomienie) | [Struktura](#struktura)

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
<tr>
<td><a href="labs/05_sampling/README.md"><img src="docs/cards/05_sampling.jpg" alt="Zadania rozwiązane przez Qwen2.5 1.5B w Ollamie przy temperaturze 1,5: 2% bez ograniczenia, 11% z top-k 40, 60% z top-p 0,9" width="100%"></a><br><b><a href="labs/05_sampling/README.md">5. Inne ustawienia</a></b><br>Top-p 0,9 naprawia wysoką temperaturę: Qwen2.5 1.5B w Ollamie rozwiązuje 60% zadań tekstowych zamiast 2%. Ukryte rozumowanie daje więcej dobrych odpowiedzi niż wypisane kroki, ale przegrywa, gdy odpowiedź musi być krótka.</td>
<td><a href="labs/06_voting/README.md"><img src="docs/cards/06_voting.jpg" alt="Zadania tekstowe rozwiązane przez jedną odpowiedź Qwena 61% i przez głosowanie pięciu 76%, zadania podchwytliwe 46% i 59%" width="100%"></a><br><b><a href="labs/06_voting/README.md">6. Głosowanie</a></b><br>Najczęstsza z pięciu odpowiedzi jest dobra w 76% zadań tekstowych, pojedyncza w 61%. Gdy złe odpowiedzi są zgodne, jak w części zadań podchwytliwych, głosowanie powtarza błąd.</td>
</tr>
<tr>
<td><a href="labs/07_text_to_sql/README.md"><img src="docs/cards/07_text_to_sql.jpg" alt="Odrzucone zapytania naprawione przez Llamę 3.1 8B: po informacji o błędzie 22%, po ponownym pytaniu 22%, po pokazaniu komunikatu 37%" width="100%"></a><br><b><a href="labs/07_text_to_sql/README.md">7. Od pytania do SQL</a></b><br>Pierwsze zapytanie jest dobre w 56% i 66% przypadków u dwóch modeli. Komunikat bazy pomaga większemu naprawić odrzucone zapytanie. Zapytanie, które działa i jest złe, komunikatu nie daje.</td>
<td><a href="labs/08_images_and_slides/README.md"><img src="docs/cards/08_images_and_slides.jpg" alt="Te same cztery rysunki dwa razy: przy stylu opisanym słowami każdy granat i pomarańcz jest inny, przy kodach kolorów wszystkie są takie same" width="100%"></a><br><b><a href="labs/08_images_and_slides/README.md">8. Obrazki i slajdy</a></b><br>Kody kolorów i jeden przykład w prompcie zmniejszają liczbę kolorów w serii rysunków z 18 do 3. Większość rysunków nadal ma złe elementy. W slajdach, które Llama 3.1 8B robi z tekstu, forma i liczby zgadzają się w 80% przypadków, ale zmyślonych zdań sprawdzanie nie wykrywa.</td>
</tr>
<tr>
<td><a href="labs/09_prompt_optimizer/README.md"><img src="docs/cards/09_prompt_optimizer.jpg" alt="Dobrze posortowane polskie polecenia: bez przykładów 32%, DSPy z 8 losowymi przykładami 54%, DSPy MIPROv2 60%, zwykła instrukcja z jednym losowym przykładem każdej kategorii 62%" width="100%"></a><br><b><a href="labs/09_prompt_optimizer/README.md">9. Optymalizator promptów</a></b><br>DSPy sam szuka lepszego promptu. Większość zysku daje już osiem losowych przykładów, a żadne wyszukiwanie nie wygrywa ze zwykłą instrukcją, do której dodano po jednym losowym przykładzie każdej kategorii.</td>
<td><a href="labs/10_study_assistant/README.md"><img src="docs/cards/10_study_assistant.jpg" alt="Dobre odpowiedzi z notatek: 100% z wyszukiwaniem i słowami z notatek, 39% przy innych słowach, 85% po wysłaniu wszystkich notatek" width="100%"></a><br><b><a href="labs/10_study_assistant/README.md">10. Asystent do nauki</a></b><br>Aplikacja, która odpowiada z notatek do przedmiotu. Proste wyszukiwanie zawodzi, gdy pytanie używa innych słów: 39% dobrych odpowiedzi zamiast 100%.</td>
</tr>
<tr>
<td><a href="labs/11_code_assistant/README.md"><img src="docs/cards/11_code_assistant.jpg" alt="Z 72 funkcji napisanych przez Llamę 3.1 8B 29 przechodzi trzy pokazane testy, a 20 z nich także ukryte" width="100%"></a><br><b><a href="labs/11_code_assistant/README.md">11. Asystent programisty</a></b><br>Wszystkie testy przechodzi 28% funkcji. Czytając kod, model zgłasza błąd prawie tak samo często tam, gdzie go nie ma, dlatego aplikacja uruchamia testy.</td>
<td><a href="labs/12_review_pipeline/README.md"><img src="docs/cards/12_review_pipeline.jpg" alt="Średni błąd przy liczeniu negatywnych opinii na listach od 10 do 60: przy 60 model sam myli się o 4,1, program o 1,4" width="100%"></a><br><b><a href="labs/12_review_pipeline/README.md">12. Opinie w jednym przebiegu</a></b><br>Model sortuje, program liczy, a człowiek ogląda wątpliwe przypadki. Gdy model sam liczy 60 opinii, myli się średnio o 4,1.</td>
</tr>
</table>

## Jedno pytanie, dziesięć odpowiedzi

<img src="docs/temperature.gif" alt="Animacja: jedno zadanie tekstowe zadane dziesięć razy przy temperaturze 0, 0,7 i 1,5. We wszystkich 40 zadaniach zgadza się 99%, 33% i 0% par odpowiedzi, a dobrych jest 55%, 42% i 0%" width="100%">

Pytanie jest pierwsze w części testowej, a każda linia to koniec zapisanej odpowiedzi. Odpowiedzi pojawiają się w tempie czytania, a nie w tempie
modelu. Przy 1,5 tekst się rozpada, a kwadraciki to znaki, których nie ma w użytym kroju pisma. Z ograniczeniami top-k 40 i top-p 0,9, które
Ollama dodaje sama, ta sama temperatura daje 21% dobrych odpowiedzi zamiast zera. Zmierzono to w transformers, gdzie temperatura działa przed
ograniczeniami. Ollama stosuje top-p najpierw, a [laboratorium 5](labs/05_sampling/README.md) pokazuje, co to zmienia.

Czy to zależy od modelu? W sortowaniu poleceń tak: przejście z 0 na 0,7 kosztuje mniejszego Qwena o 10 punktów więcej niż większego
(95-procentowy przedział od 4 do 17). W zadaniach tekstowych różnica między nimi, 13 punktów, mieści się w szumie. Przy 1,5 spada tam także
większy, z 60% do 3%.

## Kroki czy przykłady

<img src="labs/04_prompts/figure.png" alt="Trzy wykresy z odsetkiem dobrych odpowiedzi dwóch modeli przy czterech sposobach pytania: kroki pomagają w zadaniach tekstowych, przykłady w sortowaniu poleceń" width="100%">

Cztery sposoby pytania porównano na 200 zadaniach tekstowych i na 200 poleceniach głosowych w każdym języku (dla większego modelu na 100).
Najlepszy sposób był wybierany na innych pytaniach.

- **Zadania tekstowe.** Kroki podnoszą wynik mniejszego modelu z 6% do 39%, a większego z 14% do 58%.
- **Polecenia.** Osiem przykładów podnosi wynik mniejszego modelu z 55% do 81% po angielsku i z 36% do 67% po polsku. Większy zapytany wprost ma
  95% i 86%, a żaden inny sposób mu nie pomaga: wyniki są od 9 punktów niższe do 1 punktu wyższe.

Odpowiedź zależy więc od modelu, a po jego zmianie prompt trzeba zmierzyć jeszcze raz.

Notatnik [`notebooks/tour.ipynb`](notebooks/tour.ipynb) prowadzi to porównanie od jednej odpowiedzi do dwustu pytań i do rachunku. U mniejszego
modelu pytanie z krokami kosztuje cztery razy więcej, ale dobra odpowiedź wychodzi taniej: 0,54 USD za tysiąc zamiast 0,83 według cen
gpt-oss-120b. U większego oba sposoby kosztują prawie tyle samo.

## Schemat wymusza formę

Ollama potrafi wymusić formę odpowiedzi schematem JSON. Trzy laboratoria porównują to z formą, która jest tylko opisana w prompcie:

| Zadanie | Dobra forma: opis | schemat | Dobra też sprawdzana treść: opis | schemat |
|---|---:|---:|---:|---:|
| Kategoria i liczba słów polecenia, Qwen2.5 0.5B | 1% | 100% | 0% | 6% |
| Trzy pola o opinii, Gemma 3 1B | 0% | 100% | 0% | 7% |
| Trzy pola o opinii, Llama 3.1 8B | 100% | 100% | 76% | 76% |
| Pięć slajdów z tekstu, Llama 3.1 8B | 75% | 100% | 55% | 80% |
| Pięć slajdów z tekstu, Gemma 3 1B | 88% | 100% | 50% | 38% |

Treść jest sprawdzana z etykietami i przez liczenie, a na slajdach tylko według liczb z tekstu. Slajdy Gemmy ze schematem mają niższy wynik, ale
różnica mieści się w szumie. Dzięki schematowi program zawsze potrafi odczytać odpowiedź. To, czy jest prawdziwa, trzeba sprawdzić inaczej: z
etykietami, z tekstem źródłowym albo z pomocą człowieka.

## Aplikacje

<img src="labs/10_study_assistant/app.gif" alt="Pytanie o notatki, odpowiedź pojawia się słowo po słowie, potem widać fragmenty, z których powstała, a pytanie bez odpowiedzi w notatkach dostaje odmowę" width="100%">

Asystent do nauki odpowiada z notatek i pokazuje fragmenty, z których korzystał. Asystent programisty pisze funkcję, uruchamia testy i odsyła
modelowi te, które nie przeszły. Trzecia aplikacja sortuje plik z opiniami i zostawia wątpliwe człowiekowi. Wszystkie korzystają z modelu w
Ollamie:

```bash
pip install -e ".[apps]"
ollama pull llama3.1
streamlit run labs/10_study_assistant/app.py    # także 11_code_assistant, 12_review_pipeline
```

## Błędy znalezione przy przepisywaniu

Pierwsze wersje laboratoriów od 1 do 3 były skryptami, które pytały raz i wypisywały odpowiedź.

| Lab | Błąd | Skutek | Teraz |
|---|---|---|---|
| 1 | jedna odpowiedź przy każdej temperaturze | nie było widać ani powtarzalności, ani poprawności | dziesięć odpowiedzi na 108 pytań |
| 1 | „temperatura 0 jest deterministyczna”, bez sprawdzenia | prawda tylko przy tej samej partii pytań i tym samym układzie: inaczej zmienia się 14 lub 15 tekstów ze 100 | pytania zadane na cztery sposoby |
| 2 | różne ustawienia dwóch modeli | porównanie obejmowało też ustawienia | te same ustawienia, wszystkie zapisane |
| 2 | ładowanie modelu wliczone w czas odpowiedzi | 1,1 s z 4,8 s | mierzone osobno |
| 3 | języki porównane na całych zapytaniach | stosunek 1,14 zamiast 2,43 dla tej samej pary zdań | liczony sam tekst, 1012 par |

## Uruchomienie

```bash
git clone https://github.com/kkkaxia/llm-prompting-labs.git
cd llm-prompting-labs
python3 -m venv .venv && source .venv/bin/activate   # Windows: py -m venv .venv, .venv\Scripts\activate
pip install -e ".[dev]"
python labs/04_prompts/run.py
```

Każde laboratorium ma własny `run.py`, który jeszcze raz przelicza zapisane odpowiedzi i zapisuje obok siebie `figure.png` oraz `results.json`.
Nie potrzebuje modelu, klucza ani sieci. Animację rysuje od nowa `python labs/01_temperature/animation.py`.

Żeby samodzielnie zapytać model, trzeba zainstalować `pip install -e ".[local]"` (PyTorch i transformers, wagi w ustalonej wersji pobierają się
raz):

```bash
python -m promptlab ask "Czym jest rekurencja?" --with local
python -m promptlab collect prompts --model qwen-0.5b --out my_answers
```

Pierwsze polecenie pobiera 1 GB wag. Drugie zbiera 10 224 odpowiedzi, zapisuje je na bieżąco i po przerwie zaczyna tam, gdzie skończyło.
Odpowiedzi do laboratoriów od 5 do 12 zbiera się tak samo, tylko z Ollamy, na przykład
`python -m promptlab collect 07_sql --model llama3.1 --out my_answers`.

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
  gather.py      zapisane plany dla Ollamy, laboratoria od 5 do 12
  sampling.py, voting.py, traps.py, toolshare.py, sql.py, optimizer.py   laboratoria 5, 6, 7 i 9
  drawings.py, slides.py, notes.py, chat.py, functions.py, sandbox.py, reviews.py   laboratoria 8, 10, 11 i 12
data/            zadania tekstowe, polecenia głosowe, notatki i opinie ze źródłami i licencjami
tests/           odpowiedzi ze znanym wynikiem, liczby w tekstach
```

## Ograniczenia

- Modele są małe. Wyniki nie mówią, jak na te same prompty reaguje duży model w chmurze.
- Prawie wszystkie zadania mają jedną dobrą odpowiedź, na przykład liczbę, kategorię albo wynik zapytania. Jakość stylu nie jest mierzona.
- Notatki, opinie, baza danych i zadania programistyczne powstały na potrzeby tego repozytorium. Są czystsze niż prawdziwe.
- Nawet gdy różnicy nie ma wcale, jedno porównanie na dwadzieścia przypadkiem wygląda na prawdziwą różnicę. Jeśli przedział kończy się bliżej niż
  jeden punkt od zera, strony laboratoriów piszą „on the edge” i nie wyciągają z tego wniosku.
- GSM8K to publiczny zbiór, a podchwytliwe zadania z laboratorium 6 to znane zagadki, więc modele mogły widzieć część z nich podczas uczenia.
- Ceny pochodzą od jednego dostawcy i z jednego dnia, 24 grudnia 2026.

## O projekcie

Zadania z przedmiotu Prompt Engineering na Politechnice Lubelskiej, semestr zimowy 2026/2027. Pierwsze skrypty są w
[historii repozytorium](https://github.com/kkkaxia/llm-prompting-labs/commits/main), kod został przepisany w grudniu 2026. Źródła i licencje
pytań opisuje [`data/README.md`](data/README.md).

Kontakt: [mail@kkkaxia.com](mailto:mail@kkkaxia.com), [LinkedIn](https://www.linkedin.com/in/kateryna-zinchuk-951a0134a)

<p align="right">(<a href="#readme-top">do góry</a>)</p>
