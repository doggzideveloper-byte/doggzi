"""Right after a real OTP login, re-point that phone's earlier guest orders/bookings to the new
account. Best-effort: market or booking being briefly unreachable must never fail the login itself."""
import logging
import uuid

import httpx

from .config import get_settings

log = logging.getLogger("auth.linking")


def link_guest_orders(phone: str, user_id: uuid.UUID) -> None:
    s = get_settings()
    for name, url in (("market", s.market_url), ("booking", s.booking_url)):
        try:
            httpx.post(
                f"{url}/api/{name}/v1/internal/auth/link-guest",
                json={"phone": phone, "user_id": str(user_id)},
                headers={"X-Internal-Token": s.internal_token},
                timeout=5,
            ).raise_for_status()
        except httpx.HTTPError as e:
            log.warning("link-guest to %s failed: %s", name, e)
