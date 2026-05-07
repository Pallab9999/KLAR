"""Base connector interface and data classes."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional


@dataclass
class RawSignal:
    """Raw signal from a data source before processing."""

    source: str
    signal_type: str
    external_id: str
    actor_email: Optional[str]
    content_text: Optional[str]
    metadata: Optional[dict]
    occurred_at: Optional[datetime]


@dataclass
class OAuthToken:
    """OAuth token data."""

    access_token: str
    refresh_token: Optional[str]
    token_type: str
    expires_at: Optional[datetime]
    scopes: List[str]


class BaseConnector(ABC):
    """Abstract base class for all integration connectors."""

    provider: str

    @abstractmethod
    async def get_auth_url(self, org_id: str, redirect_uri: str) -> str: ...

    @abstractmethod
    async def exchange_code(self, org_id: str, code: str, redirect_uri: str) -> OAuthToken: ...

    @abstractmethod
    async def sync(self, org_id: str, token: OAuthToken, since: datetime) -> List[RawSignal]: ...

    @abstractmethod
    async def revoke(self, org_id: str, token: OAuthToken) -> None: ...
