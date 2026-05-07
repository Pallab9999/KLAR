"""Interview Celery tasks — wired with real logic."""

import asyncio
import json
import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select

from app.workers.celery_app import celery_app
from app.db.session import async_session_factory
from app.db.models import InterviewSession, Bottleneck, ProcessNode

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task
def send_interview_invite(interview_id: str, interviewee_email: str):
    """Send interview invitation email with consent link."""
    logger.info(f"Sending interview invite to {interviewee_email}")
    # In production: integrate with email provider (SendGrid, SES, etc.)
    # For now, log the action
    logger.info(f"Interview link: /interviews/{interview_id}")


@celery_app.task(bind=True, max_retries=2)
def process_interview(self, interview_id: str, org_id: str):
    """Post-interview processing: summarise, extract insights, update process graph."""
    logger.info(f"Processing interview {interview_id}")

    async def _process():
        async with async_session_factory() as session:
            # 1. Load interview
            result = await session.execute(
                select(InterviewSession).where(InterviewSession.id == interview_id)
            )
            interview = result.scalar_one_or_none()
            if not interview or not interview.transcript:
                logger.warning(f"Interview {interview_id} has no transcript")
                return

            # 2. Generate summary using Claude
            try:
                import anthropic
                from app.config import settings

                client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

                transcript_text = "\n".join(
                    f"{entry.get('role', 'unknown')}: {entry.get('text', '')}"
                    for entry in interview.transcript
                )

                response = await client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=1024,
                    messages=[{
                        "role": "user",
                        "content": f"Summarize this organizational interview in 2-3 sentences. Focus on key processes, bottlenecks, and friction points mentioned:\n\n{transcript_text[:5000]}"
                    }],
                    temperature=0.2,
                )
                interview.ai_summary = response.content[0].text
            except Exception as e:
                logger.warning(f"AI summary failed: {e}")
                interview.ai_summary = "Interview completed. Summary generation pending."

            # 3. Extract structured data from transcript
            # Look for processes, blockers, handoffs mentioned in exchanges
            extracted_processes = []
            extracted_blockers = []

            for entry in interview.transcript:
                if entry.get("role") == "assistant":
                    continue
                text = entry.get("text", "").lower()
                # Simple keyword-based extraction (production: use Claude)
                if any(w in text for w in ["approval", "review", "sign-off", "wait"]):
                    extracted_blockers.append(text[:100])
                if any(w in text for w in ["process", "workflow", "handoff", "step"]):
                    extracted_processes.append(text[:100])

            interview.extracted_data = {
                "processes_mentioned": len(extracted_processes),
                "blockers_mentioned": len(extracted_blockers),
                "exchange_count": len([e for e in interview.transcript if e.get("role") == "user"]),
            }

            await session.commit()
            logger.info(f"Interview {interview_id} processed: {interview.ai_summary[:80]}...")

            # 4. Check if we should re-trigger analysis
            from app.workers.tasks.ingestion import trigger_analysis
            trigger_analysis.delay(org_id)

    try:
        _run_async(_process())
    except Exception as exc:
        logger.error(f"Interview processing failed: {exc}")
        self.retry(exc=exc)


@celery_app.task
def schedule_follow_up_interviews(org_id: str):
    """Identify departments with low confidence and suggest follow-up interviews."""
    logger.info(f"Checking for follow-up interview needs in org {org_id}")

    async def _check():
        async with async_session_factory() as session:
            result = await session.execute(
                select(ProcessNode).where(
                    ProcessNode.org_id == org_id,
                    ProcessNode.confidence < 0.6,
                )
            )
            low_confidence = result.scalars().all()

            departments = set(n.department for n in low_confidence if n.department)
            if departments:
                logger.info(f"Low-confidence departments needing interviews: {departments}")
            else:
                logger.info("All departments have sufficient confidence")

    _run_async(_check())
