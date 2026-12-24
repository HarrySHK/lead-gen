from __future__ import annotations

# Higher score = preferred when multiple executives are found.
_TITLE_KEYWORDS: tuple[tuple[str, int], ...] = (
    ("co-founder", 98),
    ("cofounder", 98),
    ("founder", 100),
    ("founding partner", 96),
    ("owner", 92),
    ("proprietor", 90),
    ("president", 88),
    ("ceo", 88),
    ("chief executive", 86),
    ("managing director", 84),
    ("principal", 80),
    ("partner", 72),
    ("director", 60),
)


def executive_title_rank(title: str | None) -> int:
    if not title or not title.strip():
        return 0
    lower = title.casefold()
    best = 0
    for keyword, score in _TITLE_KEYWORDS:
        if keyword in lower:
            best = max(best, score)
    return best


def pick_best_executive(
    candidates: list[tuple[str | None, str | None]],
) -> tuple[str | None, str | None]:
    """Choose the best (name, title) pair; prefers founders/owners over generic titles."""
    cleaned: list[tuple[str, str | None, int]] = []
    for name, title in candidates:
        if name and name.strip():
            cleaned.append((name.strip(), (title or "").strip() or None, executive_title_rank(title)))
    if not cleaned:
        for _name, title in candidates:
            if title and title.strip():
                return None, title.strip()[:255]
        return None, None

    cleaned.sort(key=lambda item: item[2], reverse=True)
    best_name, best_title, _score = cleaned[0]
    return best_name, best_title
