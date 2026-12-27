


import os
import requests
from pydantic import BaseModel, ValidationError
from typing import Literal

FOLDER_ID = "b1gbdaggebe7rvlvmp3m"
URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
MODEL = "yandexgpt-lite"         # для тестов: быстрее и дешевле
API_KEY = os.environ["YC_API_KEY"]

class ClassificationResult(BaseModel):
    category: Literal["жалоба", "вопрос", "заказ", "спам"]

SCHEMA_PROMPT = """Ты — классификатор обращений. Верни ТОЛЬКО валидный JSON без markdown-обёрток.
Схема ответа:
{"category": "жалоба" | "вопрос" | "заказ" | "спам"}

Правила:
- Никаких пояснений, никакого текста до или после JSON.
- Ключ ровно один: "category".
- Значение — строго одно из четырёх слов: жалоба, вопрос, заказ, спам.
- Если сомневаешься, выбери наиболее вероятную категорию."""

def classify_structured(text: str) -> dict:
    body = {
        "modelUri": f"gpt://{FOLDER_ID}/{MODEL}/latest",
        "completionOptions": {"stream": False, "temperature": 0.0, "maxTokens": 80},
        "messages": [
            {"role": "system", "text": SCHEMA_PROMPT},
            {"role": "user", "text": text},
        ],
    }
    resp = requests.post(
        URL,
        headers={"Authorization": f"Api-Key {API_KEY}", "Content-Type": "application/json"},
        json=body,
        timeout=30,
    )
    resp.raise_for_status()
    raw = resp.json()["result"]["alternatives"][0]["message"]["text"].strip()

    # Убираем возможные markdown-обёртки
    if raw.startswith("```"):
        raw = raw.strip("`").strip()
        if raw.startswith("json"):
            raw = raw[4:].strip()

    try:
        #data = json.loads(raw)
        #validated = ClassificationResult(**data)
        return {"ok": True,  "raw": raw}
    except (json.JSONDecodeError, ValidationError) as e:
        return {"ok": False, "error": str(e), "raw": raw}


print("привет")
if __name__ == "__main__":
    text = input("Введите текст: ")
    print(text)
    result = classify_structured(text)
    print(result)

