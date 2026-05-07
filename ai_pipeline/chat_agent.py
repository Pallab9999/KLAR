"""Conversational RAG Agent (Klar Chat) over organizational memory."""

import logging
from typing import AsyncGenerator

import anthropic
from app.config import settings
from app.db.models import Signal
from sqlalchemy import select
from app.db.session import async_session_factory

logger = logging.getLogger(__name__)


async def generate_chat_stream(org_id: str, query: str) -> AsyncGenerator[str, None]:
    """
    Stream a response from the KLAR Chat RAG agent.
    """
    # 1. Very naive retrieval for this prototype: 
    # Just grab the last 50 signals for the org. In production, this would use pgvector 
    # similarity search on the `embedding` column of the Signal table.
    
    signals_context = ""
    async with async_session_factory() as session:
        result = await session.execute(
            select(Signal)
            .where(Signal.org_id == org_id)
            .order_by(Signal.occurred_at.desc())
            .limit(50)
        )
        signals = result.scalars().all()
        
        lines = []
        for s in signals:
            lines.append(f"[{s.source}] {s.occurred_at}: {s.content_text}")
        signals_context = "\n".join(lines)
        
    if not signals_context:
        signals_context = "No signals available for this organization."

    # 2. Call Anthropic
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)
    
    prompt = f"""You are Klar Chat, the Enterprise RAG Copilot for this organization.
Answer the user's question based strictly on the organizational memory provided below.
If the answer is not in the signals, say so. Do not make up information.

ORGANIZATIONAL MEMORY (Recent Signals):
{signals_context}

USER QUESTION:
{query}
"""

    try:
        response = await client.messages.create(
            model="claude-3-5-sonnet-latest",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
            stream=True
        )
        
        async for chunk in response:
            if chunk.type == "content_block_delta":
                yield chunk.delta.text
                
    except Exception as e:
        logger.error(f"Klar Chat failed: {e}")
        yield f"\n\n[Error: Unable to connect to AI Engine - {str(e)}]"
