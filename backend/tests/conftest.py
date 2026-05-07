"""Shared test fixtures for Klar backend tests."""

import json
import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest


# ── Deterministic UUIDs for testing ───────────────────────────────────────────
TEST_ORG_ID = uuid.UUID("00000000-0000-0000-0000-000000000001")
TEST_USER_ID = uuid.UUID("00000000-0000-0000-0000-000000000002")
TEST_INTERVIEW_ID = uuid.UUID("00000000-0000-0000-0000-000000000003")


@pytest.fixture
def org_id():
    return TEST_ORG_ID


@pytest.fixture
def user_id():
    return TEST_USER_ID


@pytest.fixture
def sample_signals():
    """Generate a list of sample signal dicts for testing."""
    base_time = datetime.utcnow()
    return [
        {
            "source": "slack",
            "signal_type": "message",
            "content_text": "Can someone from legal review the Meridian contract? Been waiting since Tuesday.",
            "actor_email": "alice@demo.eu",
            "occurred_at": base_time - timedelta(hours=2),
        },
        {
            "source": "jira",
            "signal_type": "ticket",
            "content_text": "KL-142: Onboarding template needs update for new compliance requirements",
            "actor_email": "bob@demo.eu",
            "occurred_at": base_time - timedelta(hours=4),
        },
        {
            "source": "gmail",
            "signal_type": "message",
            "content_text": "Re: Proposal feedback — waiting on final numbers from finance team",
            "actor_email": "carol@demo.eu",
            "occurred_at": base_time - timedelta(hours=6),
        },
        {
            "source": "slack",
            "signal_type": "message",
            "content_text": "John mentioned he'll forward the budget to Sarah for review by Thursday",
            "actor_email": "dave@demo.eu",
            "occurred_at": base_time - timedelta(hours=8),
        },
        {
            "source": "gdrive",
            "signal_type": "document",
            "content_text": "Q2 Vendor Assessment Spreadsheet — last modified by procurement team",
            "actor_email": "eve@demo.eu",
            "occurred_at": base_time - timedelta(hours=10),
        },
    ]


@pytest.fixture
def sample_process_graph():
    """Sample process mining output for bottleneck detection testing."""
    return {
        "processes": [
            {"name": "Lead Qualification", "department": "Sales", "node_type": "process", "owner_role": "Sales Rep", "avg_delay_days": 0.5, "confidence": 0.82},
            {"name": "Legal Review", "department": "Legal", "node_type": "process", "owner_role": "Legal Counsel", "avg_delay_days": 4.1, "confidence": 0.68},
            {"name": "Client Onboarding", "department": "Operations", "node_type": "process", "owner_role": "Onboarding Mgr", "avg_delay_days": 1.8, "confidence": 0.79},
            {"name": "Budget Approval", "department": "Finance", "node_type": "decision", "owner_role": "CFO", "avg_delay_days": 11.0, "confidence": 0.52},
        ],
        "edges": [
            {"source": "Lead Qualification", "target": "Legal Review", "label": "Qualified → Legal", "avg_delay_days": 1.8, "friction_indicators": ["informal Slack requests"]},
            {"source": "Legal Review", "target": "Client Onboarding", "label": "Approved → Onboarding", "avg_delay_days": 3.0, "friction_indicators": ["single reviewer"]},
        ],
        "bottlenecks": [],
    }


@pytest.fixture
def synthetic_org_data():
    """Load the synthetic org fixture."""
    fixture_path = Path(__file__).parent.parent / "tests" / "fixtures" / "synthetic_org.json"
    if fixture_path.exists():
        return json.loads(fixture_path.read_text(encoding="utf-8"))
    return {"organisation": {"name": "Test Org"}, "signals": [], "interviews": []}


@pytest.fixture
def mock_db_session():
    """Mock async database session."""
    session = AsyncMock()
    session.execute = AsyncMock()
    session.commit = AsyncMock()
    session.rollback = AsyncMock()
    session.close = AsyncMock()
    return session
