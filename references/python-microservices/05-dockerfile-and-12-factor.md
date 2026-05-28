# Dockerfile & 12-Factor App — Reference Guide

## Multi-Stage Dockerfile

```dockerfile
# Stage 1: Build dependencies
FROM python:3.12-slim AS builder

WORKDIR /app
COPY requirements.txt .

RUN pip install --no-cache-dir --user -r requirements.txt

# Stage 2: Runtime
FROM python:3.12-slim AS runtime

WORKDIR /app

# Install only runtime system deps (no build tools)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only the installed packages from builder
COPY --from=builder /root/.local /root/.local

ENV PATH=/root/.local/bin:$PATH

COPY app/ ./app/

# Non-root user
RUN useradd --create-home appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=3s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]
```

## docker-compose.yml

```yaml
version: "3.9"
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://user:pass@db:5432/app
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      db:
        condition: service_healthy
      redis:
        condition: service_started

  db:
    image: postgres:15
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: pass
      POSTGRES_DB: app
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U user"]
      interval: 5s
      timeout: 3s
      retries: 5

  redis:
    image: redis:7-alpine
```

## 12-Factor App Principles (Checklist for Interviews)

| Factor | Description | FastAPI Implementation |
|---|---|---|
| I. Codebase | One codebase, one app | Single git repo |
| II. Dependencies | Explicitly declare & isolate | `requirements.txt` + virtualenv |
| III. Config | Store config in environment | `pydantic-settings` / `.env` |
| IV. Backing services | Treat all services as attached resources | Connection strings via env vars |
| V. Build, release, run | Strictly separate stages | CI builds image → CD promotes tag |
| VI. Processes | App runs as stateless process(es) | No local disk state; use S3/Redis |
| VII. Port binding | Export HTTP by binding to a port | `uvicorn app.main:app --port $PORT` |
| VIII. Concurrency | Scale out via process model | `--workers N` & horizontal scaling |
| IX. Disposability | Fast startup + graceful shutdown | Lifespan handlers + SIGTERM |
| X. Dev/prod parity | Keep dev/staging/prod as similar as possible | Same Docker image promoted through envs |
| XI. Logs | Treat logs as event streams | JSON logging to stdout |
| XII. Admin processes | Run admin tasks as one-off processes | Alembic migrations, data scripts |

## Interview Tip

The senior answer: *"I use multi-stage builds to keep the image under 200MB — no build tools in prod. I run as non-root, I configure health checks, and I set memory limits. I never hardcode config — everything comes from environment variables via Pydantic settings."*
