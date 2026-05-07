"""Google Drive connector — fetches document metadata and activity."""

import logging
from datetime import datetime
from typing import List
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.modules.integrations.connectors import BaseConnector, OAuthToken, RawSignal

logger = logging.getLogger(__name__)
DRIVE_SCOPES = ["https://www.googleapis.com/auth/drive.readonly", "https://www.googleapis.com/auth/drive.metadata.readonly"]


class GDriveConnector(BaseConnector):
    provider = "gdrive"

    async def get_auth_url(self, org_id: str, redirect_uri: str) -> str:
        params = {"client_id": settings.GOOGLE_CLIENT_ID, "redirect_uri": redirect_uri, "response_type": "code", "scope": " ".join(DRIVE_SCOPES), "access_type": "offline", "state": org_id, "prompt": "consent"}
        return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"

    async def exchange_code(self, org_id: str, code: str, redirect_uri: str) -> OAuthToken:
        async with httpx.AsyncClient() as client:
            resp = await client.post("https://oauth2.googleapis.com/token", data={"client_id": settings.GOOGLE_CLIENT_ID, "client_secret": settings.GOOGLE_CLIENT_SECRET, "code": code, "redirect_uri": redirect_uri, "grant_type": "authorization_code"})
            data = resp.json()
        if "error" in data:
            raise ValueError(f"Google Drive OAuth failed: {data['error']}")
        return OAuthToken(access_token=data["access_token"], refresh_token=data.get("refresh_token"), token_type="Bearer", expires_at=None, scopes=data.get("scope", "").split(" "))

    async def sync(self, org_id: str, token: OAuthToken, since: datetime) -> List[RawSignal]:
        signals = []
        headers = {"Authorization": f"Bearer {token.access_token}"}
        async with httpx.AsyncClient() as client:
            resp = await client.get("https://www.googleapis.com/drive/v3/files", headers=headers, params={"q": f"modifiedTime > '{since.isoformat()}'", "fields": "files(id,name,mimeType,modifiedTime,lastModifyingUser,owners)", "pageSize": 100, "orderBy": "modifiedTime desc"})
            for file in resp.json().get("files", []):
                mod = file.get("lastModifyingUser", {})
                signals.append(RawSignal(source="gdrive", signal_type="document", external_id=f"gdrive_{file['id']}", actor_email=mod.get("emailAddress"), content_text=file.get("name", ""), metadata={"file_id": file["id"], "mime_type": file.get("mimeType")}, occurred_at=datetime.fromisoformat(file["modifiedTime"].replace("Z", "+00:00")) if file.get("modifiedTime") else None))
        return signals

    async def revoke(self, org_id: str, token: OAuthToken) -> None:
        async with httpx.AsyncClient() as client:
            await client.post("https://oauth2.googleapis.com/revoke", params={"token": token.access_token})
