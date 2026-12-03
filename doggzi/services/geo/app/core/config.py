from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

# DRAFT serviceable pincodes (Delhi NCR) — same values as services/booking/app/core/config.py's
# _DEFAULT_PINS. Override with SERVICEABLE_PINCODES. Mumbai zone is empty today (service area is
# Delhi NCR only, per apps/web/src/content/site-config.ts) — MUMBAI_PINCODES is an independently
# configurable slot so ops can fill it in when that zone launches, without a code change.
_DEFAULT_PINS = (
    "122001,122002,122003,122004,122005,122006,122007,122008,122009,122010,"
    "122011,122012,122013,122014,122015,122016,122017,122018,"
    "201301,201302,201303,201304,201305,201306,201307,201308,201309,201310,"
    "110017,110024,110048,110049,110065,110070"
)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    service_name: str = "geo"
    redis_url: str = ""
    geo_provider: Literal["google", "nominatim"] = "nominatim"
    google_maps_key: str = ""
    nominatim_base_url: str = "https://nominatim.openstreetmap.org"
    # Nominatim's usage policy requires a real identifying User-Agent (no default browser UA).
    nominatim_user_agent: str = "Doggzi/1.0 (contact: ops@doggzi.app)"
    reverse_cache_seconds: int = 86400  # a lat/lng rounded to ~100m rarely changes pincode
    rate_limit_per_minute: int = 30  # per caller IP
    serviceable_pincodes: str = _DEFAULT_PINS
    mumbai_pincodes: str = ""

    @property
    def pincodes(self) -> set[str]:
        return {p.strip() for p in f"{self.serviceable_pincodes},{self.mumbai_pincodes}".split(",") if p.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
