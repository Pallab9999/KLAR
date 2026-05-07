"""Integration management endpoints — OAuth flows and CRUD."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.middleware import get_current_user, require_role
from app.db.models import Integration
from app.db.session import get_session
from app.modules.integrations.connectors.slack import SlackConnector
from app.modules.integrations.connectors.gmail import GmailConnector
from app.modules.integrations.connectors.jira import JiraConnector
from app.modules.integrations.connectors.gdrive import GDriveConnector
from app.modules.integrations.encryption import encrypt_token
from app.modules.integrations.schemas import AuthURLResponse, IntegrationCreate, IntegrationResponse, OAuthCallbackRequest

router = APIRouter(tags=["integrations"])

CONNECTORS = {"slack": SlackConnector, "gmail": GmailConnector, "jira": JiraConnector, "gdrive": GDriveConnector}


@router.get("/", response_model=list[IntegrationResponse])
async def list_integrations(request: Request, session: AsyncSession = Depends(get_session)):
    user = get_current_user(request)
    result = await session.execute(select(Integration).where(Integration.org_id == user.org_id))
    return result.scalars().all()


@router.post("/", response_model=AuthURLResponse, status_code=201)
async def create_integration(body: IntegrationCreate, request: Request, session: AsyncSession = Depends(get_session)):
    """Start an OAuth flow for a new integration."""
    user = require_role("owner", "admin")(request)
    if body.provider not in CONNECTORS:
        raise HTTPException(status_code=400, detail=f"Unsupported provider. Supported: {list(CONNECTORS.keys())}")

    integration = Integration(org_id=user.org_id, provider=body.provider, status="pending")
    session.add(integration)
    await session.flush()

    connector = CONNECTORS[body.provider]()
    redirect_uri = f"http://localhost:3000/api/auth/callback/{body.provider}"
    auth_url = await connector.get_auth_url(str(user.org_id), redirect_uri)

    await session.commit()
    return AuthURLResponse(auth_url=auth_url, integration_id=integration.id)


@router.post("/{integration_id}/callback", response_model=IntegrationResponse)
async def oauth_callback(integration_id: UUID, body: OAuthCallbackRequest, request: Request, session: AsyncSession = Depends(get_session)):
    """Complete OAuth flow with authorization code."""
    user = require_role("owner", "admin")(request)
    result = await session.execute(select(Integration).where(Integration.id == integration_id, Integration.org_id == user.org_id))
    integration = result.scalar_one_or_none()
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    connector = CONNECTORS[integration.provider]()
    redirect_uri = f"http://localhost:3000/api/auth/callback/{integration.provider}"

    try:
        token = await connector.exchange_code(str(user.org_id), body.code, redirect_uri)
    except ValueError as e:
        integration.status = "error"
        await session.commit()
        raise HTTPException(status_code=400, detail=str(e))

    integration.oauth_token = encrypt_token(token)
    integration.scopes = token.scopes
    integration.status = "active"
    await session.commit()
    await session.refresh(integration)
    return integration


@router.delete("/{integration_id}", status_code=204)
async def revoke_integration(integration_id: UUID, request: Request, session: AsyncSession = Depends(get_session)):
    user = require_role("owner", "admin")(request)
    result = await session.execute(select(Integration).where(Integration.id == integration_id, Integration.org_id == user.org_id))
    integration = result.scalar_one_or_none()
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")
    integration.status = "revoked"
    integration.oauth_token = None
    await session.commit()
