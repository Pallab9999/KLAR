"""Mirror Report, process graph, bottleneck, and signals endpoints."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user
from fastapi.responses import StreamingResponse
from app.db.models import Bottleneck, MirrorReport, ProcessEdge, ProcessNode, Signal
from app.db.session import get_session
from app.modules.ai_engine.agents.resolution_agent import execute_bottleneck_resolution
from ai_pipeline.simulation import run_process_simulation
from ai_pipeline.chat_agent import generate_chat_stream
from app.modules.reports.schemas import (
    BottleneckResponse,
    MirrorReportDetailResponse,
    MirrorReportResponse,
    NodePositionUpdate,
    ProcessEdgeResponse,
    ProcessGraphResponse,
    ProcessNodeResponse,
    SignalResponse,
)

router = APIRouter(tags=["reports"])


# ── Mirror Reports ────────────────────────────────────────────────────────────


@router.get("/current", response_model=MirrorReportDetailResponse)
async def get_current_report(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(MirrorReport).where(MirrorReport.org_id == user.org_id, MirrorReport.is_current == True))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="No report generated yet")
    return report


@router.get("/history", response_model=list[MirrorReportResponse])
async def get_report_history(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(MirrorReport).where(MirrorReport.org_id == user.org_id).order_by(MirrorReport.version.desc()))
    return result.scalars().all()


@router.get("/{report_id}", response_model=MirrorReportDetailResponse)
async def get_report(report_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(MirrorReport).where(MirrorReport.id == report_id, MirrorReport.org_id == user.org_id))
    report = result.scalar_one_or_none()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


# ── Bottlenecks ───────────────────────────────────────────────────────────────


@router.get("/bottlenecks/", response_model=list[BottleneckResponse])
async def list_bottlenecks(
    request: Request,
    severity: str = None,
    department: str = None,
    status: str = "open",
    session: AsyncSession = Depends(get_session),
):
    user = get_current_user(request)
    query = select(Bottleneck).where(Bottleneck.org_id == user.org_id)
    if severity:
        query = query.where(Bottleneck.severity == severity)
    if department:
        query = query.where(Bottleneck.department == department)
    if status:
        query = query.where(Bottleneck.status == status)
    query = query.order_by(Bottleneck.severity.asc(), Bottleneck.annual_cost_eur.desc())
    result = await session.execute(query)
    return result.scalars().all()


@router.post("/bottlenecks/{bottleneck_id}/resolve")
async def resolve_bottleneck(
    bottleneck_id: UUID,
    request: Request,
    session: AsyncSession = Depends(get_session)
):
    """Trigger the LangGraph action agent to auto-resolve the bottleneck."""
    user = get_current_user(request)
    
    result = await session.execute(
        select(Bottleneck).where(Bottleneck.id == bottleneck_id, Bottleneck.org_id == user.org_id)
    )
    bottleneck = result.scalar_one_or_none()
    if not bottleneck:
        raise HTTPException(status_code=404, detail="Bottleneck not found")
        
    if bottleneck.status == "resolved":
        raise HTTPException(status_code=400, detail="Bottleneck is already resolved")

    # Trigger agent
    actions = bottleneck.suggested_actions or []
    if isinstance(actions, str):
        actions = [actions]
        
    try:
        agent_result = await execute_bottleneck_resolution(
            str(bottleneck.id),
            bottleneck.title,
            bottleneck.description or "",
            actions
        )
        
        # In a real app we'd save the agent log and update status
        bottleneck.status = "in_progress"
        await session.commit()
        
        return {"status": "success", "agent_response": agent_result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Process Graph ─────────────────────────────────────────────────────────────


@router.get("/process-graph/", response_model=ProcessGraphResponse)
async def get_process_graph(request: Request, department: str = None, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    nodes_q = select(ProcessNode).where(ProcessNode.org_id == user.org_id)
    if department:
        nodes_q = nodes_q.where(ProcessNode.department == department)
    nodes = (await session.execute(nodes_q)).scalars().all()
    edges = (await session.execute(select(ProcessEdge).where(ProcessEdge.org_id == user.org_id))).scalars().all()
    return ProcessGraphResponse(
        nodes=[ProcessNodeResponse.model_validate(n) for n in nodes],
        edges=[ProcessEdgeResponse.model_validate(e) for e in edges],
    )


@router.patch("/process-graph/nodes/{node_id}/position")
async def update_node_position(node_id: UUID, body: NodePositionUpdate, request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(ProcessNode).where(ProcessNode.id == node_id, ProcessNode.org_id == user.org_id))
    node = result.scalar_one_or_none()
    if not node:
        raise HTTPException(status_code=404, detail="Node not found")
    node.x_pos = body.x_pos
    node.y_pos = body.y_pos
    await session.commit()
    return {"status": "ok"}


@router.post("/process-graph/simulate")
async def simulate_process_changes(
    request: Request,
    modifications: dict,
    session: AsyncSession = Depends(get_session)
):
    """Run a Monte Carlo simulation on the process graph."""
    user = get_current_user(request)
    
    nodes = (await session.execute(select(ProcessNode).where(ProcessNode.org_id == user.org_id))).scalars().all()
    edges = (await session.execute(select(ProcessEdge).where(ProcessEdge.org_id == user.org_id))).scalars().all()
    
    node_dicts = [{"id": n.id, "avg_delay_days": float(n.avg_delay_days or 0)} for n in nodes]
    edge_dicts = [{"source": e.source_id, "target": e.target_id} for e in edges]
    
    result = run_process_simulation(node_dicts, edge_dicts, modifications=modifications)
    return result.model_dump()


# ── Signals ───────────────────────────────────────────────────────────────────


@router.get("/signals/", response_model=list[SignalResponse])
async def list_signals(
    request: Request,
    source: str = None,
    limit: int = Query(default=50, le=200),
    session: AsyncSession = Depends(get_session),
):
    user = get_current_user(request)
    query = select(Signal).where(Signal.org_id == user.org_id)
    if source:
        query = query.where(Signal.source == source)
    query = query.order_by(Signal.occurred_at.desc()).limit(limit)
    result = await session.execute(query)
    return result.scalars().all()


@router.get("/chat/stream")
async def chat_stream(query: str, request: Request):
    """Stream a RAG response from Klar Chat."""
    user = get_current_user(request)
    return StreamingResponse(
        generate_chat_stream(user.org_id, query), 
        media_type="text/event-stream"
    )

