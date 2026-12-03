"""Service-to-service only (X-Internal-Token); the gateway 404s every /v1/internal/ path.
market (today) creates orders, verifies the checkout callback, and triggers refunds through here."""
import logging
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.razorpay_client import RazorpayError, create_order, fetch_payment, refund_payment, verify_payment_signature
from ...core.security import internal_only
from ...core.time import utcnow
from ...db import get_db
from ...models import Payment, Refund
from ...schemas.payments import CreateOrderIn, CreateOrderOut, RefundIn, RefundOut, VerifyIn, VerifyOut

log = logging.getLogger("payments.internal")
router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(internal_only)])


@router.post("/orders", response_model=CreateOrderOut, status_code=status.HTTP_201_CREATED)
def create(body: CreateOrderIn, db: Session = Depends(get_db)) -> CreateOrderOut:
    s = get_settings()
    existing = db.scalar(select(Payment).where(Payment.source_service == body.source_service, Payment.source_order_id == body.source_order_id, Payment.status == "created"))
    if existing:
        return CreateOrderOut(razorpay_order_id=existing.razorpay_order_id, key_id=s.razorpay_key_id, amount_paise=existing.amount_paise)
    try:
        rp_order = create_order(body.amount_paise, body.receipt, {**body.notes, "source_service": body.source_service, "source_order_id": str(body.source_order_id)})
    except RazorpayError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Razorpay order creation failed: {e}") from e
    db.add(Payment(source_service=body.source_service, source_order_id=body.source_order_id, razorpay_order_id=rp_order["id"], amount_paise=body.amount_paise, status="created"))
    db.commit()
    return CreateOrderOut(razorpay_order_id=rp_order["id"], key_id=s.razorpay_key_id, amount_paise=body.amount_paise)


def _get_payment_for_order(db: Session, source_order_id: uuid.UUID, razorpay_order_id: str, lock: bool = False) -> Payment:
    stmt = select(Payment).where(Payment.source_order_id == source_order_id, Payment.razorpay_order_id == razorpay_order_id)
    p = db.scalar(stmt.with_for_update() if lock else stmt)
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No payment order found for this order")
    return p


@router.post("/verify", response_model=VerifyOut)
def verify(body: VerifyIn, db: Session = Depends(get_db)) -> VerifyOut:
    p = _get_payment_for_order(db, body.source_order_id, body.razorpay_order_id, lock=True)
    if p.status == "captured":  # idempotent: the webhook may have already landed this
        return VerifyOut(ok=True, status=p.status, amount_paise=p.amount_paise, method=p.method)
    if p.status != "created":
        raise HTTPException(status.HTTP_409_CONFLICT, f"Payment is {p.status}")
    if not verify_payment_signature(body.razorpay_order_id, body.razorpay_payment_id, body.razorpay_signature):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Signature verification failed")
    try:
        rp_payment = fetch_payment(body.razorpay_payment_id)
    except RazorpayError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not confirm the payment with Razorpay: {e}") from e
    amount = rp_payment.get("amount")
    if amount is not None and amount != p.amount_paise:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Amount mismatch")
    p.razorpay_payment_id, p.status, p.method = body.razorpay_payment_id, "captured", rp_payment.get("method")
    db.commit()
    return VerifyOut(ok=True, status=p.status, amount_paise=p.amount_paise, method=p.method)


@router.post("/refunds", response_model=RefundOut)
def refund(body: RefundIn, db: Session = Depends(get_db)) -> RefundOut:
    p = db.scalar(select(Payment).where(Payment.source_order_id == body.source_order_id, Payment.status.in_(("captured", "partially_refunded"))).with_for_update())
    if not p:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No captured payment found for this order")
    remaining = p.amount_paise - p.refunded_paise
    amount = body.amount_paise or remaining
    if amount > remaining:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Only {remaining} paise is left to refund")
    try:
        rp_refund = refund_payment(p.razorpay_payment_id, amount, {"reason": body.reason})
    except RazorpayError as e:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Razorpay refund failed: {e}") from e
    p.refunded_paise += amount
    p.status = "refunded" if p.refunded_paise >= p.amount_paise else "partially_refunded"
    db.add(Refund(payment_id=p.id, razorpay_refund_id=rp_refund.get("id"), amount_paise=amount, reason=body.reason, status="processed", created_by=body.created_by))
    db.commit()
    return RefundOut(razorpay_refund_id=rp_refund.get("id"), amount_paise=amount, status="processed", payment_status=p.status)


@router.post("/sweep-abandoned", summary="Fail Payments left in 'created' past the abandonment window (called on a timer)")
def sweep_abandoned(db: Session = Depends(get_db)) -> dict:
    s = get_settings()
    cutoff = utcnow().timestamp() - s.abandoned_payment_minutes * 60
    stale = db.scalars(select(Payment).where(Payment.status == "created")).all()
    swept = []
    for p in stale:
        if p.created_at.timestamp() < cutoff:
            p.status = "failed"
            swept.append(str(p.id))
    if swept:
        db.commit()
    return {"swept": swept}
