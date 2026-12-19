
import requests

from app.core.config import settings


BASE_URL = (
    f"https://api.cloudflare.com/client/v4/accounts/"
    f"{settings.cloudflare_account_id}/ai/run"
)

HEADERS = {
    "Authorization": f"Bearer {settings.cloudflare_api_token}",
    "Content-Type": "application/json"
}


def run_model(model: str, payload: dict):

    response = requests.post(
        f"{BASE_URL}/{model}",
        headers=HEADERS,
        json=payload,
        timeout=60
    )

    response.raise_for_status()

    result = response.json()

    if not result.get("success"):
        raise RuntimeError(result.get("errors"))

    return result["result"]


def embed_texts(texts: list[str]):

    if not texts:
        return []

    result = run_model(
        "@cf/baai/bge-small-en-v1.5",
        {"text": texts}
    )

    return result["data"]


def embed_query(text: str):

    return embed_texts([text])[0]


def rerank_texts(query: str, texts: list[str]):

    if not texts:
        return []

    contexts = [{"text": text} for text in texts]

    result = run_model(
        "@cf/baai/bge-reranker-base",
        {
            "query": query,
            "contexts": contexts
        }
    )

    return result["response"]
