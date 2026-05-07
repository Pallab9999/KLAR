"""Pydantic schemas for the organisations module."""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class OrganisationCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    slug: str = Field(..., min_length=1, max_length=100, pattern=r"^[a-z0-9-]+$")
    employee_count: Optional[int] = None
    plan: str = "diagnostic"


class OrganisationUpdate(BaseModel):
    name: Optional[str] = None
    employee_count: Optional[int] = None
    plan: Optional[str] = None


class OrganisationResponse(BaseModel):
    id: UUID
    name: str
    slug: str
    plan: str
    employee_count: Optional[int]
    gdpr_dpa_signed_at: Optional[datetime]
    ai_act_consent_recorded_at: Optional[datetime]
    data_region: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrgStatsResponse(BaseModel):
    """KPI stats for the dashboard top bar."""

    total_bottlenecks: int = 0
    avg_delay_days: float = 0.0
    total_annual_cost_eur: float = 0.0
    avg_confidence: float = 0.0
    interviews_completed: int = 0
    interviews_total: int = 0
    signals_count: int = 0
    departments: list[dict] = []  # [{name, bottleneck_count}]
