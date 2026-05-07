"""Server-Sent Events (SSE) for real-time signal streaming."""

import asyncio
import json
import logging
from datetime import datetime
from typing import AsyncGenerator
from uuid import uuid4

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["sse"])

# ── In-memory signal bus (production: use Redis pub/sub) ─────────────────────
_signal_queues: list[asyncio.Queue] = []
_lock = asyncio.Lock()


async def broadcast_signal(signal: dict):
    """Broadcast a signal to all connected SSE clients."""
    async with _lock:
        dead_queues = []
        for q in _signal_queues:
            try:
                q.put_nowait(signal)
            except asyncio.QueueFull:
                dead_queues.append(q)
        for q in dead_queues:
            _signal_queues.remove(q)


async def _subscribe() -> asyncio.Queue:
    """Subscribe to the signal stream."""
    q: asyncio.Queue = asyncio.Queue(maxsize=100)
    async with _lock:
        _signal_queues.append(q)
    return q


async def _unsubscribe(q: asyncio.Queue):
    """Unsubscribe from the signal stream."""
    async with _lock:
        if q in _signal_queues:
            _signal_queues.remove(q)


async def _event_generator(request: Request) -> AsyncGenerator[str, None]:
    """Generate SSE events for a connected client."""
    queue = await _subscribe()

    try:
        # Send initial heartbeat
        yield f"event: connected\ndata: {json.dumps({'status': 'connected', 'timestamp': datetime.utcnow().isoformat()})}\n\n"

        while True:
            # Check if client disconnected
            if await request.is_disconnected():
                break

            try:
                signal = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield f"event: signal\ndata: {json.dumps(signal)}\n\n"
            except asyncio.TimeoutError:
                # Send keepalive
                yield f"event: heartbeat\ndata: {json.dumps({'timestamp': datetime.utcnow().isoformat()})}\n\n"

    finally:
        await _unsubscribe(queue)


@router.get("/api/v1/signals/stream")
async def signal_stream(request: Request):
    """SSE endpoint for real-time signal streaming.

    Connect via EventSource:
    ```javascript
    const source = new EventSource('/api/v1/signals/stream');
    source.addEventListener('signal', (e) => {
      const signal = JSON.parse(e.data);
      console.log('New signal:', signal);
    });
    ```
    """
    return StreamingResponse(
        _event_generator(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # Disable nginx buffering
        },
    )


# ── Demo signal generator (for dev mode) ─────────────────────────────────────

DEMO_SIGNALS = [
    {"source": "slack", "signal_type": "message", "content_preview": "Can someone from legal review the Meridian contract?", "channel": "operations"},
    {"source": "jira", "signal_type": "ticket", "content_preview": "KL-245: Client onboarding SLA missed — handoff took 5 days", "status": "Escalated"},
    {"source": "gmail", "signal_type": "message", "content_preview": "Re: Budget approval — still waiting on finance team sign-off", "subject": "Budget Q3"},
    {"source": "slack", "signal_type": "message", "content_preview": "Deployment pipeline broke again — env config mismatch", "channel": "devops"},
    {"source": "gdrive", "signal_type": "document", "content_preview": "Q3 OKR Progress Tracker — multiple conflicting versions", "filename": "Q3_OKRs.xlsx"},
    {"source": "slack", "signal_type": "message", "content_preview": "Third time this sprint we've waited on requirements from CS", "channel": "engineering"},
    {"source": "jira", "signal_type": "ticket", "content_preview": "KL-251: GDPR data mapping review is 2 weeks overdue", "status": "Blocked"},
]


async def start_demo_signal_stream():
    """Emit a demo signal every 8-15 seconds for development."""
    import random
    idx = 0
    while True:
        await asyncio.sleep(random.uniform(8, 15))
        signal = DEMO_SIGNALS[idx % len(DEMO_SIGNALS)].copy()
        signal["id"] = str(uuid4())
        signal["occurred_at"] = datetime.utcnow().isoformat()
        await broadcast_signal(signal)
        idx += 1
