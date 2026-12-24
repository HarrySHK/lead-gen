from app.enrichment.email_patterns import (
    build_email_candidates,
    match_candidates_to_known_emails,
    parse_person_name,
)


def test_parse_person_name_strips_titles() -> None:
    assert parse_person_name("Dr. Jane Marie Smith Jr.") == ("Jane", "Smith")


def test_build_common_email_patterns() -> None:
    candidates = build_email_candidates(
        first_name="Jane",
        last_name="Smith",
        domain="example.com",
    )
    emails = {item.email for item in candidates}
    assert "jane@example.com" in emails
    assert "jane.smith@example.com" in emails
    assert "jsmith@example.com" in emails
    assert "jane.s@example.com" in emails


def test_match_candidate_to_known_site_email() -> None:
    candidates = build_email_candidates(
        first_name="Jane",
        last_name="Smith",
        domain="example.com",
    )
    hit = match_candidates_to_known_emails(
        candidates,
        ["jsmith@example.com", "info@example.com"],
        "example.com",
    )
    assert hit is not None
    assert hit.pattern == "flast"
