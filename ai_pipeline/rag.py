"""RAG retrieval using pgvector cosine similarity."""

import logging
from typing import List
from uuid import UUID

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Signal
from ai_pipeline.embeddings import compute_single_embedding

logger = logging.getLogger(__name__)


async def retrieve_context(session: AsyncSession, org_id: UUID, query: str, k: int = 20) -> List[Signal]:
    """Retrieve relevant signals via pgvector cosine similarity search."""
    query_embedding = await compute_single_embedding(query)
    sql = text("""
        SELECT id FROM signals
        WHERE org_id = :org_id AND embedding IS NOT NULL AND content_text IS NOT NULL
        ORDER BY embedding <=> :query_embedding::vector
        LIMIT :k
    """)
    result = await session.execute(sql, {"org_id": str(org_id), "query_embedding": str(query_embedding), "k": k})
    ids = [row.id for row in result.fetchall()]
    if not ids:
        return []
    signals_result = await session.execute(select(Signal).where(Signal.id.in_(ids)))
    return list(signals_result.scalars().all())


async def retrieve_signals_for_analysis(session: AsyncSession, org_id: UUID, limit: int = 500) -> List[Signal]:
    """Retrieve recent PII-stripped signals for analysis."""
    result = await session.execute(
        select(Signal)
        .where(Signal.org_id == org_id, Signal.content_text.isnot(None), Signal.is_pii_stripped == True)
        .order_by(Signal.occurred_at.desc())
        .limit(limit)
    )
    return list(result.scalars().all())
