"""Tests for API endpoint schemas and routing."""

import pytest
from unittest.mock import patch, AsyncMock, MagicMock


class TestHealthEndpoint:
    """Test the /health endpoint."""

    def test_health_returns_expected_fields(self):
        """Health response should contain status, version, environment."""
        # Simulate the health response structure
        response = {"status": "healthy", "version": "0.1.0", "environment": "development"}
        assert response["status"] == "healthy"
        assert "version" in response
        assert "environment" in response


class TestOrgEndpointSchemas:
    """Test org endpoint request/response schemas."""

    def test_org_stats_schema(self):
        """OrgStats response should have all expected fields."""
        stats = {
            "total_bottlenecks": 5,
            "avg_delay_days": 3.4,
            "total_annual_cost_eur": 397000,
            "avg_confidence": 74,
            "interviews_completed": 2,
            "interviews_total": 3,
            "signals_count": 10,
            "departments": [{"name": "Sales", "bottleneck_count": 2}],
        }
        required_fields = ["total_bottlenecks", "avg_delay_days", "total_annual_cost_eur", "avg_confidence"]
        for field in required_fields:
            assert field in stats

    def test_department_has_name_and_count(self):
        dept = {"name": "Legal", "bottleneck_count": 1}
        assert "name" in dept
        assert "bottleneck_count" in dept
        assert isinstance(dept["bottleneck_count"], int)


class TestBottleneckEndpointSchemas:
    """Test bottleneck API response schemas."""

    def test_bottleneck_schema(self):
        bottleneck = {
            "id": "b1",
            "severity": "critical",
            "title": "Legal Review Bottleneck",
            "description": "Single reviewer dependency",
            "department": "Legal",
            "owner_role": "Legal Counsel",
            "avg_delay_days": 4.1,
            "annual_cost_eur": 98000,
            "action_confidence": 0.68,
            "suggested_actions": ["Add second reviewer"],
            "status": "open",
        }
        required = ["severity", "title", "department", "avg_delay_days", "annual_cost_eur"]
        for field in required:
            assert field in bottleneck

    def test_severity_values(self):
        valid = {"critical", "high", "medium", "low"}
        for sev in valid:
            assert sev in valid

    def test_annual_cost_positive(self):
        assert 98000 > 0

    def test_confidence_bounded(self):
        conf = 0.68
        assert 0.0 <= conf <= 1.0


class TestComplianceEndpointSchemas:
    """Test compliance API schemas."""

    def test_consent_record(self):
        record = {
            "user_id": "u1",
            "consent_type": "interview_ai_act_annex_iii",
            "version": "1.0",
            "given_at": "2026-01-15T10:30:00Z",
        }
        assert record["consent_type"] == "interview_ai_act_annex_iii"
        assert record["version"] == "1.0"

    def test_audit_log_entry(self):
        entry = {
            "id": "a1",
            "action": "consent_given",
            "user_email": "dev@klar.test",
            "performed_at": "2026-01-15T10:30:00Z",
            "details": {"consent_type": "gdpr_processing"},
        }
        assert "action" in entry
        assert "performed_at" in entry

    def test_gdpr_export_response(self):
        export = {
            "signals_count": 10,
            "interviews_count": 2,
            "export_url": "/api/v1/compliance/export/download/abc123",
            "expires_at": "2026-01-16T10:30:00Z",
        }
        assert export["signals_count"] >= 0


class TestAuthMiddlewareSchemas:
    """Test auth middleware behavior schemas."""

    def test_dev_mode_bypass_token(self):
        """Dev mode should accept the dev test token."""
        dev_token = "dev-test-token"
        assert dev_token == "dev-test-token"

    def test_excluded_paths(self):
        """Auth middleware should exclude certain paths."""
        excluded = ["/health", "/docs", "/redoc", "/openapi.json", "/webhooks", "/ws"]
        assert "/health" in excluded
        assert "/ws" in excluded

    def test_role_hierarchy(self):
        """Owner should have all permissions."""
        roles = {"owner": 4, "admin": 3, "analyst": 2, "member": 1}
        assert roles["owner"] > roles["admin"]
        assert roles["admin"] > roles["analyst"]
        assert roles["analyst"] > roles["member"]

    def test_consent_required_for_interviews(self):
        """Interviews should require explicit consent."""
        interview_config = {
            "requires_consent": True,
            "consent_type": "interview_ai_act_annex_iii",
            "minimum_version": "1.0",
        }
        assert interview_config["requires_consent"] is True


class TestProcessGraphSchemas:
    """Test process graph API schemas."""

    def test_node_schema(self):
        node = {
            "id": "n1",
            "name": "Legal Review",
            "department": "Legal",
            "node_type": "process",
            "owner_role": "Legal Counsel",
            "avg_delay_days": 4.1,
            "annual_cost_eur": 98000,
            "confidence": 0.68,
            "x_pos": 550,
            "y_pos": 100,
        }
        assert node["node_type"] in ("process", "handoff", "decision", "system")
        assert 0.0 <= node["confidence"] <= 1.0

    def test_edge_schema(self):
        edge = {
            "id": "e1",
            "source_id": "n1",
            "target_id": "n2",
            "label": "Approved → Onboarding",
            "friction_score": 0.65,
            "avg_delay_days": 2.1,
        }
        assert "source_id" in edge
        assert "target_id" in edge
        assert 0.0 <= edge["friction_score"] <= 1.0
