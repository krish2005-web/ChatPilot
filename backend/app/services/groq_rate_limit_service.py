
import math
import time
import uuid
import logging

from redis.exceptions import RedisError

from app.core.redis_client import redis_client


logger = logging.getLogger(__name__)

                                         
MAX_TOKENS_PER_MINUTE = 6000
MAX_REQUESTS_PER_MINUTE = 8
WINDOW_SECONDS = 60

EVENTS_KEY = "chatpilot:groq:rate_limit:events"
TOKENS_KEY = "chatpilot:groq:rate_limit:tokens"


                                                  
RATE_LIMIT_SCRIPT = """
local now = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local requested_tokens = tonumber(ARGV[3])
local max_tokens = tonumber(ARGV[4])
local max_requests = tonumber(ARGV[5])
local request_id = ARGV[6]

local expired = redis.call(
    "ZRANGEBYSCORE",
    KEYS[1],
    "-inf",
    now - window
)

for _, id in ipairs(expired) do
    redis.call("HDEL", KEYS[2], id)
end

redis.call(
    "ZREMRANGEBYSCORE",
    KEYS[1],
    "-inf",
    now - window
)

local current_tokens = 0
local values = redis.call("HVALS", KEYS[2])

for _, value in ipairs(values) do
    current_tokens = current_tokens + tonumber(value)
end

local current_requests = redis.call("ZCARD", KEYS[1])

if current_tokens + requested_tokens > max_tokens
or current_requests + 1 > max_requests then

    local oldest = redis.call(
        "ZRANGE",
        KEYS[1],
        0,
        0,
        "WITHSCORES"
    )

    local wait_time = 1

    if #oldest >= 2 then
        wait_time = tonumber(oldest[2]) + window - now
    end

    if wait_time < 0.2 then
        wait_time = 0.2
    end

    return {0, wait_time}
end

redis.call("ZADD", KEYS[1], now, request_id)
redis.call("HSET", KEYS[2], request_id, requested_tokens)

redis.call("EXPIRE", KEYS[1], window * 2)
redis.call("EXPIRE", KEYS[2], window * 2)

return {1, 0}
"""


def estimate_tokens(prompt: str, output_tokens: int):

                                           
    input_tokens = math.ceil(len(prompt) / 3)

    return math.ceil(input_tokens * 1.15) + output_tokens


def wait_for_groq_capacity(prompt: str, output_tokens: int):

    requested_tokens = estimate_tokens(prompt, output_tokens)

    if requested_tokens > MAX_TOKENS_PER_MINUTE:
        raise ValueError(
            "Prompt is too large for the current Groq token budget."
        )

    deadline = time.monotonic() + 65

    while True:

        request_id = uuid.uuid4().hex

        try:
            result = redis_client.eval(
                RATE_LIMIT_SCRIPT,
                2,
                EVENTS_KEY,
                TOKENS_KEY,
                time.time(),
                WINDOW_SECONDS,
                requested_tokens,
                MAX_TOKENS_PER_MINUTE,
                MAX_REQUESTS_PER_MINUTE,
                request_id
            )

        except RedisError as e:
            logger.exception("Groq rate limiter Redis error")
            raise RuntimeError("Groq rate limiter is unavailable") from e

        allowed = int(result[0]) == 1

        if allowed:
            return requested_tokens

        wait_time = float(result[1])

        if time.monotonic() + wait_time > deadline:
            raise RuntimeError(
                "Groq quota is busy. Please try again shortly."
            )

        logger.info(
            "Groq quota reached. Waiting %.2f seconds.",
            wait_time
        )

        time.sleep(wait_time + 0.2)
