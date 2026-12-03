"""The Christmas Bundle (and any future seasonal bundle): price/contents/dates/daily cap/on-off,
and the resulting bundle orders — especially the fresh-food legs (no kitchen backend exists, so
ops dispatches those by phone/WhatsApp) and any failed grooming/accessory leg that needs a manual
fix. ADMIN only."""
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

router = APIRouter(prefix="/bundles", tags=["bundles"])
Vertical = Literal["fresh_food", "grooming", "accessory"]


@router.get("", summary="All bundles with their items and today's usage")
def list_bundles(_: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream)) -> list[dict]:
    return up.get("bundles", "/bundles")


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


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a bundle with its fresh-food/grooming/accessory items")
def add_bundle(body: BundleIn, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.post("bundles", "/bundles", body.model_dump(mode="json"))
    record(db, who, "Bundles", f"Added bundle {r['name']}", target=r["name"], after=f"₹{r['price_paise'] / 100:.0f}")
    return r


class BundlePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    price_paise: int | None = Field(default=None, gt=0)
    start_at: datetime | None = None
    end_at: datetime | None = None
    daily_cap: int | None = None
    active: bool | None = None
    items: list[BundleItemIn] | None = None


@router.patch("/{bundle_id}", summary="Edit price/dates/daily cap, switch on/off, or replace all items")
def patch_bundle(bundle_id: uuid.UUID, body: BundlePatch, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.patch("bundles", f"/bundles/{bundle_id}", body.model_dump(exclude_unset=True, mode="json"))
    if body.active is not None:
        record(db, who, "Bundles", f"{'Turned on' if body.active else 'Turned off'} {r['name']}", target=r["name"])
    else:
        record(db, who, "Bundles", f"Edited {r['name']}", target=r["name"])
    return r


@router.get("/orders", summary="Bundle orders, newest first — fresh-food legs here need manual dispatch; failed legs need a manual fix")
def list_orders(_: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream)) -> list[dict]:
    return up.get("bundles", "/orders")


class SubOrderPatch(BaseModel):
    status: str
    note: str | None = Field(default=None, max_length=300)


@router.patch("/sub-orders/{sub_order_id}", summary="Advance a fresh-food leg's status, or record a manual fix note on a failed leg")
def patch_sub_order(sub_order_id: uuid.UUID, body: SubOrderPatch, who: Staff = Depends(admin_only), up: Upstream = Depends(get_upstream), db: Session = Depends(get_db)) -> dict:
    r = up.patch("bundles", f"/sub-orders/{sub_order_id}", body.model_dump())
    record(db, who, "Bundles", f"Set a bundle sub-order to {body.status}", target=str(sub_order_id), after=body.status)
    return r
