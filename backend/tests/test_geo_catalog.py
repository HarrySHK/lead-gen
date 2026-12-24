from app.services import geo_catalog


def test_list_countries_not_empty() -> None:
    countries = geo_catalog.list_countries()
    assert len(countries) >= 200
    assert countries[0]["code"]
    assert countries[0]["name"]


def test_list_us_states_full_catalog() -> None:
    states = geo_catalog.list_states("US")
    assert len(states) >= 50
    codes = {item["code"] for item in states}
    assert "TX" in codes
    assert "NY" in codes


def test_list_cities_for_texas() -> None:
    cities = geo_catalog.list_cities("US", "TX")
    if not geo_catalog.geo_data_ready()["cities_index"]:
        assert "Austin" in cities
        return
    assert len(cities) >= 20
    assert "Austin" in cities


def test_resolve_names() -> None:
    assert geo_catalog.resolve_country_name("PK") == "Pakistan"
    assert geo_catalog.resolve_state_name("PK", "PB") == "Punjab"
