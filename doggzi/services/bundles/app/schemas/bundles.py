import re
import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Vertical = Literal["fresh_food", "grooming", "accessory"]


class AddressIn(BaseModel):
    label: str | None = Field(default=None, max_length=40)
    line1: str = Field(min_length=1, max_length=120)
    line2: str | None = Field(default=None, max_length=120)
    landmark: str | None = Field(default=None, max_length=120)
    city: str = Field(min_length=1, max_length=60)
    pincode: str
    lat: float | None = Field(default=None, ge=-90, le=90)
    lng: float | None = Field(default=None, ge=-180, le=180)

    @field_validator("pincode")
    @classmethod
    def _pin(cls, v: str) -> str:
        if not re.fullmatch(r"\d{6}", v):
            raise ValueError("6-digit pincode")
        return v


class BundleItemOut(BaseModel):
    id: uuid.UUID
    vertical: Vertical
    label: str
    qty: int
    value_paise: int | None


class BundleOut(BaseModel):
    id: uuid.UUID
    name: str
    price_paise: int
    value_paise: int
    end_at: datetime
    items: list[BundleItemOut]


class BundleAdminOut(BundleOut):
    """The admin list/edit view also needs the fields a shopper never sees."""

    start_at: datetime
    daily_cap: int | None
    active: bool


class BundleItemIn(BaseModel):
    vertical: Vertical
    ref: str | None = Field(default=None, max_length=80)
    qty: int = Field(default=1, ge=1, le=20)
    label: str = Field(min_length=1, max_length=120)
    value_paise: int | None = Field(default=None, ge=0)
    sort_order: int = 0


class BundleIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    price_paise: int = Field(gt=0)
    start_at: datetime
    end_at: datetime
    daily_cap: int | None = Field(default=None, gt=0)
    active: bool = True
    items: list[BundleItemIn] = Field(min_length=1, max_length=20)


class BundlePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    price_paise: int | None = Field(default=None, gt=0)
    start_at: datetime | None = None
    end_at: datetime | None = None
    daily_cap: int | None = None
    active: bool | None = None
    items: list[BundleItemIn] | None = None


class OrderIn(BaseModel):
    pet_id: uuid.UUID
    pet_snapshot: dict = Field(description="{name, type, breed} for display on the provider/vendor's card")
    address: AddressIn
    grooming_slot_id: uuid.UUID
    accessory_bundle_item_id: uuid.UUID | None = None
    coupon_code: str | None = Field(default=None, max_length=32)
    customer_phone: str | None = None


class SubOrderOut(BaseModel):
    id: uuid.UUID
    vertical: Vertical
    status: str
    note: str | None


class OrderOut(BaseModel):
    id: uuid.UUID
    bundle_id: uuid.UUID
    status: str
    total_paise: int
    discount_paise: int
    coupon_code: str | None
    created_at: datetime
    sub_orders: list[SubOrderOut]


class SubOrderPatch(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=300)
