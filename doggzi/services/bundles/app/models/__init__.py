import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..core.time import utcnow
from ..db import Base

Json = JSONB().with_variant(JSON(), "sqlite")


class TimestampMixin:
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


VERTICALS = ("fresh_food", "grooming", "accessory")
BUNDLE_ORDER_STATUSES = ("pending_payment", "paid", "cancelled")
SUB_STATUSES_FRESH_FOOD = ("pending_payment", "pending_dispatch", "sent_to_kitchen", "out_for_delivery", "delivered", "cancelled")
SUB_STATUSES_LINKED = ("pending_payment", "created", "failed")


def _in(col: str, values: tuple[str, ...]) -> str:
    return f"{col} in ({', '.join(repr(v) for v in values)})"


class Bundle(TimestampMixin, Base):
    """A seasonal bundle (e.g. the Christmas Bundle): data-driven so admin can set price, contents,
    the active window and a daily cap without a deploy."""

    __tablename__ = "bundles"
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    price_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    daily_cap: Mapped[int | None] = mapped_column(Integer)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    items: Mapped[list["BundleItem"]] = relationship(lazy="selectin", order_by="BundleItem.sort_order", cascade="all, delete-orphan")


class BundleItem(TimestampMixin, Base):
    __tablename__ = "bundle_items"
    bundle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("bundles.id"), nullable=False, index=True)
    vertical: Mapped[str] = mapped_column(String(12), nullable=False)  # fresh_food|grooming|accessory
    ref: Mapped[str | None] = mapped_column(String(80))  # grooming: a booking ServiceItem slug. accessory: a market listing_id. fresh_food: unused.
    qty: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    label: Mapped[str] = mapped_column(String(120), nullable=False)
    value_paise: Mapped[int | None] = mapped_column(Integer)  # "worth ₹X" for the total-value comparison; None = not shown
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    __table_args__ = (CheckConstraint(_in("vertical", VERTICALS), name="ck_bundle_items_vertical"),)


class BundleOrder(TimestampMixin, Base):
    __tablename__ = "bundle_orders"
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False, index=True)
    bundle_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("bundles.id"), nullable=False)
    address_json: Mapped[dict] = mapped_column(Json, nullable=False)
    pet_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    pet_snapshot: Mapped[dict | None] = mapped_column(Json)
    selections_json: Mapped[dict] = mapped_column(Json, nullable=False)  # {grooming_slot_id, accessory_bundle_item_id}
    coupon_code: Mapped[str | None] = mapped_column(String(32))
    total_paise: Mapped[int] = mapped_column(Integer, nullable=False)
    discount_paise: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending_payment")
    sub_orders: Mapped[list["BundleSubOrder"]] = relationship(lazy="selectin", order_by="BundleSubOrder.created_at")
    __table_args__ = (CheckConstraint(_in("status", BUNDLE_ORDER_STATUSES), name="ck_bundle_orders_status"),)


class BundleSubOrder(TimestampMixin, Base):
    __tablename__ = "bundle_sub_orders"
    bundle_order_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("bundle_orders.id"), nullable=False, index=True)
    vertical: Mapped[str] = mapped_column(String(12), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending_payment")
    ref_booking_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ref_market_order_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    ref_market_sub_order_id: Mapped[uuid.UUID | None] = mapped_column(Uuid)
    note: Mapped[str | None] = mapped_column(String(300))
    __table_args__ = (CheckConstraint(_in("vertical", VERTICALS), name="ck_bundle_sub_orders_vertical"),
                      Index("ix_bundle_sub_orders_order", "bundle_order_id"))
