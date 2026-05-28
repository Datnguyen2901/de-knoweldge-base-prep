# Testing FastAPI Microservices — Reference Guide

## Project Structure

```
app/
  main.py
  dependencies.py
  models.py
  routers/
    items.py
tests/
  conftest.py          # shared fixtures
  test_items.py        # unit tests
  test_integration.py  # integration
```

## conftest.py — Async Client Fixture

```python
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app

@pytest.fixture
def client():
    """Sync test client for def routes."""
    from fastapi.testclient import TestClient
    with TestClient(app) as c:
        yield c

@pytest.fixture
async def async_client():
    """Async test client for async routes."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
```

## Unit Test — Mock Dependencies

```python
import pytest
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_get_item_returns_200(async_client):
    item_data = {"id": "1", "name": "test"}

    with patch("app.routers.items.fetch_item", new=AsyncMock(return_value=item_data)):
        response = await async_client.get("/items/1")

    assert response.status_code == 200
    assert response.json()["name"] == "test"


@pytest.mark.asyncio
async def test_get_item_not_found(async_client):
    with patch("app.routers.items.fetch_item", new=AsyncMock(return_value=None)):
        response = await async_client.get("/items/999")

    assert response.status_code == 404
```

## Dependency Override Fixture

```python
from app.dependencies import get_settings

@pytest.fixture
def test_settings():
    class TestSettings:
        database_url = "sqlite:///:memory:"
        redis_url = ""
        api_key = "test-key"
    return TestSettings()

@pytest.fixture(autouse=True)
def override_settings(test_settings):
    app.dependency_overrides[get_settings] = lambda: test_settings
    yield
    app.dependency_overrides.clear()
```

## Integration Test — Real DB (Testcontainers)

```python
import pytest
from testcontainers.postgres import PostgresContainer

@pytest.fixture(scope="session")
def postgres():
    with PostgresContainer("postgres:15") as pg:
        yield pg

@pytest.fixture
async def db_session(postgres):
    from sqlalchemy.ext.asyncio import create_async_engine
    engine = create_async_engine(postgres.get_connection_url())
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with AsyncSession(engine) as session:
        yield session
```

## Test Multi-Status Endpoints

```python
@pytest.mark.asyncio
async def test_health_degraded(async_client):
    """Health endpoint should return 503 when DB is down."""
    with patch("app.main.check_database", return_value=False):
        response = await async_client.get("/health")

    assert response.status_code == 503
    assert response.json()["status"] == "degraded"
```

## Rate Limit Middleware Test

```python
@pytest.mark.asyncio
async def test_rate_limit_exceeded(async_client):
    for _ in range(10):
        response = await async_client.get("/items/1")
        assert response.status_code == 200

    response = await async_client.get("/items/1")
    assert response.status_code == 429
```

## Interview Tip

The senior answer: *"I write tests for the contract, not the implementation. Every endpoint gets a happy-path test, a 4xx test, and a 5xx test. I use dependency overrides for isolation and Testcontainers for real-DB integration tests. I never test a mock — I test the real behavior."*
