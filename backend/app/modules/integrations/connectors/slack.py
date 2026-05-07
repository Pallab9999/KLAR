"""Slack connector — fetches messages from public channels."""

import logging
from datetime import datetime
from typing import List
from urllib.parse import urlencode

import httpx

from app.config import settings
from app.modules.integrations.connectors import BaseConnector, OAuthToken, RawSignal

logger = logging.getLogger(__name__)

SLACK_SCOPES = ["channels:history", "channels:read", "groups:history", "groups:read", "users:read", "users:read.email"]


class SlackConnector(BaseConnector):
    provider = "slack"

    async def get_auth_url(self, org_id: str, redirect_uri: str) -> str:
        params = {
            "client_id": settings.SLACK_CLIENT_ID,
            "scope": ",".join(SLACK_SCOPES),
            "redirect_uri": redirect_uri,
            "state": org_id,
        }
        return f"https://slack.com/oauth/v2/authorize?{urlencode(params)}"

    async def exchange_code(self, org_id: str, code: str, redirect_uri: str) -> OAuthToken:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "https://slack.com/api/oauth.v2.access",
                data={"client_id": settings.SLACK_CLIENT_ID, "client_secret": settings.SLACK_CLIENT_SECRET, "code": code, "redirect_uri": redirect_uri},
            )
            data = resp.json()
        if not data.get("ok"):
            raise ValueError(f"Slack OAuth failed: {data.get('error')}")
        return OAuthToken(access_token=data["access_token"], refresh_token=data.get("refresh_token"), token_type="Bearer", expires_at=None, scopes=data.get("scope", "").split(","))

    async def sync(self, org_id: str, token: OAuthToken, since: datetime) -> List[RawSignal]:
        signals = []
        headers = {"Authorization": f"Bearer {token.access_token}"}
        async with httpx.AsyncClient() as client:
            ch_resp = await client.get("https://slack.com/api/conversations.list", headers=headers, params={"types": "public_channel", "limit": 200})
            ch_data = ch_resp.json()
            if not ch_data.get("ok"):
                return signals
            for channel in ch_data.get("channels", []):
                hist = await client.get("https://slack.com/api/conversations.history", headers=headers, params={"channel": channel["id"], "oldest": str(since.timestamp()), "limit": 100})
                for msg in hist.json().get("messages", []):
                    if msg.get("subtype") in ("channel_join", "channel_leave", "bot_message"):
                        continue
                    signals.append(RawSignal(source="slack", signal_type="message", external_id=f"slack_{channel['id']}_{msg.get('ts')}", actor_email=msg.get("user"), content_text=msg.get("text", ""), metadata={"channel_name": channel.get("name"), "thread_ts": msg.get("thread_ts"), "reply_count": msg.get("reply_count", 0)}, occurred_at=datetime.fromtimestamp(float(msg.get("ts", 0)))))
        return signals

    async def revoke(self, org_id: str, token: OAuthToken) -> None:
        async with httpx.AsyncClient() as client:
            await client.post("https://slack.com/api/auth.revoke", headers={"Authorization": f"Bearer {token.access_token}"})
