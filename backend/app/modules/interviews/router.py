"""Interview session management endpoints — scheduling, consent, lifecycle."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user, require_interview_consent, require_role
from app.db.models import GDPRAuditLog, InterviewSession, User
from app.db.session import get_session
from app.modules.interviews.schemas import InterviewConsentRequest, InterviewCreate, InterviewResponse, InterviewTranscriptResponse

router = APIRouter(tags=["interviews"])

# EU AI Act Annex III consent text — shown before every interview
INTERVIEW_CONSENT_TEXT = """
TRANSPARENCY NOTICE — AI-CONDUCTED INTERVIEW

You are about to participate in an interview conducted by an AI system developed by Klar.

Key information:
1. This interview is conducted entirely by an artificial intelligence system, not a human.
2. The purpose is to understand organizational processes and identify workflow bottlenecks.
3. Your responses will be analyzed to improve organizational efficiency.
4. NO individual performance evaluation will be made based on your responses.
5. Your participation is entirely voluntary. You may decline or stop at any time without consequence.
6. Your employer will NOT be informed if you decline to participate.
7. Audio recordings are processed in real-time and deleted immediately after transcription.
8. You may request deletion of all your data at any time under GDPR Article 17.

This system is classified as high-risk under the EU AI Act (Annex III) and operates
under human oversight. A human reviewer is available upon request.
"""


@router.get("/", response_model=list[InterviewResponse])
async def list_interviews(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.org_id == user.org_id).order_by(InterviewSession.scheduled_at.desc()))
    return result.scalars().all()


@router.post("/", response_model=InterviewResponse, status_code=201)
async def create_interview(body: InterviewCreate, request: Request, session: AsyncSession = Depends(get_session)):
    user = require_role("owner", "admin", "analyst")(request)
    # Verify interviewee exists in same org
    result = await session.execute(select(User).where(User.id == body.interviewee_id, User.org_id == user.org_id))
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Interviewee not found in organisation")

    interview = InterviewSession(org_id=user.org_id, interviewee_id=body.interviewee_id, scheduled_at=body.scheduled_at or datetime.utcnow(), focus_areas=body.focus_areas, status="scheduled")
    session.add(interview)
    await session.commit()
    await session.refresh(interview)
    return interview


@router.get("/consent/text")
async def get_consent_text():
    """Return the current AI interview consent text (EU AI Act Annex III)."""
    return {"consent_text": INTERVIEW_CONSENT_TEXT, "version": "1.0"}


@router.get("/{interview_id}", response_model=InterviewResponse)
async def get_interview(interview_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.id == interview_id, InterviewSession.org_id == user.org_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return interview


@router.post("/{interview_id}/consent", response_model=InterviewResponse)
async def record_consent(interview_id: UUID, body: InterviewConsentRequest, request: Request, session: AsyncSession = Depends(get_session)):
    """Record interview consent — EU AI Act Annex III. Refusal is hidden from employer."""
    user = get_current_user(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.id == interview_id, InterviewSession.interviewee_id == user.user_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    if not body.consent_given:
        interview.status = "declined"
        session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="interview_declined", details={"interview_id": str(interview_id)}, performed_by=user.user_id))
        await session.commit()
        await session.refresh(interview)
        return interview

    interview.consent_version = body.consent_version
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    db_user.interview_consent_at = datetime.utcnow()
    session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="consent_given", details={"consent_type": "interview_ai_act_annex_iii", "version": body.consent_version}, performed_by=user.user_id))
    await session.commit()
    await session.refresh(interview)
    return interview


@router.post("/{interview_id}/start", response_model=InterviewResponse)
async def start_interview(interview_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = require_interview_consent(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.id == interview_id, InterviewSession.interviewee_id == user.user_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    if interview.status != "scheduled":
        raise HTTPException(status_code=400, detail=f"Interview is {interview.status}")
    if not interview.consent_version:
        raise HTTPException(status_code=403, detail="Consent required before starting")
    interview.status = "in_progress"
    interview.started_at = datetime.utcnow()
    interview.transcript = []
    await session.commit()
    await session.refresh(interview)
    return interview


@router.post("/{interview_id}/complete", response_model=InterviewResponse)
async def complete_interview(interview_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.id == interview_id, InterviewSession.org_id == user.org_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    interview.status = "completed"
    interview.completed_at = datetime.utcnow()
    if interview.started_at:
        interview.duration_sec = int((interview.completed_at - interview.started_at).total_seconds())
    await session.commit()
    await session.refresh(interview)
    return interview


@router.get("/{interview_id}/transcript", response_model=InterviewTranscriptResponse)
async def get_transcript(interview_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(InterviewSession).where(InterviewSession.id == interview_id, InterviewSession.org_id == user.org_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")
    return InterviewTranscriptResponse(interview_id=interview.id, transcript=interview.transcript, ai_summary=interview.ai_summary, process_mentions=interview.process_mentions, blocker_mentions=interview.blocker_mentions)
