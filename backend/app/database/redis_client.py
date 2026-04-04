"""
redis_client.py — Async Redis cache using aioredis
"""

import os
from typing import Optional
import aioredis

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
_redis: Optional[aioredis.Redis] = None


async def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = await aioredis.from_url(REDIS_URL, decode_responses=True)
    return _redis


async def get_cached(key: str) -> Optional[str]:
    r = await get_redis()
    return await r.get(key)


async def set_cached(key: str, value: str, ttl: int = 600) -> None:
    r = await get_redis()
    await r.setex(key, ttl, value)


async def invalidate(key: str) -> None:
    r = await get_redis()
    await r.delete(key)
