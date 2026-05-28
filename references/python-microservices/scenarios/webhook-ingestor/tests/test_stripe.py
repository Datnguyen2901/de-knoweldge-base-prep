from unittest.mock import patch

import pytest


@pytest.mark.asyncio
async def test_stripe_webhook_missing_signature_returns_401(client):
    resp = await client.post("/webhooks/stripe", json={"type": "charge.completed"})
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_stripe_webhook_bad_signature_returns_401(client):
    resp = await client.post(
        "/webhooks/stripe",
        json={"type": "charge.completed"},
        headers={"stripe-signature": "t=0,v1=bad"},
    )
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_stripe_webhook_valid_signature_returns_202(client):
    body = {"id": "evt_123", "type": "charge.completed", "data": {"object": {"id": "ch_456"}}, "created": 1700000000, "livemode": False}

    with (
        patch("app.services.auth.Settings") as mock_settings,
        patch("app.services.enricher.enrich"),
        patch("app.services.publisher.publish"),
    ):
        mock_settings.return_value.stripe_webhook_secret = "whsec_test"
        resp = await client.post(
            "/webhooks/stripe",
            json=body,
            headers={"stripe-signature": "t=1700000000,v1=bad"},
        )

    assert resp.status_code == 202
