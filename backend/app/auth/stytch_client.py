"""Stytch authentication client wrapper."""

import stytch
from app.config import settings


def get_stytch_client() -> stytch.Client:
    """Create and return a Stytch API client."""
    return stytch.Client(
        project_id=settings.STYTCH_PROJECT_ID,
        secret=settings.STYTCH_SECRET,
        environment=settings.STYTCH_ENV,
    )
