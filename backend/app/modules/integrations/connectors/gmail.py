"""Gmail connector — fetches email metadata and snippets."""

import logging
from datetime import datetime
from typing import List
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.modules.integrations.connectors import BaseConnector, OAuthToken, RawSignal

logger = logging.getLogger(__name__)
GMAIL_SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


class GmailConnector(BaseConnector):
    provider = "gmail"

    async def get_auth_url(self, org_id: str, redirect_uri: str) -> str:
        params = {"client_id": settings.GOOGLE_CLIENT_ID, "redirect_uri": redirect_uri, "response_type": "code", "scope": " ".join(GMAIL_SCOPES), "access_type": "offline", "state": org_id, "prompt": "consent"}
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def exchange_code(self, org_id: str, code: str, redirect_uri: str) -> OAuthToken:
        async with httpx.AsyncClient() as client:
            resp = await client.post("https://oauth2.googleapis.com/token", data={"client_id": settings.GOOGLE_CLIENT_ID, "client_secret": settings.GOOGLE_CLIENT_SECRET, "code": code, "redirect_uri": redirect_uri, "grant_type": "authorization_code"})
            data = resp.json()
        if "error" in data:
            raise ValueError(f"Gmail OAuth failed: {data['error']}")
        return OAuthToken(access_token=data["access_token"], refresh_token=data.get("refresh_token"), token_type=data.get("token_type", "Bearer"), expires_at=None, scopes=data.get("scope", "").split(" "))

    async def sync(self, org_id: str, token: OAuthToken, since: datetime) -> List[RawSignal]:
        signals = []
        headers = {"Authorization": f"Bearer {token.access_token}"}
        async with httpx.AsyncClient() as client:
            list_resp = await client.get("https://gmail.googleapis.com/gmail/v1/users/me/messages", headers=headers, params={"q": f"after:{int(since.timestamp())}", "maxResults": 100})
            for msg_ref in list_resp.json().get("messages", []):
                msg_resp = await client.get(f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{msg_ref['id']}", headers=headers, params={"format": "metadata", "metadataHeaders": ["From", "To", "Subject", "Date"]})
                msg = msg_resp.json()
                hdrs = {h["name"].lower(): h["value"] for h in msg.get("payload", {}).get("headers", [])}
                signals.append(RawSignal(source="gmail", signal_type="message", external_id=f"gmail_{msg_ref['id']}", actor_email=hdrs.get("from", ""), content_text=msg.get("snippet", ""), metadata={"subject": hdrs.get("subject", ""), "to": hdrs.get("to", "")}, occurred_at=datetime.fromtimestamp(int(msg.get("internalDate", "0")) / 1000)))
        return signals

    async def revoke(self, org_id: str, token: OAuthToken) -> None:
        async with httpx.AsyncClient() as client:
            await client.post("https://oauth2.googleapis.com/revoke", params={"token": token.access_token})
