import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv('GROQ_API_KEY')
if not api_key:
    raise SystemExit('Nie znaleziono klucza. Sprawdz, czy plik .env znajduje sie w tym katalogu i czy zawiera GROQ_API_KEY.')

client = Groq(api_key=api_key)

prompt = 'Wymyśl krótkie hasło reklamowe i dwuzdaniowy opis dla nowej kawiarni dla programistów.'
temperatures = [0.0, 0.7, 1.5]

for temp in temperatures:
    print(f'\n=== TEMPERATURA: {temp} ===')
    response = client.chat.completions.create(
        model='openai/gpt-oss-120b',
        messages=[
            {'role': 'system', 'content': 'Odpowiadaj zwiezle, w jezyku polskim.'},
            {'role': 'user', 'content': prompt},
        ],
        temperature=temp,
        max_tokens=1000,
        reasoning_effort='low',
        include_reasoning=False,
    )
    print(response.choices[0].message.content)