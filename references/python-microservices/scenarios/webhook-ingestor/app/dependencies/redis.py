from __future__ import annotations

from typing import AsyncIterator

import redis.asyncio as redis

from app.config import Settings

_pool: redis.ConnectionPool | None = None


def init_pool(settings: Settings) -> None:
    global _pool
    _pool = redis.ConnectionPool.from_url(
        settings.redis_url, max_connections=20
    )


async def close_pool() -> None:
    if _pool:
        await _pool.disconnect(inuse_connections=True)


async def get_redis() -> AsyncIterator[redis.Redis]:
    yield redis.Redis(connection_pool=_pool)
