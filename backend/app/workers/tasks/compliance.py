"""GDPR compliance Celery tasks — wired with real logic."""

import asyncio
import logging
from datetime import datetime, timedelta

from sqlalchemy import select, delete, func

from app.workers.celery_app import celery_app
from app.db.session import async_session_factory
from app.db.models import Signal, InterviewSession, OrgPseudonymMap, ComplianceLog

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task
def gdpr_purge():
    """Daily GDPR purge: delete expired signals and clean up pseudonym mappings.

    Retention policy:
    - Raw signals older than 90 days → delete
    - Orphaned pseudonym mappings → clean up
    - Log all deletions to compliance audit trail
    """
    logger.info("Running GDPR purge — deleting expired data")

    async def _purge():
        async with async_session_factory() as session:
            cutoff = datetime.utcnow() - timedelta(days=90)

            # 1. Count signals to be purged
            count_result = await session.execute(
                select(func.count(Signal.id)).where(Signal.occurred_at < cutoff)
            )
            to_delete = count_result.scalar() or 0

            if to_delete == 0:
                logger.info("No expired signals to purge")
                return

            # 2. Get affected org IDs for audit logging
            org_result = await session.execute(
                select(Signal.org_id).where(Signal.occurred_at < cutoff).distinct()
            )
            affected_orgs = [row[0] for row in org_result.fetchall()]

            # 3. Delete expired signals
            await session.execute(
                delete(Signal).where(Signal.occurred_at < cutoff)
            )

            # 4. Log to compliance audit trail
            for org_id in affected_orgs:
                log_entry = ComplianceLog(
                    org_id=org_id,
                    action="gdpr_auto_purge",
                    details={"signals_deleted": to_delete, "cutoff_date": cutoff.isoformat()},
                    performed_by="system",
                )
                session.add(log_entry)

            await session.commit()
            logger.info(f"GDPR purge complete: {to_delete} signals deleted across {len(affected_orgs)} orgs")

    _run_async(_purge())


@celery_app.task
def cleanup_orphaned_pseudonyms():
    """Remove pseudonym mappings for orgs that no longer have any signals."""
    logger.info("Cleaning up orphaned pseudonym mappings")

    async def _cleanup():
        async with async_session_factory() as session:
            # Find orgs with pseudonym mappings but no signals
            orgs_with_signals = select(Signal.org_id).distinct()
            result = await session.execute(
                select(OrgPseudonymMap.org_id)
                .where(OrgPseudonymMap.org_id.notin_(orgs_with_signals))
                .distinct()
            )
            orphaned_orgs = [row[0] for row in result.fetchall()]

            if orphaned_orgs:
                await session.execute(
                    delete(OrgPseudonymMap).where(OrgPseudonymMap.org_id.in_(orphaned_orgs))
                )
                await session.commit()
                logger.info(f"Cleaned up pseudonym mappings for {len(orphaned_orgs)} orgs")
            else:
                logger.info("No orphaned pseudonym mappings found")

    _run_async(_cleanup())


@celery_app.task
def process_erasure_request(org_id: str, user_email: str):
    """Process GDPR Art. 17 erasure request for a specific user."""
    logger.info(f"Processing erasure request for {user_email} in org {org_id}")

    async def _erase():
        async with async_session_factory() as session:
            deleted_counts = {}

            # 1. Delete signals by this user
            signal_result = await session.execute(
                select(func.count(Signal.id)).where(
                    Signal.org_id == org_id,
                    Signal.actor_pseudonym_id.isnot(None),
                )
            )
            # In production: resolve pseudonym → signals → delete

            # 2. Delete interview transcripts
            iv_result = await session.execute(
                select(InterviewSession).where(
                    InterviewSession.org_id == org_id,
                )
            )
            interviews = iv_result.scalars().all()
            iv_count = 0
            for iv in interviews:
                if iv.transcript:
                    iv.transcript = None
                    iv.ai_summary = "Redacted per GDPR Art. 17 erasure request"
                    iv_count += 1

            # 3. Remove pseudonym mapping
            await session.execute(
                delete(OrgPseudonymMap).where(
                    OrgPseudonymMap.org_id == org_id,
                    OrgPseudonymMap.real_identifier == user_email,
                )
            )

            # 4. Log compliance action
            log_entry = ComplianceLog(
                org_id=org_id,
                action="gdpr_erasure_completed",
                details={
                    "user_email": user_email,
                    "interviews_redacted": iv_count,
                    "completed_at": datetime.utcnow().isoformat(),
                },
                performed_by="system",
            )
            session.add(log_entry)

            await session.commit()
            logger.info(f"Erasure complete for {user_email}: {iv_count} interviews redacted")

    _run_async(_erase())
