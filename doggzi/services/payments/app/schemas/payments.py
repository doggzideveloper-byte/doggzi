import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class CreateOrderIn(BaseModel):
    source_service: str = Field(min_length=1, max_length=20)
    source_order_id: uuid.UUID
    amount_paise: int = Field(gt=0)
    receipt: str = Field(min_length=1, max_length=40)
    notes: dict = Field(default_factory=dict)


class CreateOrderOut(BaseModel):
    razorpay_order_id: str
    key_id: str
    amount_paise: int
    currency: str = "INR"


class VerifyIn(BaseModel):
    source_order_id: uuid.UUID
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str


class VerifyOut(BaseModel):
    ok: bool
    status: str
    amount_paise: int
    method: str | None = None


class RefundIn(BaseModel):
    source_order_id: uuid.UUID
    amount_paise: int | None = Field(default=None, gt=0, description="Omit for a full refund of whatever hasn't been refunded yet")
    reason: str = Field(min_length=1, max_length=300)
    created_by: str = Field(min_length=1, max_length=80)


class RefundOut(BaseModel):
    razorpay_refund_id: str | None
    amount_paise: int
    status: str
    payment_status: str


class CreatePaymentLinkIn(BaseModel):
    amount_paise: int = Field(gt=0)
    bill_note: str | None = Field(default=None, max_length=200)
    customer_name: str | None = Field(default=None, max_length=80)
    customer_phone: str | None = Field(default=None, max_length=16)
    customer_email: str | None = Field(default=None, max_length=120)
    expiry_days: int = Field(default=7, ge=1, le=90)
    linked_order_id: uuid.UUID | None = None
    linked_booking_id: uuid.UUID | None = None
    created_by: str = Field(min_length=1, max_length=80)


class PaymentLinkOut(BaseModel):
    id: uuid.UUID
    razorpay_payment_link_id: str
    short_url: str | None
    amount_paise: int
    bill_note: str | None
    customer_name: str | None
    customer_phone: str | None
    customer_email: str | None
    status: str
    expires_at: datetime | None
    linked_order_id: uuid.UUID | None
    linked_booking_id: uuid.UUID | None
    created_by: str
    created_at: datetime


class LinkOrderIn(BaseModel):
    linked_order_id: uuid.UUID | None = None
    linked_booking_id: uuid.UUID | None = None
