from sentence_transformers import CrossEncoder


reranker = CrossEncoder(
    "cross-encoder/ms-marco-MiniLM-L-6-v2"
)


def rerank_chunks(question: str, chunks):

    if not chunks:
        return []

    pairs = []

    for chunk in chunks:
        pairs.append((question, chunk.content))

    scores = reranker.predict(pairs)

    ranked_chunks = sorted(
        zip(scores, chunks),
        key=lambda item: float(item[0]),
        reverse=True
    )

    return [
        chunk
        for score, chunk in ranked_chunks[:3]
    ]