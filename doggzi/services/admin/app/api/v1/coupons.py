"""Coupon codes shared by Services, Marketplace and the Christmas Bundle checkouts (ADMIN only)."""
import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.access import Staff, admin_only
from ...core.audit import record
from ...core.upstream import Upstream, get_upstream
from ...db import get_db

router = APIRouter(prefix="/coupons", tags=["coupons"])


@router.get("", summary="All coupons, with redemption usage stats")
def list_coupons(_: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream)) -> list[dict]:
    return up.get("coupons", "/coupons")


class CouponIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    type: Literal["percent", "flat"]
    value: int = Field(gt=0)
    max_discount_paise: int | None = Field(default=None, gt=0)
    min_order_paise: int = Field(default=0, ge=0)
    scope: Literal["services", "marketplace", "bundle", "all"] = "all"
    first_order_only: bool = False
    total_limit: int | None = Field(default=None, gt=0)
    per_user_limit: int | None = Field(default=1, gt=0)
    valid_from: datetime
    valid_to: datetime
    active: bool = True


@router.post("", status_code=status.HTTP_201_CREATED, summary="+ Add coupon")
def add_coupon(body: CouponIn, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.post("coupons", "/coupons", body.model_dump(mode="json"))
    record(db, who, "Coupons", f"Added coupon {r['code']}", target=r["code"], after=f"{body.type} {body.value}")
    return r


class CouponPatch(BaseModel):
    type: Literal["percent", "flat"] | None = None
    value: int | None = Field(default=None, gt=0)
    max_discount_paise: int | None = None
    min_order_paise: int | None = Field(default=None, ge=0)
    scope: Literal["services", "marketplace", "bundle", "all"] | None = None
    first_order_only: bool | None = None
    total_limit: int | None = None
    per_user_limit: int | None = None
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    active: bool | None = None


@router.patch("/{coupon_id}", summary="Edit any field; {active: false} is how to pause a coupon")
def patch_coupon(coupon_id: uuid.UUID, body: CouponPatch, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.patch("coupons", f"/coupons/{coupon_id}", body.model_dump(exclude_unset=True, mode="json"))
    if body.active is not None:
        record(db, who, "Coupons", f"{'Resumed' if body.active else 'Paused'} coupon {r['code']}", target=r["code"])
    else:
        record(db, who, "Coupons", f"Edited coupon {r['code']}", target=r["code"])
    return r
