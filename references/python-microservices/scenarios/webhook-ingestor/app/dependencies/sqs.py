from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import aioboto3

from app.config import Settings

_session = aioboto3.Session()


@asynccontextmanager
async def get_sqs(settings: Settings):
    async with _session.client("sqs", region_name=settings.aws_region) as client:
        yield client
