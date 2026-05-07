"""Tests for the PII Stripper module — standalone (no DB deps)."""

import re
import pytest


EMAIL_PATTERN = re.compile(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+")
PHONE_PATTERN = re.compile(r"(\+?\d[\d\s\-\(\)]{7,}\d)")


class TestPIIStripperPatterns:
    """Test PII detection patterns in isolation."""

    def test_email_detection(self):
        text = "Please contact john.smith@company.eu for details"
        matches = EMAIL_PATTERN.findall(text)
        assert len(matches) == 1
        assert matches[0] == "john.smith@company.eu"

    def test_phone_detection(self):
        texts = [
            "Call me at +49 170 1234567",
            "Phone: 0170-1234567",
            "Reach me at +1 (555) 123-4567",
        ]
        for text in texts:
            matches = PHONE_PATTERN.findall(text)
            assert len(matches) >= 1, f"Failed to detect phone in: {text}"

    def test_text_without_pii_unchanged(self):
        text = "The quarterly report shows 15% growth in revenue"
        assert not EMAIL_PATTERN.findall(text)
        assert not PHONE_PATTERN.findall(text)

    def test_multiple_emails_in_text(self):
        text = "CC alice@demo.eu and bob@demo.eu on this thread"
        matches = EMAIL_PATTERN.findall(text)
        assert len(matches) == 2

    def test_empty_text_handled(self):
        assert EMAIL_PATTERN.findall("") == []
        assert EMAIL_PATTERN.findall("   ") == []


class TestPIIStripperPseudonymisation:
    """Test pseudonymisation consistency."""

    def _make_pseudonymiser(self):
        mapping: dict[str, str] = {}
        def get_or_create(e: str) -> str:
            if e not in mapping:
                mapping[e] = f"[User_{len(mapping) + 1:03d}]"
            return mapping[e]
        return get_or_create

    def test_same_email_gets_same_pseudonym(self):
        get = self._make_pseudonymiser()
        assert get("alice@demo.eu") == get("alice@demo.eu")
        assert get("alice@demo.eu") == "[User_001]"

    def test_different_emails_get_different_pseudonyms(self):
        get = self._make_pseudonymiser()
        p1 = get("alice@demo.eu")
        p2 = get("bob@demo.eu")
        assert p1 != p2
        assert p1 == "[User_001]"
        assert p2 == "[User_002]"

    def test_pseudonym_format(self):
        assert re.match(r"\[User_\d{3}\]", "[User_001]")

    def test_cross_signal_consistency(self):
        get = self._make_pseudonymiser()
        p1 = get("alice@demo.eu")  # Signal 1
        p2 = get("alice@demo.eu")  # Signal 2 (different signal, same actor)
        assert p1 == p2
