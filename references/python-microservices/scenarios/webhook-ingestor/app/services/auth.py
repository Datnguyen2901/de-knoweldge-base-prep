from __future__ import annotations

import hashlib
import hmac

from fastapi import Header, HTTPException, Request

from app.config import Settings


async def verify_stripe_signature(
    request: Request,
    stripe_signature: str = Header(...),
    settings: Settings | None = None,
) -> None:
    secret = (settings or Settings()).stripe_webhook_secret
    body = await request.body()
    sig_pairs = dict(
        item.split("=") for item in stripe_signature.split(",")
    )
    timestamp = sig_pairs.get("t")
    sig = sig_pairs.get("v1", "")

    payload = f"{timestamp}.{body.decode()}".encode()
    expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()

    if not hmac.compare_digest(expected, sig):
        raise HTTPException(status_code=401, detail="invalid signature")


async def verify_github_signature(
    request: Request,
    x_hub_signature_256: str = Header(...),
    settings: Settings | None = None,
) -> None:
    secret = (settings or Settings()).github_webhook_secret
    body = await request.body()

    expected = "sha256=" + hmac.new(
        secret.encode(), body, hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(expected, x_hub_signature_256):
        raise HTTPException(status_code=401, detail="invalid signature")


async def verify_sendgrid_token(
    authorization: str = Header(...),
    settings: Settings | None = None,
) -> None:
    token = authorization.removeprefix("Bearer ")
    if token != (settings or Settings()).sendgrid_webhook_secret:
        raise HTTPException(status_code=401, detail="invalid token")
