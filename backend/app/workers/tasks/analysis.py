"""Analysis pipeline Celery tasks — wired with real logic."""

import asyncio
import json
import logging
from datetime import datetime
from uuid import uuid4

from sqlalchemy import select, func

from app.workers.celery_app import celery_app
from app.db.session import async_session_factory
from app.db.models import (
    Signal, InterviewSession, ProcessNode, ProcessEdge,
    Bottleneck, MirrorReport, Organisation,
)

logger = logging.getLogger(__name__)


def _run_async(coro):
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=120)
def run_analysis(self, org_id: str):
    """Full analysis pipeline: process mining → bottleneck detection → persist."""
    logger.info(f"Running analysis for org {org_id}")

    async def _analyse():
        from ai_pipeline.rag import retrieve_signals_for_analysis
        from ai_pipeline.process_miner import mine_processes
        from ai_pipeline.bottleneck_detector import detect_bottlenecks

        async with async_session_factory() as session:
            # 1. Retrieve signals
            signals = await retrieve_signals_for_analysis(session, org_id, limit=500)
            if not signals:
                logger.warning(f"No signals found for org {org_id}")
                return

            # 2. Load interviews
            iv_result = await session.execute(
                select(InterviewSession).where(
                    InterviewSession.org_id == org_id,
                    InterviewSession.status == "completed",
                )
            )
            interviews = iv_result.scalars().all()

            # 3. Get org info
            org_result = await session.execute(
                select(Organisation).where(Organisation.id == org_id)
            )
            org = org_result.scalar_one_or_none()
            employee_count = org.employee_count if org else 50

            # 4. Run process mining via Claude
            logger.info(f"Mining {len(signals)} signals + {len(interviews)} interviews")
            graph = await mine_processes(signals, interviews, employee_count=employee_count)

            # 5. Detect bottlenecks
            bottlenecks = detect_bottlenecks(graph)

            # 6. Persist process nodes
            for p in graph.get("processes", []):
                node = ProcessNode(
                    id=uuid4(), org_id=org_id, name=p["name"],
                    department=p.get("department"), node_type=p.get("node_type", "process"),
                    owner_role=p.get("owner_role"), avg_delay_days=p.get("avg_delay_days", 0),
                    annual_cost_eur=0, confidence=p.get("confidence", 0.5),
                )
                session.add(node)

            # 7. Persist edges
            for e in graph.get("edges", []):
                edge = ProcessEdge(
                    id=uuid4(), org_id=org_id,
                    source_id=None,  # Would resolve by name lookup
                    target_id=None,
                    label=e.get("label", ""),
                    avg_delay_days=e.get("avg_delay_days", 0),
                    friction_score=0,
                )
                session.add(edge)

            # 8. Persist bottlenecks
            for b in bottlenecks:
                bn = Bottleneck(
                    id=uuid4(), org_id=org_id,
                    process_name=b["process_name"],
                    severity=b["severity"],
                    title=b.get("process_name", "Untitled"),
                    description=f"Friction score: {b.get('friction_score', 0)}",
                    avg_delay_days=b.get("avg_delay_days", 0),
                    annual_cost_eur=b.get("annual_cost_eur", 0),
                    action_confidence=b.get("friction_score", 0),
                )
                session.add(bn)

            await session.commit()
            logger.info(f"Analysis complete: {len(graph.get('processes', []))} nodes, {len(bottlenecks)} bottlenecks")

            # 9. Trigger report generation
            generate_mirror_report.delay(org_id)

    try:
        _run_async(_analyse())
    except Exception as exc:
        logger.error(f"Analysis failed for org {org_id}: {exc}")
        self.retry(exc=exc)


@celery_app.task
def generate_mirror_report(org_id: str):
    """Generate a Mirror Report from the latest analysis results."""
    logger.info(f"Generating Mirror Report for org {org_id}")

    async def _generate():
        from ai_pipeline.report_builder import build_mirror_report

        async with async_session_factory() as session:
            # Load org
            org_result = await session.execute(
                select(Organisation).where(Organisation.id == org_id)
            )
            org = org_result.scalar_one_or_none()
            if not org:
                logger.error(f"Org {org_id} not found")
                return

            # Load latest bottlenecks
            bn_result = await session.execute(
                select(Bottleneck).where(Bottleneck.org_id == org_id)
                .order_by(Bottleneck.created_at.desc()).limit(20)
            )
            bottlenecks = bn_result.scalars().all()

            # Load process nodes for graph
            node_result = await session.execute(
                select(ProcessNode).where(ProcessNode.org_id == org_id)
            )
            nodes = node_result.scalars().all()

            # Counts
            signal_count = await session.execute(
                select(func.count(Signal.id)).where(Signal.org_id == org_id)
            )
            n_signals = signal_count.scalar() or 0

            interview_count = await session.execute(
                select(func.count(InterviewSession.id)).where(
                    InterviewSession.org_id == org_id,
                    InterviewSession.status == "completed",
                )
            )
            n_interviews = interview_count.scalar() or 0

            # Get latest report version
            latest = await session.execute(
                select(func.max(MirrorReport.version)).where(MirrorReport.org_id == org_id)
            )
            current_version = (latest.scalar() or 0) + 1

            # Build report via Claude
            process_graph = {
                "processes": [{"name": n.name, "department": n.department, "avg_delay_days": n.avg_delay_days} for n in nodes],
            }
            bottleneck_list = [
                {"title": b.title, "severity": b.severity, "annual_cost_eur": b.annual_cost_eur, "avg_delay_days": b.avg_delay_days}
                for b in bottlenecks
            ]

            report_data = await build_mirror_report(
                org_name=org.name,
                employee_count=org.employee_count,
                process_graph=process_graph,
                bottlenecks=bottleneck_list,
                n_interviews=n_interviews,
                n_signals=n_signals,
            )

            # Persist report
            report = MirrorReport(
                id=uuid4(), org_id=org_id, version=current_version,
                executive_summary=report_data.get("executive_summary", ""),
                process_graph=process_graph,
                kpis={
                    "total_bottlenecks": len(bottlenecks),
                    "total_annual_cost_eur": sum(b.annual_cost_eur or 0 for b in bottlenecks),
                    "avg_confidence": report_data.get("overall_confidence", 0),
                },
                generated_at=datetime.utcnow(),
            )
            session.add(report)
            await session.commit()

            logger.info(f"Mirror Report v{current_version} generated for org {org_id}")

    try:
        _run_async(_generate())
    except Exception as exc:
        logger.error(f"Report generation failed: {exc}")
