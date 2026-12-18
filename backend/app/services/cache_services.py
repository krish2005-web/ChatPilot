
import hashlib

from app.core.redis_client import redis_client


CACHE_TTL = 600


def create_cache_key(user_id: int, document_id: int, question: str):

    question = " ".join(question.lower().split())

    question_hash = hashlib.sha256(
        question.encode()
    ).hexdigest()

    return f"chatpilot:answer:v1:user:{user_id}:doc:{document_id}:{question_hash}"


def get_cached_answer(user_id: int, document_id: int, question: str):

    key = create_cache_key(user_id, document_id, question)

    return redis_client.get(key)


def set_cached_answer(user_id: int, document_id: int, question: str, answer: str):

    key = create_cache_key(user_id, document_id, question)

    redis_client.set(key, answer, ex=CACHE_TTL)


                                               
def delete_document_cache(user_id: int, document_id: int):

    pattern = f"chatpilot:answer:v1:user:{user_id}:doc:{document_id}:*"

    keys = list(redis_client.scan_iter(match=pattern))

    if keys:
        redis_client.delete(*keys)

    return len(keys)
