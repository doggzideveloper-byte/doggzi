import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from ..core.time import utcnow
from ..db import Base


class TimestampMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


PAYMENT_STATUSES = ("created", "captured", "failed", "refunded", "partially_refunded", "cancelled")


class Payment(TimestampMixin, Base):
    """One row per Razorpay order we create. `source_service` + `source_order_id` point back at the
    order/booking that asked for it (today only market, for Marketplace and the Fresh Food offer)."""

    __tablename__ = "payments"
    source_service: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    source_order_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    razorpay_order_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    razorpay_payment_id: Mapped[str | None] = mapped_column(String(64), unique=True)
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="created")
    method: Mapped[str | None] = mapped_column(String(20))
    refunded_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    __table_args__ = (CheckConstraint(f"status in {PAYMENT_STATUSES}", name="ck_payments_status"),)


class Refund(TimestampMixin, Base):
    __tablename__ = "refunds"
    payment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("payments.id"), nullable=False, index=True)
    razorpay_refund_id: Mapped[str | None] = mapped_column(String(64))
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[str] = mapped_column(String(300), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="processed")  # processed|failed
    created_by: Mapped[str] = mapped_column(String(80), nullable=False)  # admin identity (phone or console user id)


class PaymentLink(TimestampMixin, Base):
    """Phase B (admin "Payment links") creates these; this table + the webhook handler exist from
    Phase A so `payment_link.*` events never 500 if Razorpay sends one early."""

    __tablename__ = "payment_links"
    razorpay_payment_link_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    short_url: Mapped[str | None] = mapped_column(String(300))
    amount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    bill_note: Mapped[str | None] = mapped_column(String(200))
    customer_name: Mapped[str | None] = mapped_column(String(80))
    customer_phone: Mapped[str | None] = mapped_column(String(16))
    customer_email: Mapped[str | None] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="created")  # created|paid|expired|cancelled
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    linked_order_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    linked_booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    created_by: Mapped[str] = mapped_column(String(80), nullable=False, default="")


class WebhookEvent(TimestampMixin, Base):
    """Idempotency log: Razorpay's own event id, so a retried webhook delivery is a no-op."""

    __tablename__ = "webhook_events"
    razorpay_event_id: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
