"""PII stripping and pseudonymisation utilities."""

import hashlib
import re
from typing import Dict, Optional, Tuple
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import OrgPseudonymMap

EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")
PHONE_PATTERN = re.compile(r"\+?[\d\s\-\(\)]{10,}")


class PIIStripper:
    """Strips and pseudonymises PII from text content with stable org-scoped mappings."""

    def __init__(self, org_id: UUID, session: AsyncSession):
        self.org_id = org_id
        self.session = session
        self._cache: Dict[str, str] = {}
        self._counter: Dict[str, int] = {"email": 0, "name": 0}

    async def load_existing_mappings(self):
        result = await self.session.execute(select(OrgPseudonymMap).where(OrgPseudonymMap.org_id == self.org_id))
        for mapping in result.scalars():
            self._cache[mapping.real_identifier_hash] = mapping.pseudonym
            parts = mapping.pseudonym.rsplit("_", 1)
            if len(parts) == 2 and parts[1].isdigit():
                prefix = mapping.identifier_type
                self._counter[prefix] = max(self._counter.get(prefix, 0), int(parts[1]) + 1)

    def _hash(self, identifier: str) -> str:
        return hashlib.sha256(f"{self.org_id}:{identifier.lower().strip()}".encode()).hexdigest()

    async def get_or_create_pseudonym(self, identifier: str, identifier_type: str) -> str:
        h = self._hash(identifier)
        if h in self._cache:
            return self._cache[h]
        counter = self._counter.get(identifier_type, 0)
        self._counter[identifier_type] = counter + 1
        pseudonym = f"User_{counter:03d}" if identifier_type == "email" else f"Person_{counter:03d}"
        self.session.add(OrgPseudonymMap(org_id=self.org_id, real_identifier_hash=h, pseudonym=pseudonym, identifier_type=identifier_type))
        self._cache[h] = pseudonym
        return pseudonym

    async def strip_text(self, text: str) -> Tuple[str, bool]:
        if not text:
            return text, False
        had_pii = False
        result = text
        for email in EMAIL_PATTERN.findall(result):
            pseudonym = await self.get_or_create_pseudonym(email, "email")
            result = result.replace(email, f"[{pseudonym}]")
            had_pii = True
        for phone in PHONE_PATTERN.findall(result):
            result = result.replace(phone, "[PHONE_REDACTED]")
            had_pii = True
        return result, had_pii

    async def pseudonymise_email(self, email: Optional[str]) -> Optional[str]:
        if not email:
            return None
        return await self.get_or_create_pseudonym(email, "email")
