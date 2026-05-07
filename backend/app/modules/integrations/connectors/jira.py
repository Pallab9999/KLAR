"""Jira connector — fetches issues and comments."""

import logging
from datetime import datetime
from typing import List
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.modules.integrations.connectors import BaseConnector, OAuthToken, RawSignal

logger = logging.getLogger(__name__)
JIRA_SCOPES = ["read:jira-work", "read:jira-user"]


class JiraConnector(BaseConnector):
    provider = "jira"

    async def get_auth_url(self, org_id: str, redirect_uri: str) -> str:
        params = {"audience": "api.atlassian.com", "client_id": settings.JIRA_CLIENT_ID, "scope": " ".join(JIRA_SCOPES), "redirect_uri": redirect_uri, "state": org_id, "response_type": "code", "prompt": "consent"}
        return f"https://auth.atlassian.com/authorize?{urlencode(params)}"

    async def exchange_code(self, org_id: str, code: str, redirect_uri: str) -> OAuthToken:
        async with httpx.AsyncClient() as client:
            resp = await client.post("https://auth.atlassian.com/oauth/token", json={"grant_type": "authorization_code", "client_id": settings.JIRA_CLIENT_ID, "client_secret": settings.JIRA_CLIENT_SECRET, "code": code, "redirect_uri": redirect_uri})
            data = resp.json()
        if "error" in data:
            raise ValueError(f"Jira OAuth failed: {data['error']}")
        return OAuthToken(access_token=data["access_token"], refresh_token=data.get("refresh_token"), token_type="Bearer", expires_at=None, scopes=JIRA_SCOPES)

    async def sync(self, org_id: str, token: OAuthToken, since: datetime) -> List[RawSignal]:
        signals = []
        headers = {"Authorization": f"Bearer {token.access_token}"}
        async with httpx.AsyncClient() as client:
            res = await client.get("https://api.atlassian.com/oauth/token/accessible-resources", headers=headers)
            resources = res.json()
            if not resources:
                return signals
            cloud_id = resources[0]["id"]
            base = f"https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3"
            jql = f"updated >= '{since.strftime('%Y-%m-%d')}' ORDER BY updated DESC"
            search = await client.get(f"{base}/search", headers=headers, params={"jql": jql, "maxResults": 100, "fields": "summary,status,assignee,creator,updated"})
            for issue in search.json().get("issues", []):
                f = issue.get("fields", {})
                signals.append(RawSignal(source="jira", signal_type="ticket", external_id=f"jira_{issue['key']}", actor_email=f.get("creator", {}).get("emailAddress") if f.get("creator") else None, content_text=f"{issue['key']}: {f.get('summary', '')}", metadata={"key": issue["key"], "status": f.get("status", {}).get("name"), "assignee": f.get("assignee", {}).get("displayName") if f.get("assignee") else None}, occurred_at=datetime.fromisoformat(f["updated"].replace("Z", "+00:00")) if f.get("updated") else None))
        return signals

    async def revoke(self, org_id: str, token: OAuthToken) -> None:
        pass  # Atlassian tokens expire naturally
