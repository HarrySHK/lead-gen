from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class ParsedLocation:
    city: str | None
    state: str | None
    country: str | None


_METRO_PATTERNS = (
    re.compile(r"^(.+?)\s+metropolitan area$", re.IGNORECASE),
    re.compile(r"^greater\s+(.+?)$", re.IGNORECASE),
)


def parse_location_text(value: str | None) -> ParsedLocation:
    text = (value or "").strip()
    if not text:
        return ParsedLocation(city=None, state=None, country=None)

    for pattern in _METRO_PATTERNS:
        match = pattern.match(text)
        if match:
            return ParsedLocation(city=match.group(1).strip(), state=None, country="United States")

    parts = [part.strip() for part in text.split(",") if part.strip()]
    if len(parts) >= 3:
        return ParsedLocation(city=parts[0], state=parts[1], country=parts[2])
    if len(parts) == 2:
        second = parts[1]
        if second.lower() in {"united states", "usa", "us"}:
            return ParsedLocation(city=parts[0], state=None, country="United States")
        return ParsedLocation(city=parts[0], state=parts[1], country="United States")
    return ParsedLocation(city=parts[0], state=None, country="United States")
