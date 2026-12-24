from app.services.ingest_sanitize import sanitize_ingest_row


def test_sanitize_trims_title_and_normalizes_phone() -> None:
    row = sanitize_ingest_row(
        {
            "title": "  Acme Spa  ",
            "phone": "(512) 555-0199",
            "website": "acme.com",
        }
    )
    assert row["title"] == "Acme Spa"
    assert row["phone"].startswith("+1")
