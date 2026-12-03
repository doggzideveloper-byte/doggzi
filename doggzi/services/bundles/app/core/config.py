from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "bundles"
    database_url: str = "sqlite:///./bundles.db"
    auth_jwt_secret: str = ""
    internal_token: str = ""
    coupons_url: str = "http://coupons:8000"
    booking_url: str = "http://booking:8000"
    market_url: str = "http://market:8000"
    notification_url: str = "http://notification:8000"
    ops_whatsapp: str = ""
    seed_demo: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
