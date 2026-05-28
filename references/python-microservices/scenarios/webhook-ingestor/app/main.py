from __future__ import annotations

import signal
from contextlib import asynccontextmanager
from functools import lru_cache

from fastapi import FastAPI

from app.config import Settings
from app.dependencies.redis import close_pool, init_pool
from app.routers.health import router as health_router
from app.routers.webhooks import router as webhook_router

_shutting_down = False


def handle_sigterm(*args) -> None:
    global _shutting_down
    _shutting_down = True


signal.signal(signal.SIGTERM, handle_sigterm)


@lru_cache
def get_settings() -> Settings:
    return Settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    init_pool(settings)
    yield
    await close_pool()


app = FastAPI(
    title="webhook-ingestor",
    version=get_settings().version,
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(webhook_router)


@app.middleware("http")
async def drain_middleware(request, call_next):
    if _shutting_down:
        from fastapi.responses import Response
        return Response(status_code=503, content="shutting down")
    return await call_next(request)
