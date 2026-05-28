from __future__ import annotations

from datetime import datetime
from enum import Enum
from uuid import uuid4

from pydantic import BaseModel, Field


class Provider(str, Enum):
    STRIPE = "stripe"
    GITHUB = "github"
    SENDGRID = "sendgrid"


class WebhookEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: uuid4().hex)
    idempotency_key: str
    provider: Provider
    event_type: str
    source_id: str
    payload: dict
    enriched_plan_tier: str | None = None
    received_at: datetime = Field(default_factory=datetime.utcnow)
