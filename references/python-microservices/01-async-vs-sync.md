# Async vs Sync in FastAPI — Reference Guide

## Core Rule

| Route Handler | Runs On | Use When |
|---|---|---|
| `async def` | Event loop (main thread) | Your dependencies are native async (`httpx.AsyncClient`, `asyncpg`, `aioboto3`, `aiofiles`) |
| `def` | Threadpool executor (separate thread) | Your dependencies are synchronous (`requests`, `sqlalchemy` sync, `boto3` sync, `redis-py`) |

## Why NOT Wrap Sync in async?

❌ **Bad:**
```python
@app.get("/items")
async def get_items():
    result = requests.get("http://api.example.com/items")  # blocks the event loop!
    return result.json()
```

✅ **Good — let FastAPI handle it:**
```python
@app.get("/items")
def get_items():
    result = requests.get("http://api.example.com/items")  # runs in threadpool
    return result.json()
```

✅ **Good — or use native async:**
```python
@app.get("/items")
async def get_items():
    async with httpx.AsyncClient() as client:
        result = await client.get("http://api.example.com/items")
    return result.json()
```

## Mixed Dependencies — The Pattern

```python
@app.get("/users/{user_id}")
async def get_user(user_id: str, db: Session = Depends(get_db)):  # sync dep, async route
    ...
```
FastAPI runs sync dependencies in the threadpool automatically when called from an async route.

## The "Sync DB + Async HTTP" Dilemma

If your endpoint needs both a sync DB call and an async HTTP call, use `run_in_executor`:

```python
import asyncio
from concurrent.futures import ThreadPoolExecutor

@app.get("/hybrid")
async def hybrid():
    # Sync DB call offloaded to threadpool
    loop = asyncio.get_event_loop()
    user = await loop.run_in_executor(None, db_query, user_id)

    # Native async HTTP call
    async with httpx.AsyncClient() as client:
        data = await client.get("http://api/users")

    return {"user": user, "data": data.json()}
```

## Interview Tip

The senior answer is: *"I default to `def` unless I know every I/O call in the chain is async-native. Blocking the event loop with a sync call in an `async def` route is one of the most common performance bugs in FastAPI."*
