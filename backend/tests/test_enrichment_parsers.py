from app.enrichment.parsers import extract_signals_from_html, normalize_phone


def test_normalize_phone_us_ten_digits() -> None:
    assert normalize_phone("(512) 555-0199") == "+15125550199"


def test_extract_tel_and_owner_from_html() -> None:
    html = """
    <html><body>
      <p>Jane Smith, CEO</p>
      <a href="tel:+15125550199">Call</a>
      <a href="mailto:ceo@example.com">Email</a>
    </body></html>
    """
    signals = extract_signals_from_html(html, "https://example.com/contact")
    assert "+15125550199" in signals.phones
    assert signals.owner_name == "Jane Smith"
    assert "ceo@example.com" in signals.emails


def test_extract_founder_over_ceo_on_team_page() -> None:
    html = """
    <html><body>
      <p>Sam Taylor, CEO</p>
      <p>Riley Chen, Co-Founder</p>
    </body></html>
    """
    signals = extract_signals_from_html(html, "https://example.com/team")
    assert signals.owner_name == "Riley Chen"
    assert signals.owner_title == "Co-Founder"


def test_extract_founded_by_line() -> None:
    html = "<html><body><p>Our company was founded by Maria Gomez in 2010.</p></body></html>"
    signals = extract_signals_from_html(html, "https://example.com/about")
    assert signals.owner_name == "Maria Gomez"
    assert signals.owner_title == "Founder"
