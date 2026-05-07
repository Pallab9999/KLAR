"""Pydantic schemas for the integrations module."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class IntegrationCreate(BaseModel):
    provider: str  # slack | gmail | jira | gdrive


class IntegrationResponse(BaseModel):
    id: UUID
    org_id: UUID
    provider: str
    status: str
    scopes: Optional[List[str]]
    last_synced_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class OAuthCallbackRequest(BaseModel):
    code: str
    state: Optional[str] = None


class AuthURLResponse(BaseModel):
    auth_url: str
    integration_id: UUID
