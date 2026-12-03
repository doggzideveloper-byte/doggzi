"""Calls market's /internal/bundle-order to create a real order for the accessory leg. Any
failure here is caught by the caller and turned into a 'failed' sub-order — it never blocks the
(already-paid) bundle order."""
import uuid

import httpx

from .config import get_settings


class MarketOrderFailed(Exception):
    pass


def create_order(user_id: uuid.UUID, listing_id: uuid.UUID, address: dict, pet_snapshot: dict | None) -> tuple[uuid.UUID, uuid.UUID]:
    s = get_settings()
    try:
        r = httpx.post(
            f"{s.market_url}/api/market/v1/internal/bundle-order",
            json={"user_id": str(user_id), "listing_id": str(listing_id), "address": address, "pet": pet_snapshot},
            headers={"X-Internal-Token": s.internal_token}, timeout=8,
        )
    except httpx.HTTPError as e:
        raise MarketOrderFailed(str(e)) from e
    if r.status_code != 201:
        detail = r.text[:200]
        try:
            detail = r.json().get("detail", detail)
        except ValueError:
            pass
        raise MarketOrderFailed(f"{r.status_code}: {detail}")
    body = r.json()
    return uuid.UUID(body["order_id"]), uuid.UUID(body["sub_order_id"])
