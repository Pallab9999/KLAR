"""Pydantic schemas for the interviews module."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class InterviewCreate(BaseModel):
    interviewee_id: UUID
    scheduled_at: Optional[datetime] = None
    focus_areas: Optional[List[str]] = None


class InterviewResponse(BaseModel):
    id: UUID
    org_id: UUID
    interviewee_id: Optional[UUID]
    status: str
    scheduled_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_sec: Optional[int]
    focus_areas: Optional[List[str]]
    ai_summary: Optional[str]
    consent_version: Optional[str]

    model_config = {"from_attributes": True}


class InterviewConsentRequest(BaseModel):
    consent_given: bool
    consent_version: str = "1.0"


class InterviewTranscriptResponse(BaseModel):
    interview_id: UUID
    transcript: Optional[List[dict]]
    ai_summary: Optional[str]
    process_mentions: Optional[dict]
    blocker_mentions: Optional[dict]
