"""OAuth token encryption with Fernet symmetric encryption."""

import json
from typing import Optional

from cryptography.fernet import Fernet

from app.config import settings
from app.modules.integrations.connectors import OAuthToken

_fernet: Optional[Fernet] = None


def _get_fernet() -> Fernet:
    global _fernet
    if _fernet is None:
        key = settings.ENCRYPTION_KEY
        if not key or key == "dev-encryption-key-not-for-production-use-replace-me":
            key = Fernet.generate_key().decode()
        _fernet = Fernet(key.encode() if isinstance(key, str) else key)
    return _fernet


def encrypt_token(token: OAuthToken) -> bytes:
    """Encrypt an OAuth token for database storage."""
    f = _get_fernet()
    data = json.dumps({
        "access_token": token.access_token,
        "refresh_token": token.refresh_token,
        "token_type": token.token_type,
        "expires_at": token.expires_at.isoformat() if token.expires_at else None,
        "scopes": token.scopes,
    })
    return f.encrypt(data.encode())


def decrypt_token(encrypted: bytes) -> Optional[OAuthToken]:
    """Decrypt a stored OAuth token."""
    if not encrypted:
        return None
    try:
        f = _get_fernet()
        data = json.loads(f.decrypt(encrypted).decode())
        return OAuthToken(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token"),
            token_type=data.get("token_type", "Bearer"),
            expires_at=None,
            scopes=data.get("scopes", []),
        )
    except Exception:
        return None
