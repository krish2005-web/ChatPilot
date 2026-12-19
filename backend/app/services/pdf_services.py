
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.documents import Document
from app.models.documents_chunk import DocumentChunk
from app.services.cloudflare_ai import embed_query


def search_similar_chunks(
    db: Session,
    user_id: int,
    document_id: int,
    question: str
):

    query_embedding = embed_query(question)

    results = (
        db.query(DocumentChunk)
        .join(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_id
        )
        .order_by(
            DocumentChunk.embedding.cosine_distance(query_embedding)
        )
        .limit(3)
        .all()
    )

    return results


def search_hybrid_chunks(
    db: Session,
    user_id: int,
    document_id: int,
    question: str
):

    question_embedding = embed_query(question)

    vector_results = (
        db.query(DocumentChunk)
        .join(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_id
        )
        .order_by(
            DocumentChunk.embedding.cosine_distance(question_embedding)
        )
        .limit(10)
        .all()
    )

    search_query = func.websearch_to_tsquery("english", question)

    text_vector = func.to_tsvector(
        "english",
        DocumentChunk.content
    )

    keyword_results = (
        db.query(DocumentChunk)
        .join(Document)
        .filter(
            Document.id == document_id,
            Document.user_id == user_id,
            text_vector.op("@@")(search_query)
        )
        .order_by(
            func.ts_rank_cd(text_vector, search_query).desc()
        )
        .limit(10)
        .all()
    )

    scores = {}
    chunks = {}

    for rank, chunk in enumerate(vector_results, start=1):
        chunks[chunk.id] = chunk
        scores[chunk.id] = scores.get(chunk.id, 0) + 1 / (60 + rank)

    for rank, chunk in enumerate(keyword_results, start=1):
        chunks[chunk.id] = chunk
        scores[chunk.id] = scores.get(chunk.id, 0) + 1 / (60 + rank)

    sorted_ids = sorted(
        scores,
        key=scores.get,
        reverse=True
    )

    return [chunks[chunk_id] for chunk_id in sorted_ids[:10]]
