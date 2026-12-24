from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExternalEnrichmentHit:
    provider: str
    owner_name: str | None = None
    owner_title: str | None = None
    owner_phone: str | None = None
    owner_email: str | None = None
    phone_source: str | None = None
    phone_confidence: float = 0.0
    detail: str | None = None
    evidence: dict | None = None
