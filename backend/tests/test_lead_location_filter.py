from app.services.lead_location_filter import (
    country_filter_terms,
    state_filter_terms,
)


def test_country_filter_terms_united_states() -> None:
    terms = country_filter_terms("United States")
    assert "United States" in terms
    assert "US" in terms


def test_state_filter_terms_texas_expands_code() -> None:
    terms = state_filter_terms("Texas", "United States")
    assert "Texas" in terms
    assert "TX" in terms


def test_state_filter_terms_tx_expands_name() -> None:
    terms = state_filter_terms("TX", "United States")
    assert "Texas" in terms
    assert "TX" in terms
