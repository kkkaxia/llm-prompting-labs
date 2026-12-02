
import os
import sys

from dotenv import load_dotenv
from groq import Groq, APIError

# Poprawne wyświetlanie polskich znaków w konsoli Windows
sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

client = Groq(api_key=os.getenv('GROQ_API_KEY'))

MODEL = 'openai/gpt-oss-120b'

# Ceny API w USD za 1 mln tokenów (wartości przykładowe)
CENA_WE = 0.15
CENA_WY = 0.60

PROMPT = (
    'Jesteś doświadczonym inżynierem uczenia maszynowego i dydaktykiem, '
    'który potrafi tłumaczyć skomplikowane zagadnienia z dziedziny sztucznej inteligencji '
    'w przystępny i angażujący sposób. Twoim zadaniem jest wyjaśnienie'
    ' w maksymalnie pięciu zwięzłych zdaniach, czym jest mechanizm uwagi (self-attention)'
    ' oraz w jaki sposób pomaga on dużym modelom językowym rozumieć kontekst i relacje '
    'między słowami w długim tekście. Zwróć szczególną uwagę na to, dlaczego to rozwiązanie '
    'okazało się przełomem w porównaniu do wcześniejszych architektur przetwarzających sekwencje '
    'słowo po słowie. Pisz jasnym, konkretnym językiem, bez nadmiaru hermetycznego żargonu matematycznego, '
    'tak aby całość była w pełni zrozumiała dla studenta pierwszego roku informatyki, który zna już podstawy'
    ' programowania i algebry liniowej, ale dopiero zaczyna przygodę z głębokim uczeniem. Na końcu dodaj jeden '
    'krótki przykład ilustrujący działanie tego mechanizmu na prostym zdaniu.'
)

try:
    # Wysłanie zadania i odczyt statystyk z pola usage
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {'role': 'user', 'content': PROMPT}
        ],
        temperature=0.7,
        max_tokens=1000,
        reasoning_effort='low',
        include_reasoning=False,
    )

    print(response.choices[0].message.content)

    # Pobranie liczby tokenów wejściowych i wyjściowych
    tok_we = response.usage.prompt_tokens
    tok_wy = response.usage.completion_tokens

    print(
        f'Tokeny wejściowe: {tok_we} | '
        f'Tokeny wyjściowe: {tok_wy}'
    )

    # Szacunkowy koszt pojedynczego zapytania
    koszt = (
        tok_we * CENA_WE + tok_wy * CENA_WY
    ) / 1_000_000

    print(f'Szacunkowy koszt zapytania: {koszt:.6f} USD')

except APIError as e:
    # Np. błąd 429 (przekroczony limit zapytań)
    # lub problem z kluczem API albo siecią
    print(f'[Błąd Groq API] {e}')

# Porównanie tokenizacji: język polski vs angielski
zdania = {
    'PL': 'Sztuczna inteligencja zmienia współczesną informatykę.',
    'EN': 'Artificial intelligence is changing modern computing.',
}

try:
    for jezyk, tekst in zdania.items():

        r = client.chat.completions.create(
            model=MODEL,
            messages=[
                {'role': 'user', 'content': tekst}
            ],
            max_tokens=1,
        )

        print(
            f'{jezyk}: {r.usage.prompt_tokens} tokenów | '
            f'{len(tekst)} znaków'
        )

except APIError as e:
    print(f'[Błąd Groq API podczas porównania] {e}')

# tokeny w modelu lokalnym (Ollama)
import ollama
local = ollama.chat(model='llama3.1',
 messages=[{'role': 'user', 'content':
PROMPT}])
print('Tokeny wejściowe (Ollama):', local['prompt_eval_count'])
print('Tokeny wyjściowe (Ollama):', local['eval_count'])