
from app.services.cloudflare_ai import rerank_texts


def rerank_chunks(question: str, chunks):

    if not chunks:
        return []

    results = rerank_texts(
        question,
        [chunk.content for chunk in chunks]
    )

    ranked_chunks = sorted(
        [
            (float(result["score"]), chunks[int(result["id"])])
            for result in results
        ],
        key=lambda item: item[0],
        reverse=True
    )

    return [
        chunk
        for score, chunk in ranked_chunks[:3]
    ]
