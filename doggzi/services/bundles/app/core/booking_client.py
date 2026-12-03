"""Calls booking's /internal/bundle-booking to create a real booking for the grooming leg. Any
failure here is caught by the caller and turned into a 'failed' sub-order — it never blocks the
(already-paid) bundle order."""
import uuid

import httpx

from .config import get_settings


class BookingFailed(Exception):
    pass


def create_booking(user_id: uuid.UUID, pet_id: uuid.UUID, pet_snapshot: dict, slot_id: uuid.UUID, item_slug: str, address: dict, customer_phone: str | None) -> uuid.UUID:
    s = get_settings()
    try:
        r = httpx.post(
            f"{s.booking_url}/api/booking/v1/internal/bundle-booking",
            json={"user_id": str(user_id), "pet_id": str(pet_id), "pet_snapshot": pet_snapshot, "slot_id": str(slot_id), "item_slug": item_slug, "address": address, "customer_phone": customer_phone},
            headers={"X-Internal-Token": s.internal_token}, timeout=8,
        )
    except httpx.HTTPError as e:
        raise BookingFailed(str(e)) from e
    if r.status_code != 201:
        detail = r.text[:200]
        try:
            detail = r.json().get("detail", detail)
        except ValueError:
            pass
        raise BookingFailed(f"{r.status_code}: {detail}")
    return uuid.UUID(r.json()["booking_id"])
