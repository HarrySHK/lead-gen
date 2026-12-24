from app.enrichment.domain_utils import domain_from_email, lead_organization_domain
from app.models.business_lead import BusinessLead


def test_domain_from_email_skips_free_providers() -> None:
    assert domain_from_email("owner@gmail.com") is None
    assert domain_from_email("ceo@acme.com") == "acme.com"


def test_lead_organization_domain_from_website() -> None:
    lead = BusinessLead(title="Acme", website="https://www.acme.com/contact")
    assert lead_organization_domain(lead) == "acme.com"
