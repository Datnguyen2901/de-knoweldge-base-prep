# Health Checks & Graceful Shutdown — Reference Guide

## Production Health Check Endpoint

```python
import time
from fastapi import FastAPI, Response
from pydantic import BaseModel
import redis.asyncio as redis

app = FastAPI()

class HealthStatus(BaseModel):
    status: str
    version: str
    checks: dict
    uptime_seconds: float

_start_time = time.time()

@app.get("/health", status_code=200)
async def health():
    # Dependency checks
    db_ok = await check_database()
    redis_ok = await check_redis()

    all_ok = db_ok and redis_ok
    status_code = 200 if all_ok else 503

    return Response(
        content=HealthStatus(
            status="healthy" if all_ok else "degraded",
            version="1.2.3",
            checks={"database": db_ok, "redis": redis_ok},
            uptime_seconds=time.time() - _start_time,
        ).model_dump_json(),
        status_code=status_code,
        media_type="application/json",
    )
```

## Readiness vs Liveness (Kubernetes)

```python
@app.get("/ready")   # Readiness probe — is the service ready to serve?
async def ready():
    """Returns 200 only when all downstream dependencies are connected."""
    if not await can_connect_db():
        return Response(status_code=503)
    return Response(status_code=200)

@app.get("/live")    # Liveness probe — is the process alive?
async def live():
    """Returns 200 always. If the process is running, this succeeds."""
    return Response(status_code=200)
```

## Graceful Shutdown with Lifespan

```python
from contextlib import asynccontextmanager
import redis.asynced as redis
import signal

redis_pool: redis.Redis | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global redis_pool
    redis_pool = redis.ConnectionPool(
        host="localhost", port=6379, max_connections=20
    )
    app.state.redis_pool = redis_pool
    yield
    # Shutdown
    await redis_pool.disconnect(inuse_connections=True)
    print("redis pool closed")

app = FastAPI(lifespan=lifespan)
```

## SIGTERM Handler — Stop Accepting, Drain In-Flight

```python
import asyncio
import signal

_shutdown_event = asyncio.Event()

def handle_sigterm():
    _shutdown_event.set()

signal.signal(signal.SIGTERM, lambda sig, frame: handle_sigterm())

async def drain_and_exit():
    await _shutdown_event.wait()
    print("SIGTERM received — stopping new requests")
    # The server stops accepting — existing requests finish naturally
    raise SystemExit(0)

@app.on_event("startup")
async def start_drain_watcher():
    asyncio.create_task(drain_and_exit())
```

## Interview Tip

The senior answer: *"A /health endpoint that doesn't check actual dependencies is worse than no health endpoint — it gives false confidence. I always check DB, cache, and critical external services. And I never trust a container orchestrator to handle shutdown — I catch SIGTERM, set a readiness-fail flag, wait for the load balancer to drain, then close connections."*
