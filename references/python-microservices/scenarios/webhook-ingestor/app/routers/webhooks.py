from __future__ import annotations

from functools import lru_cache

import redis.asyncio as redis
from fastapi import APIRouter, Depends, Request, Response

from app.config import Settings
from app.dependencies.redis import get_redis
from app.models.events import Provider
from app.models.providers.stripe import StripeEvent
from app.services.auth import verify_stripe_signature
from app.services.enricher import enrich
from app.services.normalizer import stripe_to_event
from app.services.publisher import publish

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@lru_cache
def get_settings() -> Settings:
    return Settings()


@router.post("/stripe")
async def handle_stripe(
    request: Request,
    _auth_ok: None = Depends(verify_stripe_signature),
    r: redis.Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> Response:
    body = await request.json()
    stripe_event = StripeEvent(**body)
    event = stripe_to_event(stripe_event)
    event = await enrich(event, r)
    await publish(event, settings)
    return Response(status_code=202)


@router.post("/github")
async def handle_github(
    request: Request,
    _auth_ok: None = Depends(verify_stripe_signature),
    r: redis.Redis = Depends(get_redis),
    settings: Settings = Depends(get_settings),
) -> Response:
    body = await request.json()
    event_type = request.headers.get("x-github-event", "unknown")
    event = WebhookEvent(
        idempotency_key=request.headers.get("x-github-delivery", ""),
        provider=Provider.GITHUB,
        event_type=event_type,
        source_id=body.get("repository", {}).get("id", ""),
        payload=body,
    )
    event = await enrich(event, r)
    await publish(event, settings)
    return Response(status_code=202)
