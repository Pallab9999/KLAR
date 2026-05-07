"""Stytch JWT authentication middleware and FastAPI dependencies."""

import logging
from typing import List, Optional
from uuid import UUID

from fastapi import HTTPException, Request
from sqlalchemy import select
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import settings
from app.db.models import User
from app.db.session import async_session_factory

logger = logging.getLogger(__name__)


class CurrentUser:
    """Authenticated user injected into request state by auth middleware."""

    def __init__(
        self,
        user_id: UUID,
        stytch_user_id: str,
        org_id: Optional[UUID],
        email: str,
        role: str,
        full_name: Optional[str] = None,
        interview_consent_at=None,
        gdpr_consent_at=None,
    ):
        self.user_id = user_id
        self.stytch_user_id = stytch_user_id
        self.org_id = org_id
        self.email = email
        self.role = role
        self.full_name = full_name
        self.interview_consent_at = interview_consent_at
        self.gdpr_consent_at = gdpr_consent_at


class StytchAuthMiddleware(BaseHTTPMiddleware):
    """Validates Stytch JWT and attaches CurrentUser to request.state."""

    def __init__(self, app, exclude_paths: List[str] = None):
        super().__init__(app)
        self.exclude_paths = exclude_paths or []

    async def dispatch(self, request: Request, call_next):
        path = request.url.path

        # Skip excluded paths
        if any(path.startswith(p) for p in self.exclude_paths):
            return await call_next(request)

        # Skip CORS preflight
        if request.method == "OPTIONS":
            return await call_next(request)

        # Extract bearer token
        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(status_code=401, content={"detail": "Missing or invalid authorization header"})

        token = auth_header[7:]

        # ── Dev mode bypass ───────────────────────────────────────────────
        if settings.ENVIRONMENT == "development" and token == "dev-test-token":
            request.state.current_user = CurrentUser(
                user_id=UUID("00000000-0000-0000-0000-000000000001"),
                stytch_user_id="dev-user",
                org_id=UUID("00000000-0000-0000-0000-000000000001"),
                email="dev@klar.test",
                role="owner",
                full_name="Dev User",
            )
            return await call_next(request)

        # ── Validate with Stytch ──────────────────────────────────────────
        try:
            from app.auth.stytch_client import get_stytch_client

            client = get_stytch_client()
            response = client.sessions.authenticate_jwt(session_jwt=token)
            stytch_user_id = response.session.user_id
        except Exception as e:
            logger.warning(f"Stytch auth failed: {e}")
            return JSONResponse(status_code=401, content={"detail": "Invalid or expired session"})

        # ── Resolve database user ─────────────────────────────────────────
        async with async_session_factory() as session:
            result = await session.execute(select(User).where(User.stytch_user_id == stytch_user_id))
            user = result.scalar_one_or_none()

        if not user:
            return JSONResponse(status_code=403, content={"detail": "User not found. Complete onboarding first."})

        request.state.current_user = CurrentUser(
            user_id=user.id,
            stytch_user_id=user.stytch_user_id,
            org_id=user.org_id,
            email=user.email,
            role=user.role,
            full_name=user.full_name,
            interview_consent_at=user.interview_consent_at,
            gdpr_consent_at=user.gdpr_consent_at,
        )
        return await call_next(request)


# ── FastAPI Dependencies ──────────────────────────────────────────────────────


def get_current_user(request: Request) -> CurrentUser:
    """Extract authenticated CurrentUser from request state."""
    user = getattr(request.state, "current_user", None)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def require_role(*roles: str):
    """Dependency factory — require the user to have one of the given roles."""

    def dependency(request: Request) -> CurrentUser:
        user = get_current_user(request)
        if user.role not in roles:
            raise HTTPException(status_code=403, detail=f"Requires role: {', '.join(roles)}")
        return user

    return dependency


def require_interview_consent(request: Request) -> CurrentUser:
    """Dependency — require interview consent (EU AI Act Annex III)."""
    user = get_current_user(request)
    if not user.interview_consent_at:
        raise HTTPException(
            status_code=403,
            detail="Interview consent required under EU AI Act Annex III.",
        )
    return user
