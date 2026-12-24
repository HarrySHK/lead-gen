from unittest.mock import MagicMock, patch

from app.enrichment.providers.apollo import apollo_enrich_lead
from app.enrichment.providers.hunter import hunter_enrich_domain
from app.enrichment.providers.pipeline import merge_external_hits
from app.enrichment.providers.types import ExternalEnrichmentHit
from app.models.business_lead import BusinessLead


def test_merge_external_hits_prefers_apollo_phone() -> None:
    apollo = ExternalEnrichmentHit(
        provider="apollo",
        owner_name="Jane Smith",
        owner_phone="+15125550199",
        phone_source="external_apollo",
        phone_confidence=76.0,
    )
    hunter = ExternalEnrichmentHit(
        provider="hunter",
        owner_name="John Doe",
        owner_phone="+15125550000",
        phone_source="external_hunter",
        phone_confidence=72.0,
    )
    merged = merge_external_hits([hunter, apollo])
    assert merged is not None
    assert merged.owner_phone == "+15125550199"
    assert merged.owner_name == "Jane Smith"


def test_hunter_parses_executive_email_response() -> None:
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "data": {
            "emails": [
                {
                    "value": "ceo@acme.com",
                    "first_name": "Jane",
                    "last_name": "Smith",
                    "position": "CEO",
                    "seniority": "executive",
                    "phone_number": "(512) 555-0199",
                }
            ]
        }
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.get.return_value = mock_response

    with patch("app.enrichment.providers.hunter.httpx.Client", return_value=mock_client):
        hit = hunter_enrich_domain("acme.com", api_key="test-key", timeout_seconds=5.0)

    assert hit is not None
    assert hit.owner_name == "Jane Smith"
    assert hit.owner_phone == "+15125550199"
    assert hit.phone_source == "external_hunter"


def test_apollo_parses_people_search_response() -> None:
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "people": [
            {
                "id": "abc",
                "first_name": "Alex",
                "last_name": "Owner",
                "title": "Owner",
                "email": "alex@example.com",
                "phone_numbers": [{"sanitized_number": "+1 512-555-0100"}],
            }
        ]
    }
    mock_client = MagicMock()
    mock_client.__enter__.return_value = mock_client
    mock_client.post.return_value = mock_response

    with patch("app.enrichment.providers.apollo.httpx.Client", return_value=mock_client):
        hit = apollo_enrich_lead(
            api_key="test-key",
            timeout_seconds=5.0,
            domain="example.com",
            organization_name="Example Co",
            city="Austin",
            state="TX",
        )

    assert hit is not None
    assert hit.owner_phone == "+15125550100"
    assert hit.owner_name == "Alex Owner"


def test_should_run_external_when_maps_fallback_only() -> None:
    from app.services.enrichment_service import _should_run_external

    lead = BusinessLead(
        title="Test Biz",
        owner_phone="+15125550100",
        owner_phone_source="maps_business_fallback",
        owner_phone_confidence=35.0,
    )
    with patch("app.services.enrichment_service.external_fallback_configured", return_value=True):
        assert _should_run_external(lead) is True
