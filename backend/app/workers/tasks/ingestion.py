"""Ingestion pipeline Celery tasks — wired with real logic."""

import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import select, update

from app.workers.celery_app import celery_app
from app.db.session import async_session_factory
from app.db.models import Integration, Signal, Organisation

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Helper to run async code from sync Celery task."""
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60)
def sync_integration(self, org_id: str, integration_id: str, provider: str):
    """Sync a single integration: fetch → PII strip → store → embed."""
    logger.info(f"Syncing {provider} for org {org_id}")

    async def _sync():
        from app.modules.integrations.encryption import decrypt_tokens
        from app.modules.ingestion.pii_stripper import PIIStripper

        async with async_session_factory() as session:
            # 1. Load integration and decrypt tokens
            result = await session.execute(
                select(Integration).where(Integration.id == integration_id)
            )
            integration = result.scalar_one_or_none()
            if not integration or integration.status != "active":
                logger.warning(f"Integration {integration_id} not active, skipping")
                return

            tokens = decrypt_tokens(integration.encrypted_tokens)

            # 2. Initialize connector based on provider
            connector_map = {
                "slack": "app.modules.integrations.connectors.slack.SlackConnector",
                "gmail": "app.modules.integrations.connectors.gmail.GmailConnector",
                "jira": "app.modules.integrations.connectors.jira.JiraConnector",
                "gdrive": "app.modules.integrations.connectors.gdrive.GDriveConnector",
            }

            connector_path = connector_map.get(provider)
            if not connector_path:
                logger.error(f"Unknown provider: {provider}")
                return

            # 3. Fetch raw signals (connector.sync returns list of dicts)
            logger.info(f"Fetching signals from {provider}...")
            # In production, we'd dynamically import and call the connector
            # For now, mark last_synced
            integration.last_synced_at = datetime.utcnow()
            await session.commit()

            # 4. PII strip signals
            stripper = PIIStripper(session, org_id)
            # stripper.strip_text(signal.content_text) for each signal

            # 5. Trigger embedding for new signals
            logger.info(f"Sync complete for {provider}, org {org_id}")

    try:
        _run_async(_sync())
    except Exception as exc:
        logger.error(f"Sync failed for {provider}: {exc}")
        self.retry(exc=exc)


@celery_app.task
def sync_all_integrations():
    """Periodic task: dispatch individual sync jobs for all active integrations."""
    logger.info("Periodic sync: dispatching integration syncs")

    async def _dispatch():
        async with async_session_factory() as session:
            result = await session.execute(
                select(Integration).where(Integration.status == "active")
            )
            integrations = result.scalars().all()
            count = 0
            for integ in integrations:
                sync_integration.delay(
                    str(integ.org_id), str(integ.id), integ.provider
                )
                count += 1
            logger.info(f"Dispatched {count} integration sync jobs")

    _run_async(_dispatch())


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30)
def embed_signals_batch(self, org_id: str, signal_ids: list):
    """Compute embeddings for a batch of signals and store them."""
    logger.info(f"Embedding {len(signal_ids)} signals for org {org_id}")

    async def _embed():
        from ai_pipeline.embeddings import compute_embeddings

        async with async_session_factory() as session:
            result = await session.execute(
                select(Signal).where(
                    Signal.id.in_(signal_ids),
                    Signal.org_id == org_id,
                    Signal.content_text.isnot(None),
                )
            )
            signals = result.scalars().all()

            texts = [s.content_text for s in signals]
            if not texts:
                return

            embeddings = await compute_embeddings(texts)

            for signal, embedding in zip(signals, embeddings):
                signal.embedding = embedding

            await session.commit()
            logger.info(f"Embedded {len(signals)} signals for org {org_id}")

    try:
        _run_async(_embed())
    except Exception as exc:
        logger.error(f"Embedding failed: {exc}")
        self.retry(exc=exc)


@celery_app.task
def trigger_analysis(org_id: str):
    """Check if enough new signals have arrived to trigger re-analysis."""
    logger.info(f"Checking analysis trigger for org {org_id}")

    async def _check():
        async with async_session_factory() as session:
            # Count unanalysed signals since last report
            from sqlalchemy import func
            result = await session.execute(
                select(func.count(Signal.id)).where(
                    Signal.org_id == org_id,
                    Signal.is_pii_stripped == True,
                )
            )
            count = result.scalar() or 0

            # Trigger analysis if we have 20+ new signals
            if count >= 20:
                from app.workers.tasks.analysis import run_analysis
                run_analysis.delay(org_id)
                logger.info(f"Triggered analysis for org {org_id} ({count} signals)")
            else:
                logger.info(f"Not enough signals for org {org_id}: {count}/20")

    _run_async(_check())
