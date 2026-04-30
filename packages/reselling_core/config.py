from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Reselling Deal Finder"
    environment: Literal["local", "test", "production"] = "local"
    database_url: str = "postgresql+psycopg://reseller:reseller@db:5432/reselling"
    api_cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])

    ebay_client_id: str | None = None
    ebay_client_secret: str | None = None
    ebay_marketplace_id: str = "EBAY_IT"
    ebay_base_url: str = "https://api.ebay.com"
    ebay_oauth_scope: str = "https://api.ebay.com/oauth/api_scope"

    telegram_bot_token: str | None = None
    telegram_chat_id: str | None = None

    resale_fee_rate: float = 0.1325
    benchmark_window_days: int = 30
    minimum_comparable_count: int = 8
    default_discount_threshold: float = 0.18
    default_match_confidence_threshold: float = 0.7
    default_min_expected_margin: float = 25.0
    worker_interval_minutes: int = 20


@lru_cache
def get_settings() -> Settings:
    return Settings()

