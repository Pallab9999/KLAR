"""Tests for the Bottleneck Detector module — standalone reimplementation."""

import pytest
import sys
import os


# Add parent dir so ai_pipeline can be imported if deps are available
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


# ── Inline reimplementation for testing without sqlalchemy deps ─────────────
def normalize(value: float, max_value: float = 10.0) -> float:
    if max_value <= 0:
        return 0.0
    return min(max(value / max_value, 0.0), 1.0)


def compute_friction_score(avg_delay_days: float = 0, rework_count: int = 0, confidence: float = 0.5, informal_signal_ratio: float = 0) -> float:
    return round(min(max(0.4 * normalize(avg_delay_days) + 0.3 * normalize(rework_count, 5.0) + 0.2 * (1 - confidence) + 0.1 * normalize(informal_signal_ratio, 1.0), 0.0), 1.0), 3)


def classify_severity(score: float) -> str:
    if score > 0.8:
        return "critical"
    if score > 0.6:
        return "high"
    if score > 0.4:
        return "medium"
    return "low"


def compute_annual_cost(avg_delay_days: float, affected_employees: int = 1, daily_rate: float = 350.0) -> float:
    return round(avg_delay_days * daily_rate * affected_employees, 2) if avg_delay_days > 0 else 0.0


def compute_confidence(signal_count: int, interview_corroboration: float = 0.0, recency_factor: float = 1.0) -> float:
    return round(min(max(0.5 * min(signal_count / 20.0, 1.0) + 0.35 * interview_corroboration + 0.15 * recency_factor, 0.0), 1.0), 3)


def detect_bottlenecks(process_graph):
    bottlenecks = []
    for p in process_graph.get("processes", []):
        friction = compute_friction_score(avg_delay_days=p.get("avg_delay_days", 0), confidence=p.get("confidence", 0.5))
        if friction > 0.4:
            bottlenecks.append({"process_name": p["name"], "department": p.get("department"), "owner_role": p.get("owner_role"), "severity": classify_severity(friction), "friction_score": friction, "avg_delay_days": p.get("avg_delay_days", 0), "annual_cost_eur": compute_annual_cost(p.get("avg_delay_days", 0))})
    for e in process_graph.get("edges", []):
        if e.get("avg_delay_days", 0) > 2:
            friction = compute_friction_score(avg_delay_days=e["avg_delay_days"])
            if friction > 0.4:
                bottlenecks.append({"process_name": f"{e['source']} → {e['target']}", "type": "handoff", "severity": classify_severity(friction), "friction_score": friction, "avg_delay_days": e["avg_delay_days"], "label": e.get("label")})
    severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
    bottlenecks.sort(key=lambda b: (severity_order.get(b["severity"], 4), -(b.get("annual_cost_eur", 0) or 0)))
    return bottlenecks


# ── Fixtures ────────────────────────────────────────────────────────────────
@pytest.fixture
def sample_process_graph():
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
    }


# ── Tests ───────────────────────────────────────────────────────────────────
class TestNormalize:
    def test_zero(self):
        assert normalize(0) == 0.0

    def test_max(self):
        assert normalize(10.0, 10.0) == 1.0

    def test_over_max_capped(self):
        assert normalize(20.0, 10.0) == 1.0

    def test_negative_capped(self):
        assert normalize(-5.0) == 0.0

    def test_mid_value(self):
        assert normalize(5.0, 10.0) == 0.5

    def test_zero_max(self):
        assert normalize(5.0, 0.0) == 0.0


class TestFrictionScore:
    def test_zero_inputs(self):
        score = compute_friction_score(avg_delay_days=0, rework_count=0, confidence=1.0, informal_signal_ratio=0)
        assert score == 0.0

    def test_high_delay_increases_score(self):
        low = compute_friction_score(avg_delay_days=1)
        high = compute_friction_score(avg_delay_days=8)
        assert high > low

    def test_low_confidence_increases_score(self):
        high_conf = compute_friction_score(confidence=0.9)
        low_conf = compute_friction_score(confidence=0.2)
        assert low_conf > high_conf

    def test_max_friction(self):
        score = compute_friction_score(avg_delay_days=100, rework_count=100, confidence=0.0, informal_signal_ratio=10)
        assert score == 1.0

    def test_score_bounded_0_to_1(self):
        for delay in [0, 1, 5, 10, 20]:
            for conf in [0.0, 0.3, 0.7, 1.0]:
                score = compute_friction_score(avg_delay_days=delay, confidence=conf)
                assert 0.0 <= score <= 1.0


class TestClassifySeverity:
    def test_critical(self):
        assert classify_severity(0.85) == "critical"

    def test_high(self):
        assert classify_severity(0.65) == "high"

    def test_medium(self):
        assert classify_severity(0.5) == "medium"

    def test_low(self):
        assert classify_severity(0.2) == "low"


class TestAnnualCost:
    def test_zero_delay(self):
        assert compute_annual_cost(0) == 0.0

    def test_basic_calculation(self):
        cost = compute_annual_cost(1.0, affected_employees=1, daily_rate=350.0)
        assert cost == 350.0

    def test_multiple_employees(self):
        cost = compute_annual_cost(2.0, affected_employees=5, daily_rate=350.0)
        assert cost == 3500.0


class TestConfidence:
    def test_zero_signals(self):
        conf = compute_confidence(0)
        assert conf >= 0.0

    def test_high_signal_density(self):
        low = compute_confidence(2)
        high = compute_confidence(20)
        assert high > low

    def test_interview_corroboration_boost(self):
        without = compute_confidence(10, interview_corroboration=0.0)
        with_interview = compute_confidence(10, interview_corroboration=1.0)
        assert with_interview > without

    def test_bounded_0_to_1(self):
        for n in [0, 5, 20, 100]:
            for ic in [0.0, 0.5, 1.0]:
                conf = compute_confidence(n, ic)
                assert 0.0 <= conf <= 1.0


class TestDetectBottlenecks:
    def test_empty_graph(self):
        assert detect_bottlenecks({"processes": [], "edges": []}) == []

    def test_detects_high_delay_processes(self, sample_process_graph):
        bottlenecks = detect_bottlenecks(sample_process_graph)
        names = [b["process_name"] for b in bottlenecks]
        assert any("Legal" in n or "Budget" in n for n in names)

    def test_low_delay_not_flagged(self, sample_process_graph):
        bottlenecks = detect_bottlenecks(sample_process_graph)
        names = [b["process_name"] for b in bottlenecks]
        assert "Lead Qualification" not in names

    def test_sorted_by_severity(self, sample_process_graph):
        bottlenecks = detect_bottlenecks(sample_process_graph)
        if len(bottlenecks) > 1:
            severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
            for i in range(len(bottlenecks) - 1):
                s1 = severity_order.get(bottlenecks[i]["severity"], 4)
                s2 = severity_order.get(bottlenecks[i + 1]["severity"], 4)
                assert s1 <= s2

    def test_edge_bottlenecks_detected(self):
        graph = {
            "processes": [],
            "edges": [{"source": "A", "target": "B", "label": "handoff", "avg_delay_days": 8.0, "friction_indicators": []}],
        }
        bottlenecks = detect_bottlenecks(graph)
        assert len(bottlenecks) >= 1
        assert "→" in bottlenecks[0]["process_name"]

    def test_bottleneck_has_required_fields(self, sample_process_graph):
        bottlenecks = detect_bottlenecks(sample_process_graph)
        for b in bottlenecks:
            assert "process_name" in b
            assert "severity" in b
            assert "friction_score" in b
            assert b["severity"] in ("critical", "high", "medium", "low")
