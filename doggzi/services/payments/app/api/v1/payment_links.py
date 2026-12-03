"""Service-to-service only (X-Internal-Token); the gateway 404s every /v1/internal/ path.
services/admin is the only caller: it checks the console role (ADMIN only) and writes the audit log."""
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.razorpay_client import RazorpayError, cancel_payment_link, create_payment_link
from ...core.security import internal_only
from ...core.time import utcnow
from ...db import get_db
from ...models import PaymentLink
from ...schemas.payments import CreatePaymentLinkIn, LinkOrderIn, PaymentLinkOut

router = APIRouter(prefix="/internal/payment-links", tags=["internal: payment links"], dependencies=[Depends(internal_only)])


@router.post("", response_model=PaymentLinkOut, status_code=status.HTTP_201_CREATED)
def create(body: CreatePaymentLinkIn, db: Session = Depends(get_db)) -> PaymentLink:
    expires_at = utcnow() + timedelta(days=body.expiry_days)
    customer = {k: v for k, v in {"name": body.customer_name, "contact": body.customer_phone, "email": body.customer_email}.items() if v}
    try:
        rp_link = create_payment_link(body.amount_paise, body.bill_note or "Payment to Doggzi", customer, int(expires_at.timestamp()), {})
    except RazorpayError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Razorpay payment link creation failed: {e}") from e
    link = PaymentLink(razorpay_payment_link_id=rp_link["id"], short_url=rp_link.get("short_url"), amount_paise=body.amount_paise, bill_note=body.bill_note,
                        customer_name=body.customer_name, customer_phone=body.customer_phone, customer_email=body.customer_email, status="created",
                        expires_at=expires_at, linked_order_id=body.linked_order_id, linked_booking_id=body.linked_booking_id, created_by=body.created_by)
    db.add(link)
    db.commit()
    db.refresh(link)
    return link


@router.get("", response_model=list[PaymentLinkOut])
def list_links(db: Session = Depends(get_db)) -> list[PaymentLink]:
    return db.scalars(select(PaymentLink).order_by(PaymentLink.created_at.desc()).limit(300)).all()


@router.post("/{link_id}/cancel", response_model=PaymentLinkOut)
def cancel(link_id: uuid.UUID, db: Session = Depends(get_db)) -> PaymentLink:
    link = db.get(PaymentLink, link_id)
    if not link:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment link not found")
    if link.status != "created":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Link is {link.status}, not cancellable")
    try:
        cancel_payment_link(link.razorpay_payment_link_id)
    except RazorpayError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Razorpay cancel failed: {e}") from e
    link.status = "cancelled"
    db.commit()
    db.refresh(link)
    return link


@router.patch("/{link_id}/link", response_model=PaymentLinkOut, summary="Reconcile: tag a paid link to an order or booking")
def link_order(link_id: uuid.UUID, body: LinkOrderIn, db: Session = Depends(get_db)) -> PaymentLink:
    link = db.get(PaymentLink, link_id)
    if not link:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Payment link not found")
    link.linked_order_id = body.linked_order_id
    link.linked_booking_id = body.linked_booking_id
    db.commit()
    db.refresh(link)
    return link
