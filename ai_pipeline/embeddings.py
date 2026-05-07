"""Embedding computation using OpenAI text-embedding-3-small."""

import logging
from typing import List

import openai
from app.config import settings

logger = logging.getLogger(__name__)

EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIMENSION = 1536
BATCH_SIZE = 100


async def compute_embeddings(texts: List[str]) -> List[List[float]]:
    """Compute embeddings for a batch of texts."""
    client = openai.AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
    all_embeddings = []

    for i in range(0, len(texts), BATCH_SIZE):
        batch = [t if t else " " for t in texts[i : i + BATCH_SIZE]]
        try:
            response = await client.embeddings.create(model=EMBEDDING_MODEL, input=batch)
            all_embeddings.extend([item.embedding for item in response.data])
        except Exception as e:
            logger.error(f"Embedding failed for batch {i}: {e}")
            all_embeddings.extend([[0.0] * EMBEDDING_DIMENSION] * len(batch))

    return all_embeddings


async def compute_single_embedding(text: str) -> List[float]:
    results = await compute_embeddings([text])
    return results[0] if results else [0.0] * EMBEDDING_DIMENSION
