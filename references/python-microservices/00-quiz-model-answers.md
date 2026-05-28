# Phase 1 Quiz — Senior-Level Model Answers

## Q1: `async def` vs `def` in FastAPI route handlers

**Senior answer:**

`async def` runs directly on the event loop. `def` is wrapped in `run_in_executor` and dispatched to a threadpool. The decision is purely about **I/O library compatibility**:

- Use **`async def`** when every I/O call in the handler is natively async (`httpx.AsyncClient`, `asyncpg`, `aioboto3`, `aiofiles`).
- Use **`def`** when any I/O call uses a synchronous library (`requests`, `boto3`, `redis-py`, SQLAlchemy sync session). FastAPI runs it in a threadpool so it doesn't block the event loop.

The worst mistake is wrapping a sync call in an `async def` without `run_in_executor` — you block the event loop and stall every other concurrent request on that worker.

## Q2: How `Depends()` works vs `BackgroundTasks`

**Senior answer:**

`Depends()` implements a **scoped dependency injection container** per request. It resolves lazily at call time, caches results within the same request graph (same dependency called N times runs once), and supports **yield-based lifecycle** — open resource, yield to handler, close on teardown.

`BackgroundTasks` is not a DI mechanism — it's a **post-response task queue**. The callable runs after the HTTP response is sent, in the same event loop or threadpool. It's for fire-and-forget work like sending emails, logging to an external system, or triggering a webhook — not for resources the handler needs during the request.

Key difference: `Depends` controls the **request lifecycle** (setup → inject → teardown). `BackgroundTasks` controls the **response lifecycle** (response sent → run task). They solve different problems.

## Q3: Redis connection pool singleton

**Senior answer:**

Each connection pool manages N TCP connections to Redis. If every handler creates its own pool, you leak sockets and hit the Redis `maxclients` limit. The fix is a **single pool shared across the application lifecycle**:

```python
from contextlib import asynccontextmanager
import redis.asyncio as redis

_pool: redis.ConnectionPool | None = None

@asynccontextmanager
async def lifespan(app):
    global _pool
    _pool = redis.ConnectionPool(
        host="localhost", port=6379, max_connections=20
    )
    yield
    await _pool.disconnect(inuse_connections=True)

async def get_redis() -> redis.Redis:
    return redis.Redis(connection_pool=_pool)

app = FastAPI(lifespan=lifespan)

@app.get("/items")
async def get_items(r: redis.Redis = Depends(get_redis)):
    ...
```

The pool is created at startup, injected via a dependency, and cleaned up on shutdown. No per-request overhead, no connection leaks.

## Q4: Preventing silent crashes behind a load balancer

**Senior answer:**

Three layers of defense:

1. **Process manager** — Run the app under gunicorn (or supervisor/tini in containers). If the process exits, the process manager restarts it. Never run `uvicorn` directly in production without a supervisor.

2. **Health check endpoint with dependency verification** — The `/health` endpoint actually checks DB, Redis, and SQS connectivity. Returns `200` only when all are reachable, `503` when degraded. The load balancer is configured to use this as a **readiness probe** and stops routing when it returns non-2xx.

3. **Graceful shutdown** — Catch `SIGTERM`, set a readiness-fail flag so the LB drains in-flight requests, wait for active requests to complete (up to a timeout), then close connections and exit. Without this, the LB still has the instance in its pool while it's shutting down.

```python
import signal

_shutting_down = False

def handle_sigterm(*args):
    global _shutting_down
    _shutting_down = True

signal.signal(signal.SIGTERM, handle_sigterm)

@app.get("/health")
async def health():
    if _shutting_down:
        return Response(status_code=503)
    # ... actual checks ...
```

## Q5: `@lru_cache` on `get_settings()`

**Senior answer:**

`@lru_cache` memoizes the return value of `get_settings()` — the `Settings()` object is constructed once and returned from cache on every subsequent call. Since `Settings()` reads environment variables and `.env` files (disk I/O at import/construction time), this avoids paying that cost on every request.

In the FastAPI dependency pattern `Depends(get_settings)`, this means the settings object is a **process-level singleton**. Every request gets the same instance.

The tradeoff: settings cannot change at runtime. If you need runtime-reloadable config (e.g., feature flags), use a different mechanism — a watcher thread that invalidates the cache, or a dedicated config service.
