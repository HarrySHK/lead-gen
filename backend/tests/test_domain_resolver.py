from unittest.mock import MagicMock, patch

from app.services.domain_resolver import resolve_company_presence


def _settings_with_apollo() -> MagicMock:
    settings = MagicMock()
    settings.enrichment_pattern_timeout_seconds = 5.0
    settings.enrichment_external_timeout_seconds = 5.0
    settings.apollo_api_key = "test-key"
    settings.sales_nav_maps_lookup_enabled = True
    return settings


@patch("app.services.domain_resolver.get_settings", return_value=_settings_with_apollo())
@patch("app.services.domain_resolver.lookup_company_on_maps")
@patch("app.services.domain_resolver.apollo_resolve_organization_domain")
def test_resolve_prefers_apollo_before_maps(
    mock_apollo: object,
    mock_maps: object,
    _mock_settings: object,
) -> None:
    mock_apollo.return_value = "acme.com"
    mock_maps.return_value = None

    with patch("app.services.domain_resolver._verify_domain", return_value="https://acme.com"):
        result = resolve_company_presence(
            company="Acme Inc",
            city="Austin",
            state="TX",
            country="US",
            csv_website=None,
        )

    assert result.source == "apollo_org"
    mock_maps.assert_not_called()


@patch("app.services.domain_resolver.get_settings", return_value=_settings_with_apollo())
@patch("app.services.domain_resolver.lookup_company_on_maps")
@patch("app.services.domain_resolver.apollo_resolve_organization_domain")
def test_resolve_uses_maps_when_fast_paths_miss(
    mock_apollo: object,
    mock_maps: object,
    _mock_settings: object,
) -> None:
    mock_apollo.return_value = None
    mock_maps.return_value = type(
        "Hit",
        (),
        {
            "website": "https://maps-found.com",
            "phone": None,
            "address": None,
            "title": "Co",
            "source_url": None,
        },
    )()

    result = resolve_company_presence(
        company="Obscure Co LLC",
        city=None,
        state=None,
        country=None,
        csv_website=None,
    )

    assert result.source == "maps"
    mock_maps.assert_called_once()
