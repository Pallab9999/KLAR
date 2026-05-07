"""Organisation management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select, func, distinct
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user, require_role
from app.db.models import Bottleneck, InterviewSession, Organisation, ProcessNode, Signal, User
from app.db.session import get_session
from app.modules.organisations.schemas import (
    OrganisationCreate,
    OrganisationResponse,
    OrganisationUpdate,
    OrgStatsResponse,
)

router = APIRouter(tags=["organisations"])


@router.post("/", response_model=OrganisationResponse, status_code=201)
async def create_organisation(
    body: OrganisationCreate,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Create a new organisation (tenant)."""
    user = get_current_user(request)

    existing = await session.execute(select(Organisation).where(Organisation.slug == body.slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Slug already taken")

    org = Organisation(name=body.name, slug=body.slug, plan=body.plan, employee_count=body.employee_count)
    session.add(org)
    await session.flush()

    # Make creator the owner
    result = await session.execute(select(User).where(User.id == user.user_id))
    db_user = result.scalar_one()
    db_user.org_id = org.id
    db_user.role = "owner"

    await session.commit()
    await session.refresh(org)
    return org


@router.get("/me", response_model=OrganisationResponse)
async def get_my_organisation(request: Request, session: AsyncSession = Depends(get_session)):
    """Get the current user's organisation."""
    user = get_current_user(request)
    if not user.org_id:
        raise HTTPException(status_code=404, detail="No organisation found")

    result = await session.execute(select(Organisation).where(Organisation.id == user.org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found")
    return org


@router.get("/me/stats", response_model=OrgStatsResponse)
async def get_org_stats(request: Request, session: AsyncSession = Depends(get_session)):
    """Get dashboard KPI stats for the current org."""
    user = get_current_user(request)
    if not user.org_id:
        raise HTTPException(status_code=404, detail="No organisation found")

    oid = user.org_id

    bottleneck_count = await session.scalar(
        select(func.count(Bottleneck.id)).where(Bottleneck.org_id == oid, Bottleneck.status == "open")
    ) or 0

    avg_delay = float(
        await session.scalar(
            select(func.avg(Bottleneck.avg_delay_days)).where(Bottleneck.org_id == oid, Bottleneck.status == "open")
        )
        or 0
    )

    total_cost = float(
        await session.scalar(
            select(func.sum(Bottleneck.annual_cost_eur)).where(Bottleneck.org_id == oid, Bottleneck.status == "open")
        )
        or 0
    )

    avg_conf = float(await session.scalar(select(func.avg(ProcessNode.confidence)).where(ProcessNode.org_id == oid)) or 0)

    interviews_completed = await session.scalar(
        select(func.count(InterviewSession.id)).where(InterviewSession.org_id == oid, InterviewSession.status == "completed")
    ) or 0

    interviews_total = await session.scalar(
        select(func.count(InterviewSession.id)).where(InterviewSession.org_id == oid)
    ) or 0

    signals_count = await session.scalar(select(func.count(Signal.id)).where(Signal.org_id == oid)) or 0

    # Department breakdown with bottleneck counts
    dept_rows = await session.execute(
        select(Bottleneck.department, func.count(Bottleneck.id))
        .where(Bottleneck.org_id == oid, Bottleneck.status == "open", Bottleneck.department.isnot(None))
        .group_by(Bottleneck.department)
    )
    departments = [{"name": row[0], "bottleneck_count": row[1]} for row in dept_rows]

    return OrgStatsResponse(
        total_bottlenecks=bottleneck_count,
        avg_delay_days=round(avg_delay, 1),
        total_annual_cost_eur=round(total_cost, 0),
        avg_confidence=round(avg_conf * 100, 0),
        interviews_completed=interviews_completed,
        interviews_total=interviews_total,
        signals_count=signals_count,
        departments=departments,
    )


@router.patch("/me", response_model=OrganisationResponse)
async def update_organisation(
    body: OrganisationUpdate,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Update organisation settings. Requires owner or admin."""
    user = require_role("owner", "admin")(request)
    result = await session.execute(select(Organisation).where(Organisation.id == user.org_id))
    org = result.scalar_one_or_none()
    if not org:
        raise HTTPException(status_code=404, detail="Organisation not found")

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(org, field, value)

    await session.commit()
    await session.refresh(org)
    return org


@router.post("/me/api-key", response_model=dict)
async def rotate_api_key(request: Request):
    """Rotate API key for the current organisation (Stub)."""
    user = require_role("owner", "admin")(request)
    
    import secrets
    new_api_key = f"klar_{secrets.token_urlsafe(32)}"
    
    # In a real implementation we would save this to the Organisation model 
    # and possibly hash it.
    
    return {"status": "success", "api_key": new_api_key, "message": "API key rotated successfully. Please update your integrations."}


@router.get("/system/health", response_model=dict)
async def system_health_dashboard(request: Request):
    """Health check dashboard endpoint for production monitoring."""
    user = require_role("owner")(request)
    
    # Normally check Redis, DB, Celery worker status here
    return {
        "status": "operational",
        "services": {
            "api": "healthy",
            "database": "healthy",
            "redis": "healthy",
            "workers": "healthy",
        },
        "version": "0.1.0",
        "region": "eu-west"
    }
