from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Lead Generation Tool"
    app_env: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    log_level: str = "INFO"

    database_url: str = (
        "postgresql+psycopg://leadgen:leadgen_dev_change_me@localhost:5432/leadgen"
    )
    redis_url: str = "redis://localhost:6379/0"
    gmaps_scraper_url: str = "http://gmaps-scraper:8080"
    gmaps_poll_interval_seconds: int = 10
    gmaps_default_max_time_seconds: int = 600

    enrichment_user_agent: str = "LeadGenTool/1.0 (+https://localhost; business-contact-research)"
    enrichment_request_timeout_seconds: float = 15.0
    enrichment_max_pages_per_lead: int = 6
    enrichment_per_domain_delay_seconds: float = 1.0
    enrichment_stuck_minutes: int = 30

    enrichment_external_fallback_enabled: bool = True
    enrichment_external_timeout_seconds: float = 20.0
    enrichment_external_delay_seconds: float = 0.5
    apollo_api_key: str = ""
    hunter_api_key: str = ""

    enrichment_pattern_email_enabled: bool = True
    enrichment_pattern_max_verifications: int = 8
    enrichment_pattern_timeout_seconds: float = 10.0

    sales_nav_maps_lookup_enabled: bool = True
    sales_nav_maps_max_time_seconds: int = 90

    cors_origins: str = "http://localhost:5173,http://localhost:3001"

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip() for origin in self.cors_origins.split(",") if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
