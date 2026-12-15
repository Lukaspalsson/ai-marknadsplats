import os
import json
from datetime import datetime
from google import genai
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

with open("data.json", "r", encoding="utf-8") as f:
    previous = json.load(f)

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

response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt,
    config={
        "response_mime_type": "application/json",
        "response_schema": CatalogUpdate,
    },
)

new_data = json.loads(response.text)
new_data["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M UTC")

with open("data.json", "w", encoding="utf-8") as f:
    json.dump(new_data, f, ensure_ascii=False, indent=2)
