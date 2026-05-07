"""SQLAlchemy ORM models for Klar — mirrors infra/supabase/schema.sql."""

import uuid
from datetime import datetime
from typing import List, Optional

from sqlalchemy import (
    ARRAY,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    LargeBinary,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector

from app.db.session import Base


# ── Organisations ─────────────────────────────────────────────────────────────


class Organisation(Base):
    __tablename__ = "organisations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    slug: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    plan: Mapped[str] = mapped_column(Text, nullable=False, default="diagnostic")
    employee_count: Mapped[Optional[int]] = mapped_column(Integer)
    gdpr_dpa_signed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ai_act_consent_recorded_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    data_region: Mapped[str] = mapped_column(Text, nullable=False, default="eu-west")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    users: Mapped[List["User"]] = relationship(back_populates="organisation")
    integrations: Mapped[List["Integration"]] = relationship(back_populates="organisation")


# ── Users ─────────────────────────────────────────────────────────────────────


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    stytch_user_id: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    org_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    email: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(Text, nullable=False, default="member")
    full_name: Mapped[Optional[str]] = mapped_column(Text)
    gdpr_consent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    interview_consent_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    organisation: Mapped[Optional["Organisation"]] = relationship(back_populates="users")


# ── Integrations ──────────────────────────────────────────────────────────────


class Integration(Base):
    __tablename__ = "integrations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    provider: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False, default="pending")
    oauth_token: Mapped[Optional[bytes]] = mapped_column(LargeBinary)
    scopes: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text))
    last_synced_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    organisation: Mapped["Organisation"] = relationship(back_populates="integrations")


# ── Signals ───────────────────────────────────────────────────────────────────


class Signal(Base):
    __tablename__ = "signals"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    source: Mapped[str] = mapped_column(Text, nullable=False)
    signal_type: Mapped[str] = mapped_column(Text, nullable=False)
    external_id: Mapped[Optional[str]] = mapped_column(Text)
    actor_email: Mapped[Optional[str]] = mapped_column(Text)
    content_hash: Mapped[Optional[str]] = mapped_column(Text)
    content_text: Mapped[Optional[str]] = mapped_column(Text)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB)
    occurred_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    ingested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    embedding = mapped_column(Vector(1536), nullable=True)
    is_pii_stripped: Mapped[bool] = mapped_column(Boolean, default=False)

    __table_args__ = (Index("signals_org_idx", "org_id", "occurred_at"),)


# ── Interview Sessions ────────────────────────────────────────────────────────


class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    interviewee_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    status: Mapped[str] = mapped_column(Text, nullable=False, default="scheduled")
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))
    duration_sec: Mapped[Optional[int]] = mapped_column(Integer)
    focus_areas: Mapped[Optional[List[str]]] = mapped_column(ARRAY(Text))
    transcript: Mapped[Optional[dict]] = mapped_column(JSONB)
    ai_summary: Mapped[Optional[str]] = mapped_column(Text)
    process_mentions: Mapped[Optional[dict]] = mapped_column(JSONB)
    blocker_mentions: Mapped[Optional[dict]] = mapped_column(JSONB)
    consent_version: Mapped[Optional[str]] = mapped_column(Text)
    recording_deleted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True))


# ── Process Nodes ─────────────────────────────────────────────────────────────


class ProcessNode(Base):
    __tablename__ = "process_nodes"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    name: Mapped[str] = mapped_column(Text, nullable=False)
    department: Mapped[Optional[str]] = mapped_column(Text)
    node_type: Mapped[str] = mapped_column(Text, nullable=False, default="process")
    description: Mapped[Optional[str]] = mapped_column(Text)
    owner_role: Mapped[Optional[str]] = mapped_column(Text)
    avg_delay_days: Mapped[Optional[float]] = mapped_column(Numeric)
    annual_cost_eur: Mapped[Optional[float]] = mapped_column(Numeric)
    confidence: Mapped[Optional[float]] = mapped_column(Numeric)
    x_pos: Mapped[Optional[float]] = mapped_column(Numeric)
    y_pos: Mapped[Optional[float]] = mapped_column(Numeric)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


# ── Process Edges ─────────────────────────────────────────────────────────────


class ProcessEdge(Base):
    __tablename__ = "process_edges"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    source_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("process_nodes.id", ondelete="CASCADE"))
    target_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("process_nodes.id", ondelete="CASCADE"))
    label: Mapped[Optional[str]] = mapped_column(Text)
    avg_delay_days: Mapped[Optional[float]] = mapped_column(Numeric)
    friction_score: Mapped[Optional[float]] = mapped_column(Numeric)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0)


# ── Bottlenecks ───────────────────────────────────────────────────────────────


class Bottleneck(Base):
    __tablename__ = "bottlenecks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    node_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("process_nodes.id"))
    edge_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("process_edges.id"))
    severity: Mapped[str] = mapped_column(Text, nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text)
    department: Mapped[Optional[str]] = mapped_column(Text)
    owner_role: Mapped[Optional[str]] = mapped_column(Text)
    avg_delay_days: Mapped[Optional[float]] = mapped_column(Numeric)
    annual_cost_eur: Mapped[Optional[float]] = mapped_column(Numeric)
    action_confidence: Mapped[Optional[float]] = mapped_column(Numeric)
    suggested_actions: Mapped[Optional[dict]] = mapped_column(JSONB)
    evidence_signal_ids: Mapped[Optional[List[uuid.UUID]]] = mapped_column(ARRAY(UUID(as_uuid=True)))
    status: Mapped[str] = mapped_column(Text, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)


# ── Mirror Reports ────────────────────────────────────────────────────────────


class MirrorReport(Base):
    __tablename__ = "mirror_reports"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    total_bottlenecks: Mapped[Optional[int]] = mapped_column(Integer)
    total_annual_cost_eur: Mapped[Optional[float]] = mapped_column(Numeric)
    avg_confidence: Mapped[Optional[float]] = mapped_column(Numeric)
    interviews_completed: Mapped[Optional[int]] = mapped_column(Integer)
    signals_processed: Mapped[Optional[int]] = mapped_column(Integer)
    report_json: Mapped[Optional[dict]] = mapped_column(JSONB)
    executive_summary: Mapped[Optional[str]] = mapped_column(Text)
    is_current: Mapped[bool] = mapped_column(Boolean, default=True)

    __table_args__ = (
        Index("mirror_reports_current_idx", "org_id", unique=True, postgresql_where="is_current = true"),
    )


# ── GDPR Audit Log ────────────────────────────────────────────────────────────


class GDPRAuditLog(Base):
    __tablename__ = "gdpr_audit_log"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id"))
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[Optional[dict]] = mapped_column(JSONB)
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    performed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True))


# ── Pseudonym Map ─────────────────────────────────────────────────────────────


class OrgPseudonymMap(Base):
    __tablename__ = "org_pseudonym_map"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    org_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("organisations.id", ondelete="CASCADE"))
    real_identifier_hash: Mapped[str] = mapped_column(Text, nullable=False)
    pseudonym: Mapped[str] = mapped_column(Text, nullable=False)
    identifier_type: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    __table_args__ = (UniqueConstraint("org_id", "real_identifier_hash", name="uq_org_identifier"),)
