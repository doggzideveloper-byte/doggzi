"""Called synchronously by booking/market/bundles right before they commit an order, with the
server-computed subtotal. Locks the coupon row so two concurrent checkouts against the same
limited coupon can't both succeed (mirrors market's listing stock-reservation lock)."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.security import internal_only
from ...db import get_db
from ...models import Coupon, CouponRedemption
from ...schemas.coupons import RedeemIn, RedeemOut
from .logic import check, discount_for

router = APIRouter(prefix="/internal", tags=["internal"], dependencies=[Depends(internal_only)])


@router.post("/redeem", response_model=RedeemOut)
def redeem(body: RedeemIn, db: Session = Depends(get_db)) -> RedeemOut:
    coupon = db.scalar(select(Coupon).where(Coupon.code == body.code.strip().upper()).with_for_update())
    result = check(db, coupon, body.scope, body.subtotal_paise, body.user_id)
    if not result.valid or coupon is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, {"reason": result.reason, "message": result.message})
    discount = discount_for(coupon, body.subtotal_paise)
    db.add(CouponRedemption(coupon_id=coupon.id, user_id=body.user_id, order_ref=body.order_ref, discount_paise=discount))
    db.commit()
    return RedeemOut(discount_paise=discount, coupon_id=coupon.id)
