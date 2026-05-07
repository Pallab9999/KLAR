"""Webhook receiver endpoints for integration event processing.

Supports:
- Slack Events API (message events)
- Jira Webhooks (issue events)
- Generic webhook ingestion
"""

import hashlib
import hmac
import json
import logging
import time
from datetime import datetime
from uuid import uuid4

from fastapi import APIRouter, Request, Response, HTTPException, Header
from pydantic import BaseModel

from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


# ── Slack Events API ──────────────────────────────────────────────────────────

def _verify_slack_signature(body: bytes, timestamp: str, signature: str) -> bool:
    """Verify Slack request signature using signing secret."""
    signing_secret = getattr(settings, "SLACK_SIGNING_SECRET", "")
    if not signing_secret:
        return True  # Skip in dev mode

    if abs(time.time() - float(timestamp)) > 300:
        return False  # Reject requests older than 5 minutes

    sig_basestring = f"v0:{timestamp}:{body.decode('utf-8')}"
    my_sig = "v0=" + hmac.new(
        signing_secret.encode(), sig_basestring.encode(), hashlib.sha256
    ).hexdigest()
    return hmac.compare_digest(my_sig, signature)


@router.post("/slack")
async def slack_webhook(
    request: Request,
    x_slack_request_timestamp: str = Header(default="0"),
    x_slack_signature: str = Header(default=""),
):
    """Receive Slack Events API callbacks."""
    body = await request.body()

    # Verify signature
    if not _verify_slack_signature(body, x_slack_request_timestamp, x_slack_signature):
        raise HTTPException(status_code=401, detail="Invalid Slack signature")

    payload = json.loads(body)
    event_type = payload.get("type", "")

    # Handle URL verification challenge
    if event_type == "url_verification":
        return {"challenge": payload.get("challenge", "")}

    # Handle events
    if event_type == "event_callback":
        event = payload.get("event", {})
        team_id = payload.get("team_id", "")

        if event.get("type") == "message" and not event.get("bot_id"):
            # Queue for ingestion
            from app.workers.tasks.ingestion import sync_integration
            logger.info(f"Slack message event from team {team_id}: {event.get('text', '')[:50]}")

            # Broadcast to SSE clients
            from app.modules.webhooks.sse import broadcast_signal
            await broadcast_signal({
                "id": str(uuid4()),
                "source": "slack",
                "signal_type": "message",
                "content_preview": event.get("text", "")[:120],
                "channel": event.get("channel", ""),
                "occurred_at": datetime.utcnow().isoformat(),
            })

    return Response(status_code=200)


# ── Jira Webhooks ─────────────────────────────────────────────────────────────

@router.post("/jira")
async def jira_webhook(request: Request):
    """Receive Jira webhook events (issue created/updated/transitioned)."""
    payload = await request.json()
    webhook_event = payload.get("webhookEvent", "")
    issue = payload.get("issue", {})
    fields = issue.get("fields", {})

    logger.info(f"Jira webhook: {webhook_event} — {issue.get('key', 'unknown')}")

    signal_type_map = {
        "jira:issue_created": "ticket_created",
        "jira:issue_updated": "ticket_updated",
        "jira:issue_deleted": "ticket_deleted",
    }

    signal_type = signal_type_map.get(webhook_event, "ticket_event")

    # Broadcast to SSE clients
    from app.modules.webhooks.sse import broadcast_signal
    await broadcast_signal({
        "id": str(uuid4()),
        "source": "jira",
        "signal_type": signal_type,
        "content_preview": f"{issue.get('key', '')}: {fields.get('summary', '')}",
        "status": fields.get("status", {}).get("name", ""),
        "occurred_at": datetime.utcnow().isoformat(),
    })

    return {"status": "received"}


# ── Generic Webhook ───────────────────────────────────────────────────────────

class GenericWebhookPayload(BaseModel):
    source: str
    event_type: str
    content: str
    metadata: dict = {}


@router.post("/ingest")
async def generic_webhook(payload: GenericWebhookPayload):
    """Generic webhook for custom integrations."""
    logger.info(f"Generic webhook: {payload.source}/{payload.event_type}")

    from app.modules.webhooks.sse import broadcast_signal
    await broadcast_signal({
        "id": str(uuid4()),
        "source": payload.source,
        "signal_type": payload.event_type,
        "content_preview": payload.content[:120],
        "occurred_at": datetime.utcnow().isoformat(),
    })

    return {"status": "received", "id": str(uuid4())}
