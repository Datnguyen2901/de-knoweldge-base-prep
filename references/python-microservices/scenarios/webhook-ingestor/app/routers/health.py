from __future__ import annotations

import time
from functools import lru_cache

import redis.asyncio as redis
from fastapi import APIRouter, Depends, Response

from app.config import Settings

router = APIRouter(tags=["health"])

_start_time = time.time()


@lru_cache
def get_settings() -> Settings:
    return Settings()


@router.get("/health")
async def health(settings: Settings = Depends(get_settings)):
    resource_checks: dict[str, bool] = {}

    try:
        r = redis.Redis.from_url(settings.redis_url)
        await r.ping()
        resource_checks["redis"] = True
        await r.aclose()
    except Exception:
        resource_checks["redis"] = False

    all_ok = all(resource_checks.values())

    return Response(
        content=(
            '{"status":"'
            + ("healthy" if all_ok else "degraded")
            + '","version":"'
            + settings.version
            + '","uptime_seconds":'
            + str(round(time.time() - _start_time, 2))
            + ',"checks":'
            + str(resource_checks).replace("'", '"')
            + "}"
        ),
        media_type="application/json",
        status_code=200 if all_ok else 503,
    )
