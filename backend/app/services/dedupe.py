import hashlib
import re


def normalize_text(value: str | None) -> str:
    if not value:
        return ""
    cleaned = re.sub(r"\s+", " ", value.strip().lower())
    return cleaned


def normalize_phone(value: str | None) -> str:
    if not value:
        return ""
    return re.sub(r"\D", "", value)


def sales_nav_fingerprint(
    company: str,
    owner_name: str | None,
    linkedin_url: str | None,
) -> str:
    payload = "|".join(
        [
            normalize_text(company),
            normalize_text(owner_name),
            normalize_text(linkedin_url),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def lead_fingerprint(title: str, city: str | None, phone: str | None) -> str:
    payload = "|".join(
        [
            normalize_text(title),
            normalize_text(city),
            normalize_phone(phone),
        ]
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
