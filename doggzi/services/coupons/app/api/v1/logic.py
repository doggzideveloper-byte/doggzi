"""Shared discount/eligibility computation used by both the read-only /validate preview
and the row-locked /internal/redeem (so the two can never disagree)."""
import uuid
from datetime import datetime, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ...core.time import utcnow
from ...models import Coupon, CouponRedemption
from ...schemas.coupons import CouponOut, Reason, RequestScope, ValidateOut


def aware(d: datetime) -> datetime:
    """SQLite drops tzinfo on round-trip; Postgres (timezone(True) columns) doesn't. Stored values are always UTC."""
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

MESSAGES: dict[Reason, str] = {
    "not_found": "We couldn't find that code",
    "not_active": "This code isn't active",
    "expired": "This code has expired",
    "min_order": "Add a bit more to your order to use this code",
    "scope_mismatch": "This code isn't valid here",
    "limit_reached": "This code has already been used the maximum number of times",
    "first_order_only": "This code is only for your first order",
}


def discount_for(coupon: Coupon, subtotal_paise: int) -> int:
    if coupon.type == "flat":
        return min(coupon.value, subtotal_paise)
    raw = subtotal_paise * coupon.value // 100
    cap = coupon.max_discount_paise if coupon.max_discount_paise is not None else subtotal_paise
    return min(raw, cap, subtotal_paise)


def check(db: Session, coupon: Coupon | None, scope: RequestScope, subtotal_paise: int, user_id: uuid.UUID) -> ValidateOut:
    if coupon is None:
        return ValidateOut(valid=False, reason="not_found", message=MESSAGES["not_found"])
    if not coupon.active:
        return ValidateOut(valid=False, reason="not_active", message=MESSAGES["not_active"])
    now = utcnow()
    if now < aware(coupon.valid_from) or now > aware(coupon.valid_to):
        return ValidateOut(valid=False, reason="expired", message=MESSAGES["expired"])
    if coupon.scope not in (scope, "all"):
        return ValidateOut(valid=False, reason="scope_mismatch", message=MESSAGES["scope_mismatch"])
    if subtotal_paise < coupon.min_order_paise:
        return ValidateOut(valid=False, reason="min_order", message=f"{MESSAGES['min_order']} (min ₹{coupon.min_order_paise / 100:.0f})")
    if coupon.total_limit is not None:
        total_used = db.scalar(select(func.count()).select_from(CouponRedemption).where(CouponRedemption.coupon_id == coupon.id)) or 0
        if total_used >= coupon.total_limit:
            return ValidateOut(valid=False, reason="limit_reached", message=MESSAGES["limit_reached"])
    if coupon.per_user_limit is not None:
        user_used = db.scalar(select(func.count()).select_from(CouponRedemption).where(CouponRedemption.coupon_id == coupon.id, CouponRedemption.user_id == user_id)) or 0
        if user_used >= coupon.per_user_limit:
            return ValidateOut(valid=False, reason="limit_reached", message=MESSAGES["limit_reached"])
    if coupon.first_order_only:
        # This service only sees coupon history, not the user's full order history across booking/market/bundles —
        # "first order" is interpreted here as "first coupon redemption by this user", which is the only signal we have.
        any_prior = db.scalar(select(func.count()).select_from(CouponRedemption).where(CouponRedemption.user_id == user_id))
        if any_prior:
            return ValidateOut(valid=False, reason="first_order_only", message=MESSAGES["first_order_only"])
    return ValidateOut(valid=True, discount_paise=discount_for(coupon, subtotal_paise))


def coupon_out(db: Session, c: Coupon) -> CouponOut:
    count = db.scalar(select(func.count()).select_from(CouponRedemption).where(CouponRedemption.coupon_id == c.id)) or 0
    total = db.scalar(select(func.coalesce(func.sum(CouponRedemption.discount_paise), 0)).where(CouponRedemption.coupon_id == c.id)) or 0
    return CouponOut(
        id=c.id, code=c.code, type=c.type, value=c.value, max_discount_paise=c.max_discount_paise, min_order_paise=c.min_order_paise,
        scope=c.scope, first_order_only=c.first_order_only, total_limit=c.total_limit, per_user_limit=c.per_user_limit,
        valid_from=c.valid_from, valid_to=c.valid_to, active=c.active, created_at=c.created_at, updated_at=c.updated_at,
        redeemed_count=count, redeemed_total_paise=total,
    )
