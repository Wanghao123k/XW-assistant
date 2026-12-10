from hashlib import sha256
from secrets import token_urlsafe

from redis import Redis

from backend.core.config import SESSION_KEY_PREFIX, SESSION_TTL_SECONDS


def session_key(token: str) -> str:
    return SESSION_KEY_PREFIX + sha256(token.encode("utf-8")).hexdigest()


def create_session(redis: Redis, user_id: int) -> str:
    token = token_urlsafe(32)
    redis.set(session_key(token), user_id, ex=SESSION_TTL_SECONDS)
    return token


def get_session_user_id(redis: Redis, token: str) -> int | None:
    user_id = redis.get(session_key(token))
    return int(user_id) if user_id is not None else None


def delete_session(redis: Redis, token: str) -> None:
    redis.delete(session_key(token))
