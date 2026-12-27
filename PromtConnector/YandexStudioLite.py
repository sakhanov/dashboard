import os
import sys
import re
import json
import base64
import requests
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime

FOLDER_ID = "b1gbdaggebe7rvlvmp3m"
GPT_URL = "https://llm.api.cloud.yandex.net/foundationModels/v1/completion"
SEARCH_URL = "https://searchapi.api.cloud.yandex.net/v2/web/search"
MODEL = "yandexgpt-lite"  # подставляется вместо [MODEL] в файле
MODEL = "yandexgpt"
API_KEY = os.environ["YC_API_KEY"]

DEFAULT_QUERIES = [
    "платежный баланс России счет текущих операций профицит",
    "доходность коротких длинных ОФЗ динамика на этой неделе",
    "индекс Московской биржи лидеры роста падения за неделю причины",
    "недельная инфляция Россия Росстат, ожидания инфляции населения инфлометры",
    "индекс жилой недвижимости Домклик динамика",
    "курс доллара к рублю прогноз на неделю аналитики",
    "курс биткоина золото нефть Brent сейчас",
]


def load_queries(prompt_file: Path) -> list:
    """Читает запросы из файла *.queries.json рядом с промптом.
    Если файла нет — берёт список по умолчанию."""
    queries_file = prompt_file.with_name(prompt_file.stem + ".queries.json")
    if queries_file.exists():
        queries = json.loads(queries_file.read_text(encoding="utf-8"))
        if isinstance(queries, list) and queries:
            return queries
        print(f"Внимание: {queries_file} пуст или не список — беру DEFAULT_QUERIES")
    else:
        print(f"Файл {queries_file} не найден — беру DEFAULT_QUERIES")
    return DEFAULT_QUERIES

def web_search(query: str, limit: int = 5) -> str:
    """Один запрос в Yandex Search API v2, на выходе — текстовый блок со сниппетами."""
    payload = {
        "query": {"searchType": "SEARCH_TYPE_RU", "queryText": query},
        "folderId": FOLDER_ID,
        "responseFormat": "FORMAT_XML",
        "groupMode": "GROUP_MODE_FLAT",
        "groupsOnPage": limit,
    }
    resp = requests.post(
        SEARCH_URL,
        headers={"Authorization": f"Api-Key {API_KEY}"},
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    raw = base64.b64decode(resp.json()["rawData"]).decode("utf-8")
    root = ET.fromstring(raw)

    chunks = []
    for i, doc in enumerate(root.iter("doc"), 1):
        title = (doc.findtext("title") or "").strip()
        title = re.sub(r"<[^>]+>", "", title)  # убираем разметку <hlword> из заголовка
        url = (doc.findtext("url") or "").strip()
        modtime = (doc.findtext("modtime") or "").strip()
        # текст пассажей собираем через itertext — он тянет и текст внутри <hlword>
        passages = " ".join(
            "".join(p.itertext()).strip() for p in doc.findall("passages/passage")
        ).strip()
        # extended-text из properties часто содержит самую полезную выжимку
        ext = (doc.findtext("properties/extended-text") or "").strip()
        snippet = (passages + " " + ext).strip()[:600]
        if not snippet:
            continue
        chunks.append(f"[{i}] {title}\nURL: {url}\nОбновлено: {modtime}\n{snippet}")
    return "\n\n".join(chunks)


def web_search1(query: str, limit: int = 8) -> str:
    """Один запрос в Yandex Search API v2, на выходе — текстовый блок со сниппетами."""
    payload = {
        "query": {"searchType": "SEARCH_TYPE_RU", "queryText": query},
        "folderId": FOLDER_ID,
        "responseFormat": "FORMAT_XML",
        "groupMode": "GROUP_MODE_FLAT",
        "groupsOnPage": limit,
    }
    resp = requests.post(
        SEARCH_URL,
        headers={"Authorization": f"Api-Key {API_KEY}"},
        json=payload,
        timeout=30,
    )
    resp.raise_for_status()
    raw = base64.b64decode(resp.json()["rawData"]).decode("utf-8")
    root = ET.fromstring(raw)

    chunks = []
    for i, group in enumerate(root.iter("group"), 1):
        title = (group.findtext("docname") or "").strip()
        url = (group.findtext("url") or "").strip()
        modtime = (group.findtext("modtime") or "").strip()
        snippet = " ".join((p.text or "") for p in group.iter("passage")).strip()
        chunks.append(f"[{i}] {title}\nURL: {url}\nОбновлено: {modtime}\n{snippet}")
    return "\n\n".join(chunks)


def build_search_context(queries: list) -> str:
    """Прогоняет список запросов и склеивает всё в один блок для промпта."""
    blocks = []
    for q in queries:
        try:
            blocks.append(f"### Запрос: «{q}»\n{web_search(q)}")
        except Exception as e:
            # поиск по одному пункту не должен ронять весь отчёт
            blocks.append(f"### Запрос: «{q}»\nПоиск не удался: {e}")
    return "\n\n".join(blocks)


def YandexStudioLite(body: str, queries: list) -> dict:
    now = datetime.now()

    # 1. Подставляем плейсхолдеры прямо в текст шаблона — файл остаётся нетронутым
    body = body.replace("[FOLDER_ID]", FOLDER_ID)
    body = body.replace("[MODEL]", MODEL)
    body = body.replace("[NOW]", now.strftime("%Y-%m-%d"))

    payload = json.loads(body)
    payload["folderId"] = FOLDER_ID
    payload["modelUri"] = f"gpt://{FOLDER_ID}/{MODEL}/latest"

    # 2. Контекст из поиска доклеиваем к последнему сообщению user
    user_msgs = [m for m in payload["messages"] if m["role"] == "user"]
    user_msgs[-1]["text"] += (
        "\n\nАктуальные данные из веб-поиска на "
        f"{now.strftime('%Y-%m-%d')} (используй их и указывай даты; "
        "чего нет в данных — не выдумывай, прямо сообщи об отсутствии):\n"
        f"{build_search_context(queries)}"
    )

    # 3. Отправляем запрос
    resp = requests.post(
        GPT_URL,
        headers={
            "Authorization": f"Api-Key {API_KEY}",
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=180,
    )

    if not resp.ok:
        print("=== ОШИБКА GPT API ===")
        print("Статус:", resp.status_code)
        print(resp.text[:2000])
        resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    print("привет")
    base_dir = Path(__file__).parent
    promt = base_dir.parent / "Shema" / "marketRussiaView.json"

    body = promt.read_text(encoding="utf-8")
    queries = load_queries(promt)

    result = YandexStudioLite(body, queries)
    print(result["result"]["alternatives"][0]["message"]["text"])
"""
payload = {
    "query": {"searchType": "SEARCH_TYPE_RU", "queryText": "курс доллара к рублю"},
    "folderId": FOLDER_ID,
    "responseFormat": "FORMAT_XML",
    "groupMode": "GROUP_MODE_FLAT",
    "groupsOnPage": 3,
}
r = requests.post(SEARCH_URL, headers={"Authorization": f"Api-Key {API_KEY}"},
                  json=payload, timeout=30)
print("Статус:", r.status_code)
print("Тело ответа:", r.text[:500])
if r.ok:
    decoded = base64.b64decode(r.json()["rawData"]).decode("utf-8")
    print("=== ДЕКОДИРОВАННЫЙ XML (первые 3000 символов) ===")
    print(decoded[:3000])
sys.exit(0)
"""
