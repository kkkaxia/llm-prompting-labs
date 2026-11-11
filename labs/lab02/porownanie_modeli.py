
import os
import sys
import time

from dotenv import load_dotenv
from groq import Groq, APIError
import ollama

# Poprawne wyświetlanie polskich znaków w konsoli Windows
sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

client = Groq(api_key=os.getenv('GROQ_API_KEY'))

# Nazwy modeli w jednym miejscu – łatwiej je podmienić
MODEL = 'openai/gpt-oss-120b'
MODEL_LOKALNY = 'llama3.1'

PROMPT = (
    'Jesteś ekspertem od sztucznej inteligencji. '
    'Wyjaśnij w 3-4 zdaniach, czym jest transformer '
    'w kontekście modeli językowych. Użyj prostego języka, '
    'zrozumiałego dla studenta pierwszego roku informatyki.'
)

# --- Model zewnętrzny: Groq (API) ---
print(f'=== {MODEL} (model zewnętrzny) ===')

try:
    start = time.perf_counter()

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

    t_groq = time.perf_counter() - start

    print(response.choices[0].message.content)
    print(f'Czas odpowiedzi: {t_groq:.2f} s')

except APIError as e:
    # Np. błąd 429 (przekroczony limit zapytań)
    # lub problem z kluczem API albo siecią
    print(f'[Błąd Groq API] {e}')
    print('Pomijam Groq i przechodzę do modelu lokalnego.')

# --- Model lokalny: Ollama ---
print(f'=== {MODEL_LOKALNY} (model lokalny) ===')

try:
    start = time.perf_counter()

    local = ollama.chat(
        model=MODEL_LOKALNY,
        messages=[
            {'role': 'user', 'content': PROMPT}
        ]
    )

    t_llama = time.perf_counter() - start

    print(local['message']['content'])
    print(f'Czas odpowiedzi: {t_llama:.2f} s')

except Exception as e:
    # Np. serwer Ollama nie działa lub model nie został pobrany
    print(f'[Błąd Ollama] {e}')
    print(
        f'Upewnij się, że serwer Ollama działa i model '
        f'{MODEL_LOKALNY} jest pobrany '
        f'(ollama pull {MODEL_LOKALNY}).'
    )
