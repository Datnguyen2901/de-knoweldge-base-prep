import json

import redis.asyncio as redis

from app.models.events import WebhookEvent


async def enrich(event: WebhookEvent, r: redis.Redis) -> WebhookEvent:
    customer_plan = await r.get(f"customer:plan:{event.source_id}")
    if customer_plan:
        event.enriched_plan_tier = json.loads(customer_plan).get("tier")
    return event
