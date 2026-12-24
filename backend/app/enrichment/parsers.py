from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

from bs4 import BeautifulSoup

from app.enrichment.executive_titles import pick_best_executive

OWNER_TITLE_PATTERN = re.compile(
    r"\b(?:owner|ceo|founder|co-founder|cofounder|managing\s+director|president|proprietor)\b",
    re.IGNORECASE,
)
PHONE_PATTERN = re.compile(
    r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)?\d{3}[\s.-]?\d{3,4}[\s.-]?\d{3,4}"
)
TITLE_AFTER_NAME_PATTERN = re.compile(
    r"([A-Z][a-z]+(?:\s+[A-Z'\.][a-z]+){0,4})\s*[,|\-–—|]\s*"
    r"(Owner|CEO|Founder|Co-Founder|Cofounder|Managing Director|President|Proprietor)",
    re.IGNORECASE,
)
FOUNDED_BY_PATTERN = re.compile(
    r"(?:founded\s+by|our\s+founder(?:\s+is)?)\s*[:\s-]+\s*([A-Z][a-z]+(?:\s+[A-Z'\.][a-z]+){0,4})",
    re.IGNORECASE,
)


@dataclass
class ParsedContactSignals:
    phones: list[str] = field(default_factory=list)
    owner_name: str | None = None
    owner_title: str | None = None
    emails: list[str] = field(default_factory=list)


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    if len(digits) < 7:
        return ""
    if len(digits) == 10:
        return f"+1{digits}"
    if len(digits) == 11 and digits.startswith("1"):
        return f"+{digits}"
    return f"+{digits}" if value.strip().startswith("+") else digits


def _person_name_from_node(node: dict[str, Any]) -> str | None:
    if node.get("@type") not in {"Person", "person"}:
        return None
    name = (node.get("name") or "").strip()
    if name:
        return name
    given = (node.get("givenName") or "").strip()
    family = (node.get("familyName") or "").strip()
    combined = f"{given} {family}".strip()
    return combined or None


def _walk_json_ld(node: Any, candidates: list[tuple[str | None, str | None]]) -> None:
    if isinstance(node, list):
        for item in node:
            _walk_json_ld(item, candidates)
        return
    if not isinstance(node, dict):
        return

    title = (node.get("jobTitle") or node.get("title") or "").strip() or None
    name = _person_name_from_node(node)
    if name and title and OWNER_TITLE_PATTERN.search(title):
        candidates.append((name, title))

    for key in ("@graph", "employee", "founder", "member", "author"):
        child = node.get(key)
        if child is not None:
            _walk_json_ld(child, candidates)

    for value in node.values():
        if isinstance(value, (dict, list)):
            _walk_json_ld(value, candidates)


def _executive_candidates_from_html(soup: BeautifulSoup, text: str) -> list[tuple[str | None, str | None]]:
    candidates: list[tuple[str | None, str | None]] = []

    for match in TITLE_AFTER_NAME_PATTERN.finditer(text):
        candidates.append((match.group(1).strip(), match.group(2).strip()))

    for match in FOUNDED_BY_PATTERN.finditer(text):
        candidates.append((match.group(1).strip(), "Founder"))

    for script in soup.select('script[type="application/ld+json"]'):
        raw = script.string or script.get_text() or ""
        if not raw.strip():
            continue
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            continue
        _walk_json_ld(payload, candidates)

    return candidates


def extract_signals_from_html(html: str, page_url: str) -> ParsedContactSignals:
    soup = BeautifulSoup(html, "html.parser")
    signals = ParsedContactSignals()

    for anchor in soup.select("a[href^='tel:']"):
        href = anchor.get("href", "")
        phone = normalize_phone(href.replace("tel:", ""))
        if phone:
            signals.phones.append(phone)

    text = soup.get_text("\n", strip=True)
    for match in PHONE_PATTERN.finditer(text):
        phone = normalize_phone(match.group(0))
        if phone and phone not in signals.phones:
            signals.phones.append(phone)

    for mailto in soup.select("a[href^='mailto:']"):
        email = mailto.get("href", "").replace("mailto:", "").split("?")[0].strip()
        if email and email not in signals.emails:
            signals.emails.append(email)

    candidates = _executive_candidates_from_html(soup, text)
    owner_name, owner_title = pick_best_executive(candidates)
    if owner_name:
        signals.owner_name = owner_name
        signals.owner_title = owner_title or "Owner/Executive"
    elif owner_title:
        signals.owner_title = owner_title[:255]
    elif not signals.owner_name:
        for line in text.splitlines():
            if OWNER_TITLE_PATTERN.search(line) and 5 < len(line) < 120:
                signals.owner_title = line.strip()[:255]
                break

    if page_url:
        signals.phones = list(dict.fromkeys(signals.phones))[:10]

    return signals
