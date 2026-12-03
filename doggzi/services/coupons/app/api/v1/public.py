from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.security import AuthUser, get_user
from ...db import get_db
from ...models import Coupon
from ...schemas.coupons import ValidateIn, ValidateOut
from .logic import check

router = APIRouter(tags=["coupons"])


@router.post("/validate", response_model=ValidateOut, summary="Preview a coupon's discount; never errors for a wrong/expired code")
def validate(body: ValidateIn, user: AuthUser = Depends(get_user), db: Session = Depends(get_db)) -> ValidateOut:
    coupon = db.scalar(select(Coupon).where(Coupon.code == body.code.strip().upper()))
    return check(db, coupon, body.scope, body.subtotal_paise, user.id)
