
from redisvl.extensions.cache.llm import SemanticCache
from redisvl.utils.vectorize import HFTextVectorizer
from redisvl.query.filter import Tag

from app.core.config import settings


                    
vectorizer = HFTextVectorizer(
    model="sentence-transformers/all-MiniLM-L6-v2"
)


                          
semantic_cache = SemanticCache(
    name="chatpilot_semantic_cache",
    redis_url=settings.redis_url,
    vectorizer=vectorizer,
    distance_threshold=0.2,
    ttl=1800,
    filterable_fields=[
        {"name": "user_id", "type": "tag"},
        {"name": "document_id", "type": "tag"}
    ]
)


                                 
def get_semantic_answer(user_id: int, document_id: int, question: str):

    filters = (
        (Tag("user_id") == str(user_id))
        & (Tag("document_id") == str(document_id))
    )

    results = semantic_cache.check(
        prompt=question,
        filter_expression=filters,
        return_fields=["response"]
    )

    if results:
        return results[0]["response"]

    return None


                             
def save_semantic_answer(
    user_id: int,
    document_id: int,
    question: str,
    answer: str
):

    semantic_cache.store(
        prompt=question,
        response=answer,
        filters={
            "user_id": str(user_id),
            "document_id": str(document_id)
        }
    )


                                                 
def delete_semantic_document_cache(user_id: int, document_id: int):

    filters = (
        (Tag("user_id") == str(user_id))
        & (Tag("document_id") == str(document_id))
    )

    result = semantic_cache.index.drop_by_filter(
        filter_expression=filters
    )

    if not result.completed:
        raise RuntimeError("Semantic cache cleanup was incomplete")

    return result.processed
