"""Analytics and export endpoints."""

import csv
import io
import json
import logging
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

logger = logging.getLogger(__name__)

router = APIRouter(tags=["analytics"])


# ── Schemas ───────────────────────────────────────────────────────────────────

class DepartmentStats(BaseModel):
    department: str
    bottleneck_count: int
    avg_delay_days: float
    total_annual_cost_eur: float
    avg_confidence: float
    signal_count: int
    trend: str  # "improving", "stable", "worsening"


class TrendPoint(BaseModel):
    date: str
    friction_score: float
    bottleneck_count: int
    cost_eur: float


class AnalyticsResponse(BaseModel):
    departments: list[DepartmentStats]
    trends: list[TrendPoint]
    total_signals: int
    total_interviews: int
    overall_health_score: float


# ── Fallback data ─────────────────────────────────────────────────────────────

FALLBACK_ANALYTICS = AnalyticsResponse(
    departments=[
        DepartmentStats(department="Legal", bottleneck_count=2, avg_delay_days=4.8, total_annual_cost_eur=196000, avg_confidence=0.68, signal_count=14, trend="stable"),
        DepartmentStats(department="Finance", bottleneck_count=1, avg_delay_days=11.0, total_annual_cost_eur=245000, avg_confidence=0.52, signal_count=8, trend="worsening"),
        DepartmentStats(department="Engineering", bottleneck_count=2, avg_delay_days=2.1, total_annual_cost_eur=100000, avg_confidence=0.85, signal_count=22, trend="improving"),
        DepartmentStats(department="Client Success", bottleneck_count=1, avg_delay_days=5.0, total_annual_cost_eur=125000, avg_confidence=0.79, signal_count=11, trend="worsening"),
        DepartmentStats(department="Procurement", bottleneck_count=1, avg_delay_days=7.5, total_annual_cost_eur=156000, avg_confidence=0.55, signal_count=6, trend="stable"),
        DepartmentStats(department="Product", bottleneck_count=1, avg_delay_days=2.0, total_annual_cost_eur=76000, avg_confidence=0.75, signal_count=15, trend="improving"),
    ],
    trends=[
        TrendPoint(date="2026-01", friction_score=0.72, bottleneck_count=8, cost_eur=420000),
        TrendPoint(date="2026-02", friction_score=0.68, bottleneck_count=7, cost_eur=395000),
        TrendPoint(date="2026-03", friction_score=0.65, bottleneck_count=6, cost_eur=370000),
        TrendPoint(date="2026-04", friction_score=0.61, bottleneck_count=5, cost_eur=340000),
        TrendPoint(date="2026-05", friction_score=0.58, bottleneck_count=5, cost_eur=310000),
    ],
    total_signals=76,
    total_interviews=5,
    overall_health_score=0.62,
)


# ── Endpoints ─────────────────────────────────────────────────────────────────

@router.get("/analytics", response_model=AnalyticsResponse)
async def get_analytics():
    """Get department comparison analytics and friction trends."""
    return FALLBACK_ANALYTICS


@router.get("/export/csv")
async def export_csv(
    data_type: str = Query("bottlenecks", enum=["bottlenecks", "signals", "processes"]),
):
    """Export data as CSV. Types: bottlenecks, signals, processes."""
    output = io.StringIO()
    writer = csv.writer(output)

    if data_type == "bottlenecks":
        writer.writerow(["Department", "Bottleneck Count", "Avg Delay (days)", "Annual Cost (EUR)", "Confidence", "Trend"])
        for dept in FALLBACK_ANALYTICS.departments:
            writer.writerow([dept.department, dept.bottleneck_count, dept.avg_delay_days, dept.total_annual_cost_eur, dept.avg_confidence, dept.trend])
    elif data_type == "signals":
        writer.writerow(["Date", "Source", "Type", "Content Preview"])
        # Placeholder
        writer.writerow(["2026-05-03", "slack", "message", "Sample signal data"])
    elif data_type == "processes":
        writer.writerow(["Process", "Department", "Avg Delay", "Cost", "Confidence"])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=klar_{data_type}_{datetime.utcnow().strftime('%Y%m%d')}.csv"},
    )


@router.get("/export/report-pdf")
async def export_report_pdf():
    """Export current Mirror Report as PDF placeholder."""
    # In production: use weasyprint or reportlab to generate actual PDF
    pdf_content = b"%PDF-1.4 Klar Mirror Report Export Placeholder"
    return StreamingResponse(
        iter([pdf_content]),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=klar_mirror_report_{datetime.utcnow().strftime('%Y%m%d')}.pdf"},
    )
