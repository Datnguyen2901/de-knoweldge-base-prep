from app.models.events import Provider, WebhookEvent
from app.models.providers.stripe import StripeEvent


def stripe_to_event(stripe: StripeEvent) -> WebhookEvent:
    return WebhookEvent(
        idempotency_key=stripe.id,
        provider=Provider.STRIPE,
        event_type=stripe.type,
        source_id=stripe.data.get("object", {}).get("id", stripe.id),
        payload=stripe.model_dump(),
    )
