import json

import aioboto3

from app.config import Settings
from app.models.events import WebhookEvent


async def publish(event: WebhookEvent, settings: Settings) -> None:
    session = aioboto3.Session()
    async with session.client("sqs", region_name=settings.aws_region) as sqs:
        await sqs.send_message(
            QueueUrl=settings.sqs_queue_url,
            MessageBody=event.model_dump_json(),
            MessageGroupId=event.provider.value,
            MessageDeduplicationId=event.idempotency_key,
        )
