from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

NAME_PREFIXES = frozenset({"dr", "mr", "mrs", "ms", "miss", "prof", "sir"})
NAME_SUFFIXES = frozenset({"jr", "sr", "ii", "iii", "iv", "phd", "md", "esq"})


@dataclass(frozen=True)
class EmailCandidate:
    email: str
    pattern: str
    priority: int


def _slug(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-z0-9]", "", ascii_text.lower())
    return cleaned


def parse_person_name(full_name: str) -> tuple[str, str] | None:
    text = re.sub(r"\s+", " ", (full_name or "").strip())
    if not text:
        return None
    parts = [part.strip(".,") for part in text.split() if part.strip(".,")]
    if len(parts) < 2:
        return None
    while parts and parts[0].lower() in NAME_PREFIXES:
        parts.pop(0)
    while parts and parts[-1].lower().replace(".", "") in NAME_SUFFIXES:
        parts.pop()
    if len(parts) < 2:
        return None
    first = parts[0]
    last = parts[-1]
    if len(_slug(first)) < 2 or len(_slug(last)) < 2:
        return None
    return first, last


def build_email_candidates(
    *,
    first_name: str,
    last_name: str,
    domain: str,
    max_candidates: int = 24,
) -> list[EmailCandidate]:
    domain_clean = domain.strip().lower().removeprefix("www.")
    if not domain_clean or "@" in domain_clean:
        return []

    first = _slug(first_name)
    last = _slug(last_name)
    if not first or not last:
        return []

    fi = first[0]
    li = last[0]
    patterns: list[tuple[str, str, int]] = [
        (f"{first}@{domain_clean}", "first", 1),
        (f"{first}.{last}@{domain_clean}", "first.last", 2),
        (f"{first}{last}@{domain_clean}", "firstlast", 3),
        (f"{fi}{last}@{domain_clean}", "flast", 4),
        (f"{first}{li}@{domain_clean}", "firstl", 5),
        (f"{fi}.{last}@{domain_clean}", "f.last", 6),
        (f"{last}@{domain_clean}", "last", 7),
        (f"{last}.{first}@{domain_clean}", "last.first", 8),
        (f"{first}_{last}@{domain_clean}", "first_last", 9),
        (f"{last}{fi}@{domain_clean}", "lastf", 10),
        (f"{last}{first}@{domain_clean}", "lastfirst", 11),
        (f"{fi}{li}@{domain_clean}", "fli", 12),
        (f"{first}-{last}@{domain_clean}", "first-last", 13),
        (f"{last}-{first}@{domain_clean}", "last-first", 14),
        (f"{first}.{li}@{domain_clean}", "first.l", 15),
        (f"{fi}_{last}@{domain_clean}", "f_last", 16),
    ]

    if len(first) > 1:
        patterns.append((f"{first[0:2]}{last}@{domain_clean}", "f2last", 17))

    seen: set[str] = set()
    candidates: list[EmailCandidate] = []
    for email, pattern, priority in sorted(patterns, key=lambda row: row[2]):
        key = email.lower()
        if key in seen:
            continue
        seen.add(key)
        candidates.append(EmailCandidate(email=email, pattern=pattern, priority=priority))
        if len(candidates) >= max_candidates:
            break
    return candidates


def match_candidates_to_known_emails(
    candidates: list[EmailCandidate],
    known_emails: list[str],
    domain: str,
) -> EmailCandidate | None:
    domain_clean = domain.strip().lower()
    known_locals: set[str] = set()
    for raw in known_emails:
        email = raw.strip().lower()
        if "@" not in email:
            continue
        local, email_domain = email.rsplit("@", 1)
        if email_domain != domain_clean:
            continue
        known_locals.add(local)

    if not known_locals:
        return None

    for candidate in sorted(candidates, key=lambda item: item.priority):
        local = candidate.email.rsplit("@", 1)[0].lower()
        if local in known_locals:
            return candidate
    return None
