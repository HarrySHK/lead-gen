import uuid

from app.models.search_profile import SearchProfile
from app.services.query_builder import build_gosom_job_body, build_keywords


def test_build_keywords_with_location() -> None:
    profile = SearchProfile(
        id=uuid.uuid4(),
        name="Test",
        categories=["dental clinic", "spa"],
        city="Austin",
        state="Texas",
        country="United States",
        filters={},
    )
    keywords = build_keywords(profile)
    assert keywords == [
        "dental clinic in Austin, Texas, United States",
        "spa in Austin, Texas, United States",
    ]


def test_build_gosom_job_body_defaults() -> None:
    profile = SearchProfile(
        id=uuid.uuid4(),
        name="Test",
        categories=["hotel"],
        city="Paris",
        country="France",
        filters={"extract_email": True, "max_leads": 50},
    )
    body = build_gosom_job_body(profile, "job-1")
    assert body["name"] == "job-1"
    assert body["keywords"] == ["hotel in Paris, France"]
    assert body["email"] is True
    assert body["depth"] >= 1
    assert body["max_time"] >= 180
