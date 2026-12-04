import uuid

from sqlalchemy import Boolean, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base
from .base import TimestampMixin


class Address(TimestampMixin, Base):
    """Saved addresses: one user, many addresses, reused across Services and Marketplace checkout.
    Guests never get one (no owner_user_id) -- they fall back to typing an address each time."""

    __tablename__ = "addresses"
    owner_user_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    label: Mapped[str | None] = mapped_column(String(40))  # e.g. "Home", "Work"
    line1: Mapped[str] = mapped_column(String(120), nullable=False)
    line2: Mapped[str | None] = mapped_column(String(120))
    landmark: Mapped[str | None] = mapped_column(String(120))
    city: Mapped[str] = mapped_column(String(60), nullable=False)
    pincode: Mapped[str] = mapped_column(String(6), nullable=False)
    lat: Mapped[float | None] = mapped_column()
    lng: Mapped[float | None] = mapped_column()
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    __table_args__ = (Index("ix_addresses_owner_user_id", "owner_user_id"),)
