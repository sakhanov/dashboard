import os

FOLDER_ID = "b1gbdaggebe7rvlvmp3m"          # из консоли
API_KEY = "" # тот самый ключ сервисного аккаунта
URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
MODEL = "yandexgpt-lite"         # для тестов: быстрее и дешевле



import os
import requests


body = {
    "modelUri": f"gpt://{FOLDER_ID}/yandexgpt-lite/latest",
    "completionOptions": {"temperature": 0.0, "maxTokens": 50},
    "messages": [{"role": "user", "text": "Скажи одно слово: работает"}],
}
resp = requests.post(
    URL,
    headers={"Authorization": f"Api-Key {API_KEY}", "Content-Type": "application/json"},
    json=body,
    timeout=30,
)
print(resp.status_code)
print(resp.json())
print(resp.json()["result"]["alternatives"][0]["message"]["text"])
