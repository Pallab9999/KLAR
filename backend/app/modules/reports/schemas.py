"""Pydantic schemas for the reports module."""

from datetime import datetime
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel


class MirrorReportResponse(BaseModel):
    id: UUID
    org_id: UUID
    version: int
    generated_at: datetime
    total_bottlenecks: Optional[int]
    total_annual_cost_eur: Optional[float]
    avg_confidence: Optional[float]
    interviews_completed: Optional[int]
    signals_processed: Optional[int]
    executive_summary: Optional[str]
    is_current: bool

    model_config = {"from_attributes": True}


class MirrorReportDetailResponse(MirrorReportResponse):
    report_json: Optional[dict]


class BottleneckResponse(BaseModel):
    id: UUID
    org_id: UUID
    node_id: Optional[UUID]
    edge_id: Optional[UUID]
    severity: str
    title: str
    description: Optional[str]
    department: Optional[str]
    owner_role: Optional[str]
    avg_delay_days: Optional[float]
    annual_cost_eur: Optional[float]
    action_confidence: Optional[float]
    suggested_actions: Optional[dict]
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ProcessNodeResponse(BaseModel):
    id: UUID
    org_id: UUID
    name: str
    department: Optional[str]
    node_type: str
    description: Optional[str]
    owner_role: Optional[str]
    avg_delay_days: Optional[float]
    annual_cost_eur: Optional[float]
    confidence: Optional[float]
    x_pos: Optional[float]
    y_pos: Optional[float]

    model_config = {"from_attributes": True}


class ProcessEdgeResponse(BaseModel):
    id: UUID
    org_id: UUID
    source_id: UUID
    target_id: UUID
    label: Optional[str]
    avg_delay_days: Optional[float]
    friction_score: Optional[float]
    evidence_count: int

    model_config = {"from_attributes": True}


class ProcessGraphResponse(BaseModel):
    nodes: List[ProcessNodeResponse]
    edges: List[ProcessEdgeResponse]


class NodePositionUpdate(BaseModel):
    x_pos: float
    y_pos: float


class SignalResponse(BaseModel):
    id: UUID
    source: str
    signal_type: str
    content_text: Optional[str]
    actor_email: Optional[str]
    occurred_at: Optional[datetime]
    ingested_at: datetime
    metadata_: Optional[dict] = None

    model_config = {"from_attributes": True}
