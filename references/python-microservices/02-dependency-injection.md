# FastAPI Dependency Injection — Reference Guide

## Core Concept

`Depends()` creates a **dependency graph** that FastAPI resolves per-request. Each dependency runs once per request (cached), supports cleanup via `yield`, and can depend on other dependencies.

## Three Dependency Patterns

### 1. Callable Dependency (Stateless)
```python
async def get_current_user(token: str = Header(...)):
    user = await verify_token(token)
    if not user:
        raise HTTPException(status_code=401)
    return user

@app.get("/me")
async def read_me(user: User = Depends(get_current_user)):
    return user
```

### 2. Class Dependency (Stateful, Configurable)
```python
class Pagination:
    def __init__(self, skip: int = Query(0), limit: int = Query(100)):
        self.skip = skip
        self.limit = limit

@app.get("/items")
async def list_items(pag: Pagination = Depends()):
    return query_items(skip=pag.skip, limit=pag.limit)
```

### 3. Factory with `@lru_cache` (Singleton per Process) — Settings Pattern
```python
from functools import lru_cache
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    database_url: str
    redis_url: str
    api_key: str

    class Config:
        env_file = ".env"

@lru_cache
def get_settings() -> Settings:
    return Settings()

@app.get("/info")
async def info(settings: Settings = Depends(get_settings)):
    return {"db": settings.database_url}
```

## Yield Dependencies — Resource Lifecycle

Dependencies can act as **context managers** with cleanup:

```python
from fastapi import Depends

async def get_db():
    db = DBSession()             # startup
    try:
        yield db                 # injected into route
    finally:
        db.close()               # cleanup after response

@app.post("/users")
async def create_user(db: DBSession = Depends(get_db)):
    ...
```

## Dependency Caching

Dependencies called **multiple times** in the same request tree run **once**:

```python
async def verify_user(token: str = Header(...)):
    return await decode_token(token)

async def get_user(user: User = Depends(verify_user)):
    return await fetch_user(user.id)

@app.get("/items")
async def list_items(
    user: User = Depends(verify_user),   # runs first
    user_profile: Profile = Depends(get_user),  # reuses verify_user result
):
    pass  # verify_user runs exactly once per request
```

## Global Dependencies

```python
from fastapi import FastAPI

app = FastAPI(dependencies=[Depends(verify_api_key)])

@app.get("/public")
async def public():          # still protected by api_key
    return {"ok": True}

@app.get("/admin", dependencies=[Depends(require_admin_role)])
async def admin_only():
    return {"secret": "data"}
```

## Interview Tip

The senior answer: *"Depends is not just DI — it's a scoped resource lifecycle manager. I use yield dependencies for DB sessions, HTTP clients, and any resource that needs setup+teardown. I use `@lru_cache` for config singletons, and I never use global variables for per-request data."*
