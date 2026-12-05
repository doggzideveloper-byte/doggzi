"""The one caller we notify when a booking payment is captured out-of-band (the webhook, as a
safety net for a browser that closed before the checkout page could call booking's own /pay/verify).
Mirrors market_client.py."""
import logging
import uuid

import httpx

from .config import get_settings

log = logging.getLogger("payments.booking_client")


def mark_booking_paid(source_order_id: uuid.UUID, razorpay_payment_id: str) -> bool:
    s = get_settings()
    url = f"{s.booking_url}/api/booking/v1/internal/admin/bookings/{source_order_id}/mark-paid"
    try:
        r = httpx.post(url, json={"razorpay_payment_id": razorpay_payment_id}, headers={"X-Internal-Token": s.booking_token}, timeout=10)
        if r.status_code >= 400:
            log.warning("mark-paid %s -> %s %s", source_order_id, r.status_code, r.text[:300])
            return False
        return True
    except httpx.HTTPError as e:
        log.warning("mark-paid %s failed: %s", source_order_id, e)
        return False
