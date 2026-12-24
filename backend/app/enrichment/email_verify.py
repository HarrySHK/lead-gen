from __future__ import annotations

import logging
from dataclasses import dataclass

from app.enrichment.email_patterns import EmailCandidate, match_candidates_to_known_emails
from app.enrichment.providers.hunter import hunter_email_finder, hunter_verify_email

logger = logging.getLogger(__name__)

ACCEPTABLE_VERIFY_STATUSES = frozenset({"valid", "accept_all"})


@dataclass(frozen=True)
class VerifiedEmail:
    email: str
    pattern: str
    source: str
    score: float
    detail: str


def resolve_owner_email(
    *,
    first_name: str,
    last_name: str,
    domain: str,
    known_emails: list[str],
    candidates: list[EmailCandidate],
    hunter_api_key: str,
    timeout_seconds: float,
    max_verifications: int,
) -> VerifiedEmail | None:
    matched = match_candidates_to_known_emails(candidates, known_emails, domain)
    if matched:
        return VerifiedEmail(
            email=matched.email,
            pattern=matched.pattern,
            source="pattern_email_match",
            score=78.0,
            detail="Matches email already seen for this domain",
        )

    key = hunter_api_key.strip()
    if not key:
        return None

    finder = hunter_email_finder(
        domain=domain,
        first_name=first_name,
        last_name=last_name,
        api_key=key,
        timeout_seconds=timeout_seconds,
    )
    if finder:
        return VerifiedEmail(
            email=finder.email,
            pattern=finder.pattern,
            source="pattern_email_hunter_finder",
            score=finder.score,
            detail=finder.detail,
        )

    checks = 0
    for candidate in sorted(candidates, key=lambda item: item.priority):
        if checks >= max_verifications:
            break
        checks += 1
        result = hunter_verify_email(
            candidate.email,
            api_key=key,
            timeout_seconds=min(timeout_seconds, 8.0),
        )
        if result and result.status in ACCEPTABLE_VERIFY_STATUSES:
            score = 85.0 if result.status == "valid" else 62.0
            return VerifiedEmail(
                email=candidate.email,
                pattern=candidate.pattern,
                source="pattern_email_hunter_verify",
                score=score,
                detail=f"Hunter status: {result.status}",
            )

    return None
