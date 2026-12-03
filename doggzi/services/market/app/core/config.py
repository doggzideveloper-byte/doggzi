from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "market"
    database_url: str = "sqlite:///./market.db"
    redis_url: str = ""
    auth_jwt_secret: str = ""
    catalog_cache_seconds: int = 120
    # mock = no real money moves; the order is confirmed by POST /orders/{id}/pay/mock.
    # razorpay = live checkout through the payments service (RAZORPAY_MODE on that service controls real vs mock Razorpay calls).
    payments_mode: str = "mock"
    payments_url: str = "http://payments:8000"
    reservation_minutes: int = 15
    # Real checkout needs longer than the mock one-click confirm: the customer is on the Razorpay sheet.
    reservation_minutes_live: int = 30
    max_qty_per_line: int = 10
    # Vendor SLA to accept a new sub-order (minutes; after that it goes to OPS).
    accept_sla_minutes: int = 10
    deliver_sla_minutes: int = 90  # after acceptance (Admin panel SLA countdown)
    # Console (Vendor panel)
    session_redis_url: str = ""  # shared with auth: "log out of all devices"
    internal_token: str = ""
    auth_url: str = "http://auth:8000"  # staff invites create the VENDOR login through auth's internal API
    notification_url: str = "http://notification:8000"
    code_secret: str = ""  # HMAC key for optional delivery codes (falls back to AUTH_JWT_SECRET)
    ops_whatsapp: str = ""
    seed_demo: bool = False
    media_dir: str = "./media"  # processed listing photos (WebP 320/640/1200); served by the gateway from a shared volume
    coupons_url: str = "http://coupons:8000"  # internal_token (above) doubles as the X-Internal-Token sent here


@lru_cache
def get_settings() -> Settings:
    return Settings()
