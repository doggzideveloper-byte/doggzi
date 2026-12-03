"""Payment Links (ADMIN only). Proxies to the payments service's /internal/payment-links API.
Every write is recorded in the audit log."""
import uuid

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.access import Staff, admin_only
from ...core.audit import record
from ...core.upstream import Upstream, get_upstream
from ...db import get_db
from .common import inr

router = APIRouter(prefix="/payment-links", tags=["payment links"])


@router.get("", summary="Every payment link, newest first")
def payment_links(_: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream)) -> list[dict]:
    return up.get("payments", "/payment-links")


class CreateIn(BaseModel):
    amount_paise: int = Field(gt=0)
    bill_note: str | None = Field(default=None, max_length=200)
    customer_name: str | None = Field(default=None, max_length=80)
    customer_phone: str | None = Field(default=None, max_length=16)
    customer_email: str | None = Field(default=None, max_length=120)
    expiry_days: int = Field(default=7, ge=1, le=90)
    linked_order_id: uuid.UUID | None = None
    linked_booking_id: uuid.UUID | None = None


@router.post("", status_code=201, summary="Create a Razorpay payment link")
def create(body: CreateIn, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.post("payments", "/payment-links", {**body.model_dump(mode="json"), "created_by": who.phone(who.user.phone)})
    record(db, who, "Payments", f"Created a payment link for {inr(r['amount_paise'])}" + (f" ({r['customer_name']})" if r.get("customer_name") else ""), target=r["id"])
    return r


@router.post("/{link_id}/cancel", summary="Cancel a payment link that hasn't been paid yet")
def cancel(link_id: uuid.UUID, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.post("payments", f"/payment-links/{link_id}/cancel")
    record(db, who, "Payments", f"Cancelled payment link for {inr(r['amount_paise'])}", target=str(link_id), before="created", after="cancelled")
    return r


class LinkIn(BaseModel):
    linked_order_id: uuid.UUID | None = None
    linked_booking_id: uuid.UUID | None = None


@router.patch("/{link_id}/link", summary="Reconcile: tag a paid link to an order or booking")
def link(link_id: uuid.UUID, body: LinkIn, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.patch("payments", f"/payment-links/{link_id}/link", body.model_dump(mode="json"))
    record(db, who, "Payments", "Reconciled a payment link", target=str(link_id))
    return r
