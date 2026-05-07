"""GDPR and EU AI Act compliance endpoints."""

import hashlib
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, update, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user, require_role
from app.db.models import GDPRAuditLog, InterviewSession, Organisation, Signal, User
from app.db.session import get_session
from pydantic import BaseModel
from typing import Optional, List


class ConsentStatus(BaseModel):
    gdpr_consent_at: Optional[datetime]
    interview_consent_at: Optional[datetime]
    org_dpa_signed: bool


class ConsentRecord(BaseModel):
    consent_type: str
    consent_given: bool
    consent_version: str = "1.0"


class AuditLogEntry(BaseModel):
    id: UUID
    org_id: Optional[UUID]
    user_id: Optional[UUID]
    action: str
    details: Optional[dict]
    performed_at: datetime
    performed_by: Optional[UUID]
    model_config = {"from_attributes": True}


class DeletionConfirmation(BaseModel):
    user_id: UUID
    deleted_at: datetime
    signals_anonymised: int
    interviews_deleted: int
    confirmation_code: str


router = APIRouter(tags=["compliance"])


@router.get("/consent", response_model=ConsentStatus)
async def get_consent_status(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    org = (await session.execute(select(Organisation).where(Organisation.id == user.org_id))).scalar_one_or_none()
    return ConsentStatus(gdpr_consent_at=user.gdpr_consent_at, interview_consent_at=user.interview_consent_at, org_dpa_signed=bool(org and org.gdpr_dpa_signed_at))


@router.post("/consent/interview")
async def record_interview_consent(body: ConsentRecord, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    db_user.interview_consent_at = datetime.utcnow() if body.consent_given else None
    session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="consent_given" if body.consent_given else "consent_withdrawn", details={"consent_type": "interview_ai_act_annex_iii", "version": body.consent_version}, performed_by=user.user_id))
    await session.commit()
    return {"status": "recorded", "consent_given": body.consent_given}


@router.post("/withdraw")
async def withdraw_all_consents(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    db_user.gdpr_consent_at = None
    db_user.interview_consent_at = None
    session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="consent_withdrawn", details={"type": "all_consents"}, performed_by=user.user_id))
    await session.commit()
    return {"status": "all consents withdrawn"}


@router.get("/export")
async def export_user_data(request: Request, session: AsyncSession = Depends(get_session)):
    """Data export (GDPR Art. 20)."""
    user = get_current_user(request)
    signals = (await session.execute(select(Signal).where(Signal.org_id == user.org_id, Signal.actor_email == user.email).limit(1000))).scalars().all()
    interviews = (await session.execute(select(InterviewSession).where(InterviewSession.interviewee_id == user.user_id))).scalars().all()
    session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="data_export", details={"signals_count": len(signals), "interviews_count": len(interviews)}, performed_by=user.user_id))
    await session.commit()
    return {"user": {"email": user.email, "full_name": user.full_name, "role": user.role}, "signals_count": len(signals), "interviews": [{"id": str(i.id), "status": i.status, "ai_summary": i.ai_summary} for i in interviews], "exported_at": datetime.utcnow().isoformat()}


@router.delete("/me", response_model=DeletionConfirmation)
async def delete_my_data(request: Request, session: AsyncSession = Depends(get_session)):
    """Right to erasure (GDPR Art. 17)."""
    user = get_current_user(request)
    sig_count = (await session.scalar(select(func.count(Signal.id)).where(Signal.org_id == user.org_id, Signal.actor_email == user.email))) or 0
    await session.execute(update(Signal).where(Signal.org_id == user.org_id, Signal.actor_email == user.email).values(content_text=None, embedding=None, actor_email=None, is_pii_stripped=True))
    interviews = (await session.execute(select(InterviewSession).where(InterviewSession.interviewee_id == user.user_id))).scalars().all()
    for iv in interviews:
        iv.transcript = None
        iv.ai_summary = None
        iv.recording_deleted_at = datetime.utcnow()
    code = hashlib.sha256(f"{user.user_id}:{datetime.utcnow().isoformat()}".encode()).hexdigest()[:12]
    session.add(GDPRAuditLog(org_id=user.org_id, user_id=user.user_id, action="data_deletion", details={"signals_anonymised": sig_count, "interviews_deleted": len(interviews), "confirmation_code": code}, performed_by=user.user_id))
    db_user = (await session.execute(select(User).where(User.id == user.user_id))).scalar_one()
    await session.delete(db_user)
    await session.commit()
    return DeletionConfirmation(user_id=user.user_id, deleted_at=datetime.utcnow(), signals_anonymised=sig_count, interviews_deleted=len(interviews), confirmation_code=code)


@router.get("/audit-log", response_model=list[AuditLogEntry])
async def get_audit_log(request: Request, limit: int = 100, session: AsyncSession = Depends(get_session)):
    user = require_role("owner", "admin")(request)
    result = await session.execute(select(GDPRAuditLog).where(GDPRAuditLog.org_id == user.org_id).order_by(GDPRAuditLog.performed_at.desc()).limit(limit))
    return result.scalars().all()
