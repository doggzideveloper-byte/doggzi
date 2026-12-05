"""Calls into the payments service's /internal/ API (X-Internal-Token). The one place booking talks
Razorpay -- it never holds a key itself, only the payments service does."""
import uuid

import httpx
from fastapi import HTTPException, status

from .config import get_settings


def _post(path: str, json: dict) -> dict:
    s = get_settings()
    try:
        r = httpx.post(f"{s.payments_url}/api/payments/v1/internal{path}", json=json, headers={"X-Internal-Token": s.internal_token}, timeout=10)
    except httpx.HTTPError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Payments service is unavailable. Try again.") from e
    if r.status_code >= 400:
        try:
            detail = r.json().get("detail")
        except ValueError:
            detail = r.text
        raise HTTPException(r.status_code if r.status_code < 500 else status.HTTP_502_BAD_GATEWAY, detail if r.status_code < 500 else "Payments service had a problem. Try again.")
    return r.json()


def create_order(source_order_id: uuid.UUID, amount_paise: int, receipt: str) -> dict:
    return _post("/orders", {"source_service": "booking", "source_order_id": str(source_order_id), "amount_paise": amount_paise, "receipt": receipt, "notes": {}})


def verify(source_order_id: uuid.UUID, razorpay_order_id: str, razorpay_payment_id: str, razorpay_signature: str) -> dict:
    return _post("/verify", {"source_order_id": str(source_order_id), "razorpay_order_id": razorpay_order_id, "razorpay_payment_id": razorpay_payment_id, "razorpay_signature": razorpay_signature})


def refund(source_order_id: uuid.UUID, amount_paise: int | None, reason: str, created_by: str) -> dict:
    return _post("/refunds", {"source_order_id": str(source_order_id), "amount_paise": amount_paise, "reason": reason, "created_by": created_by})
