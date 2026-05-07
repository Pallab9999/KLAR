"""Bottleneck detection and scoring."""

from typing import Any, Dict, List


def normalize(value: float, max_value: float = 10.0) -> float:
    if max_value <= 0:
        return 0.0
    return min(max(value / max_value, 0.0), 1.0)


def compute_friction_score(avg_delay_days: float = 0, rework_count: int = 0, confidence: float = 0.5, informal_signal_ratio: float = 0) -> float:
    """Weighted friction score: 40% delay + 30% rework + 20% uncertainty + 10% informal."""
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
    """50% signal density (capped at 20) + 35% interview corroboration + 15% recency."""
    return round(min(max(0.5 * min(signal_count / 20.0, 1.0) + 0.35 * interview_corroboration + 0.15 * recency_factor, 0.0), 1.0), 3)


def detect_bottlenecks(process_graph: Dict[str, Any]) -> List[Dict[str, Any]]:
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
