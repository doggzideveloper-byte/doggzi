"""Admin panel back office (service-to-service only). services/admin is the only caller: it checks the
console ADMIN role and writes the audit log. These routes trust X-Internal-Token and are never
reachable through the gateway (/internal/ is blocked at the gateway)."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.security import internal_only
from ...db import get_db
from ...models import Coupon
from ...schemas.coupons import CouponIn, CouponOut, CouponPatch
from .logic import coupon_out

router = APIRouter(prefix="/internal/admin", tags=["internal: admin"], dependencies=[Depends(internal_only)])


@router.get("/coupons", response_model=list[CouponOut])
def list_coupons(db: Session = Depends(get_db)) -> list[CouponOut]:
    rows = db.scalars(select(Coupon).order_by(Coupon.created_at.desc())).all()
    return [coupon_out(db, c) for c in rows]


@router.post("/coupons", response_model=CouponOut, status_code=status.HTTP_201_CREATED)
def create_coupon(body: CouponIn, db: Session = Depends(get_db)) -> CouponOut:
    code = body.code.strip().upper()
    if db.scalar(select(Coupon.id).where(Coupon.code == code)):
        raise HTTPException(status.HTTP_409_CONFLICT, "A coupon with this code already exists")
    c = Coupon(**{**body.model_dump(), "code": code})
    db.add(c)
    db.commit()
    db.refresh(c)
    return coupon_out(db, c)


@router.patch("/coupons/{coupon_id}", response_model=CouponOut, summary="Edit any field, incl. pause/resume via {active: false|true}")
def patch_coupon(coupon_id: uuid.UUID, body: CouponPatch, db: Session = Depends(get_db)) -> CouponOut:
    c = db.get(Coupon, coupon_id)
    if not c:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Coupon not found")
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    return coupon_out(db, c)
