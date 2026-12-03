import uuid
from datetime import datetime

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from ..core.time import utcnow
from ..db import Base


class TimestampMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Coupon(TimestampMixin, Base):
    __tablename__ = "coupons"
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    type: Mapped[str] = mapped_column(String(8), nullable=False)  # 'percent'|'flat'
    value: Mapped[int] = mapped_column(Integer, nullable=False)  # percent: 1-100; flat: paise
    max_discount_paise: Mapped[int | None] = mapped_column(Integer)
    min_order_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    scope: Mapped[str] = mapped_column(String(16), nullable=False, default="all")  # 'services'|'marketplace'|'bundle'|'all'
    first_order_only: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    total_limit: Mapped[int | None] = mapped_column(Integer)
    per_user_limit: Mapped[int | None] = mapped_column(Integer, default=1)
    valid_from: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    valid_to: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    __table_args__ = (
        CheckConstraint("type in ('percent','flat')", name="ck_coupons_type"),
        CheckConstraint("scope in ('services','marketplace','bundle','all')", name="ck_coupons_scope"),
    )


class CouponRedemption(TimestampMixin, Base):
    __tablename__ = "coupon_redemptions"
    coupon_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("coupons.id"), nullable=False, index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    order_ref: Mapped[str] = mapped_column(String(80), nullable=False)  # e.g. "market:<order_id>", "booking:<booking_id>", "bundles:<bundle_order_id>"
    discount_paise: Mapped[int] = mapped_column(Integer, nullable=False)
