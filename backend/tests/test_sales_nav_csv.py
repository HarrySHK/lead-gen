from app.services.location_parse import parse_location_text
from app.services.sales_nav_csv import parse_sales_nav_csv


def test_parse_sales_nav_csv_minimal() -> None:
    content = (
        "Full Name,Title / Role,Company,Location (USA),Segment / Fit,LinkedIn Profile\n"
        "Jane Smith,CEO,Acme Inc,Austin, Texas, United States,SaaS,https://linkedin.com/in/jane\n"
    )
    rows = parse_sales_nav_csv(content)
    assert len(rows) == 1
    assert rows[0].full_name == "Jane Smith"
    assert rows[0].company == "Acme Inc"
    assert rows[0].title == "CEO"


def test_parse_location_city_state() -> None:
    parsed = parse_location_text("Rockwall, Texas, United States")
    assert parsed.city == "Rockwall"
    assert parsed.state == "Texas"
