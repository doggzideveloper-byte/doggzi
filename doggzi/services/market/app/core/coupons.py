"""Calls the coupons service's /internal/redeem right before an order commits. Mirrors how
services/admin's Upstream talks to other services' internal APIs (X-Internal-Token, never through
the gateway)."""
import uuid

import httpx
from fastapi import HTTPException, status

from .config import get_settings


def redeem(code: str, subtotal_paise: int, user_id: uuid.UUID, order_ref: str) -> int:
    """Re-validates and atomically redeems a coupon for the "marketplace" scope. Returns the
    discount in paise, or raises a 422 with a friendly message the checkout drawer can show as-is."""
    s = get_settings()
    try:
        r = httpx.post(
            f"{s.coupons_url}/api/coupons/v1/internal/redeem",
            json={"code": code, "scope": "marketplace", "subtotal_paise": subtotal_paise, "user_id": str(user_id), "order_ref": order_ref},
            headers={"X-Internal-Token": s.internal_token}, timeout=5,
        )
    except httpx.HTTPError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Couldn't apply the coupon. Please try again.") from e
    if r.status_code == 422:
        detail = r.json().get("detail") or {}
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, detail.get("message") or "That coupon code doesn't apply to this order")
    if r.status_code >= 400:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Couldn't apply the coupon. Please try again.")
    return r.json()["discount_paise"]
