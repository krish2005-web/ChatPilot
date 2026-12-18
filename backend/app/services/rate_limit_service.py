
import hashlib

from fastapi import HTTPException, Request
from redis.exceptions import RedisError

from app.core.redis_client import redis_client


RATE_LIMIT_SCRIPT = """
local count = redis.call("INCR", KEYS[1])

if count == 1 then
    redis.call("EXPIRE", KEYS[1], ARGV[1])
end

local ttl = redis.call("TTL", KEYS[1])

return {count, ttl}
"""


def apply_rate_limit(key: str, limit: int, window_seconds: int):

    try:
        count, remaining_time = redis_client.eval(
            RATE_LIMIT_SCRIPT,
            1,
            key,
            window_seconds
        )

    except RedisError:
        raise HTTPException(
            status_code=503,
            detail="Rate limiting service unavailable"
        )

    if count > limit:
        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={
                "Retry-After": str(max(remaining_time, 1))
            }
        )

    return count


def enforce_rate_limit(
    user_id: int,
    action: str,
    limit: int,
    window_seconds: int
):

    key = f"chatpilot:rate_limit:{action}:user:{user_id}"

    return apply_rate_limit(key, limit, window_seconds)


def enforce_ip_rate_limit(
    request: Request,
    action: str,
    limit: int,
    window_seconds: int
):

    if request.client is None:
        raise HTTPException(
            status_code=503,
            detail="Unable to identify client"
        )

    client_ip = request.client.host

    ip_hash = hashlib.sha256(
        client_ip.encode()
    ).hexdigest()

    key = f"chatpilot:rate_limit:{action}:ip:{ip_hash}"

    return apply_rate_limit(key, limit, window_seconds)
