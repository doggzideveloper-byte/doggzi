from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "payments"
    database_url: str = "sqlite:///./payments.db"
    internal_token: str = ""
    # mock = no Razorpay call, a deterministic fake order/payment id (local dev / tests).
    razorpay_mode: str = "mock"
    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""
    # Services that may create orders through us and receive the paid/failed callback.
    market_url: str = "http://market:8000"
    market_internal_token: str = ""  # falls back to internal_token if unset
    booking_url: str = "http://booking:8000"
    booking_internal_token: str = ""  # falls back to internal_token if unset
    abandoned_payment_minutes: int = 30
    sweep_seconds: int = 30  # 0 = no background sweep (still swept lazily on read)

    @property
    def market_token(self) -> str:
        return self.market_internal_token or self.internal_token

    @property
    def booking_token(self) -> str:
        return self.booking_internal_token or self.internal_token


@lru_cache
def get_settings() -> Settings:
    return Settings()
