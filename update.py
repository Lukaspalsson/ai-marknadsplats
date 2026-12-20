import json
import os
import time
from datetime import datetime
from google import genai
from google.genai.errors import APIError, ServerError
from pydantic import BaseModel


class Product(BaseModel):
    sku: str
    category: str
    badge: str
    name: str
    description: str
    price: int
    delivery: str


class CatalogUpdate(BaseModel):
    campaign_title: str
    campaign_text: str
    products: list[Product]


MODELS = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash",
    "gemini-2.5-flash-lite",
]

DATA_FILE = "data.json"

if os.path.exists(DATA_FILE):
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        previous = json.load(f)
else:
    previous = {}

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
Du är sortiments- och avtalsansvarig för en fiktiv B2B-marknadsplats (liknande en intern e-handelsportal).
Tidigare sortiment var: {json.dumps(previous, ensure_ascii=False)}

Skapa dagens uppdaterade sortiment på svenska med exakt 6 nya produkter fördelade på 3 kategorier
(t.ex. "Kontor & IT", "Drift & Verkstad", "Paus & Ergonomi").
Blanda realistiska B2B-artiklar med lätt humoristiska och kreativa inslag.
- sku: formatet "ART-XXXX" (4 siffror)
- badge: t.ex. "Avtalsvara", "Nyhet", "Miljöval" eller "Kampanj"
- price: heltal i SEK
- delivery: kort lager-/leveransstatus
- campaign_title & campaign_text: en kort, pigg drift- eller kampanjnotis för startsidan.
Upprepa inte produkter från förra körningen.
"""

config = {
    "response_mime_type": "application/json",
    "response_schema": CatalogUpdate,
}

response = None
last_error = None

for model in MODELS:
    for attempt in range(3):
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=config,
            )
            print(f"Uppdaterade sortiment med modell: {model}")
            break
        except ServerError as e:
            last_error = e
            wait_s = 2 * (attempt + 1)
            print(f"ServerError ({e.code}) på {model}, försök {attempt + 1}/3. Väntar {wait_s}s...")
            time.sleep(wait_s)
        except APIError as e:
            last_error = e
            if getattr(e, "code", None) in (429, 500, 502, 503, 504):
                wait_s = 3 * (attempt + 1)
                print(f"APIError ({e.code}) på {model}, försök {attempt + 1}/3. Väntar {wait_s}s...")
                time.sleep(wait_s)
            else:
                raise
    if response is not None:
        break

if response is None:
    print(f"Varning: alla modeller misslyckades ({last_error}). Behåller befintlig {DATA_FILE}.")
    raise SystemExit(0)

if getattr(response, "parsed", None) is not None:
    new_data = response.parsed.model_dump()
else:
    new_data = json.loads(response.text)

new_data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M UTC")

with open(DATA_FILE, "w", encoding="utf-8") as f:
    json.dump(new_data, f, ensure_ascii=False, indent=2)

print(f"Skrev {len(new_data.get('products', []))} produkter till {DATA_FILE}.")
