"""The ONE new webhook for the website (demo.doggzi.com). This is a different host/URL from the
existing mobile-app webhook at backend.doggzi.com -- that one is untouched by this service entirely.

Idempotent: every event is logged once in webhook_events (keyed by Razorpay's event id, or a
deterministic fallback built from the event name + entity id when Razorpay omits one) before it's acted on,
so a retried delivery is a no-op.
"""
import logging

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.booking_client import mark_booking_paid
from ...core.market_client import mark_order_paid
from ...core.razorpay_client import verify_webhook_signature
from ...db import get_db
from ...models import Payment, PaymentLink, Refund, WebhookEvent

log = logging.getLogger("payments.webhooks")
router = APIRouter(tags=["webhooks"])
LINK_STATUS = {"payment_link.paid": "paid", "payment_link.expired": "expired", "payment_link.cancelled": "cancelled"}


def _entity_id(payload: dict, kind: str) -> str | None:
    return (payload.get(kind, {}).get("entity") or {}).get("id")


@router.post("/webhooks/razorpay", status_code=status.HTTP_200_OK)
async def razorpay_webhook(request: Request, db: Session = Depends(get_db), x_razorpay_signature: str | None = Header(default=None)) -> dict:
    raw = await request.body()
    if not verify_webhook_signature(raw, x_razorpay_signature or ""):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Bad signature")
    body = await request.json()
    event = body.get("event", "")
    payload = body.get("payload", {})
    kind = event.split(".", 1)[0] if event else ""
    event_id = body.get("id") or f"{event}:{_entity_id(payload, kind) or _entity_id(payload, 'payment_link')}"

    try:
        db.add(WebhookEvent(razorpay_event_id=event_id, event_type=event))
        db.flush()
    except IntegrityError:
        db.rollback()
        return {"ok": True, "duplicate": True}  # already processed this exact event once

    if event == "payment.captured":
        _on_captured(db, payload)
    elif event == "payment.failed":
        _on_failed(db, payload)
    elif event == "refund.processed":
        _on_refund(db, payload)
    elif event in LINK_STATUS:
        _on_payment_link(db, payload, LINK_STATUS[event])
    else:
        log.info("unhandled event %s", event)
    db.commit()
    return {"ok": True}


def _on_captured(db: Session, payload: dict) -> None:
    entity = payload.get("payment", {}).get("entity", {})
    p = db.scalar(select(Payment).where(Payment.razorpay_order_id == entity.get("order_id")).with_for_update())
    if not p:
        log.warning("payment.captured for unknown order %s", entity.get("order_id"))
        return
    if p.status != "captured":
        p.razorpay_payment_id, p.status, p.method = entity.get("id"), "captured", entity.get("method")
    if p.source_service == "market":
        mark_order_paid(p.source_order_id, p.razorpay_payment_id)
    elif p.source_service == "booking":
        mark_booking_paid(p.source_order_id, p.razorpay_payment_id)


def _on_failed(db: Session, payload: dict) -> None:
    entity = payload.get("payment", {}).get("entity", {})
    p = db.scalar(select(Payment).where(Payment.razorpay_order_id == entity.get("order_id")).with_for_update())
    if p and p.status == "created":
        p.status = "failed"


def _on_refund(db: Session, payload: dict) -> None:
    entity = payload.get("refund", {}).get("entity", {})
    p = db.scalar(select(Payment).where(Payment.razorpay_payment_id == entity.get("payment_id")).with_for_update())
    if not p:
        log.warning("refund.processed for unknown payment %s", entity.get("payment_id"))
        return
    already = db.scalar(select(Refund).where(Refund.razorpay_refund_id == entity.get("id")))
    if not already:
        amount = entity.get("amount", 0)
        db.add(Refund(payment_id=p.id, razorpay_refund_id=entity.get("id"), amount_paise=amount, reason="Initiated outside Doggzi admin", status="processed", created_by="razorpay_webhook"))
        p.refunded_paise += amount
        p.status = "refunded" if p.refunded_paise >= p.amount_paise else "partially_refunded"


def _on_payment_link(db: Session, payload: dict, new_status: str) -> None:
    entity = payload.get("payment_link", {}).get("entity", {})
    rpl_id = entity.get("id")
    if not rpl_id:
        return
    link = db.scalar(select(PaymentLink).where(PaymentLink.razorpay_payment_link_id == rpl_id).with_for_update())
    if not link:
        # Seen before Phase B's "create" ever ran locally (e.g. a link made directly on the dashboard).
        link = PaymentLink(razorpay_payment_link_id=rpl_id, amount_paise=entity.get("amount", 0), short_url=entity.get("short_url"),
                            customer_name=(entity.get("customer") or {}).get("name"), customer_phone=(entity.get("customer") or {}).get("contact"),
                            customer_email=(entity.get("customer") or {}).get("email"), bill_note=entity.get("description"), created_by="razorpay_webhook")
        db.add(link)
    link.status = new_status
    if entity.get("amount") is not None:
        link.amount_paise = entity["amount"]
