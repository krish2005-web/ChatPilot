from tavily import TavilyClient
from app.core.config import settings


client = TavilyClient(
    api_key=settings.tavily_api_key
)


def search_web(query: str):

    response = client.search(
        query=query,
        max_results=5
    )

    results = []

    for item in response["results"]:

        results.append({
            "title": item["title"],
            "url": item["url"],
            "content": item["content"]
        })

    return results