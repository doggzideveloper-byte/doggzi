import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

Scope = Literal["services", "marketplace", "bundle", "all"]
RequestScope = Literal["services", "marketplace", "bundle"]
Reason = Literal["not_found", "not_active", "expired", "min_order", "scope_mismatch", "limit_reached", "first_order_only"]


class ValidateIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    scope: RequestScope
    subtotal_paise: int = Field(ge=0)


class ValidateOut(BaseModel):
    valid: bool
    reason: Reason | None = None
    message: str | None = None
    discount_paise: int = 0


class RedeemIn(ValidateIn):
    user_id: uuid.UUID
    order_ref: str = Field(min_length=1, max_length=80)


class RedeemOut(BaseModel):
    discount_paise: int
    coupon_id: uuid.UUID


class CouponIn(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    type: Literal["percent", "flat"]
    value: int = Field(gt=0)
    max_discount_paise: int | None = Field(default=None, gt=0)
    min_order_paise: int = Field(default=0, ge=0)
    scope: Scope = "all"
    first_order_only: bool = False
    total_limit: int | None = Field(default=None, gt=0)
    per_user_limit: int | None = Field(default=1, gt=0)
    valid_from: datetime
    valid_to: datetime
    active: bool = True


class CouponPatch(BaseModel):
    type: Literal["percent", "flat"] | None = None
    value: int | None = Field(default=None, gt=0)
    max_discount_paise: int | None = None
    min_order_paise: int | None = Field(default=None, ge=0)
    scope: Scope | None = None
    first_order_only: bool | None = None
    total_limit: int | None = None
    per_user_limit: int | None = None
    valid_from: datetime | None = None
    valid_to: datetime | None = None
    active: bool | None = None


class CouponOut(BaseModel):
    id: uuid.UUID
    code: str
    type: Literal["percent", "flat"]
    value: int
    max_discount_paise: int | None
    min_order_paise: int
    scope: Scope
    first_order_only: bool
    total_limit: int | None
    per_user_limit: int | None
    valid_from: datetime
    valid_to: datetime
    active: bool
    created_at: datetime
    updated_at: datetime
    redeemed_count: int
    redeemed_total_paise: int
