"""Admin panel back office for seasonal bundles (service-to-service only). services/admin is the
only caller: it checks the console ADMIN role and writes the audit log. These routes trust
X-Internal-Token and are never reachable through the gateway (/internal/ is blocked)."""
import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.security import internal_only
from ...core.time import utcnow
from ...db import get_db
from ...models import SUB_STATUSES_FRESH_FOOD, SUB_STATUSES_LINKED, Bundle, BundleItem, BundleOrder, BundleSubOrder
from ...schemas.bundles import BundleAdminOut, BundleIn, BundlePatch, OrderOut, SubOrderPatch
from .logic import bundle_admin_out, order_out

router = APIRouter(prefix="/internal/admin", tags=["internal: admin"], dependencies=[Depends(internal_only)])


def _replace_items(db: Session, bundle: Bundle, items_in) -> None:
    for existing in list(bundle.items):
        db.delete(existing)
    db.flush()
    for i in items_in:
        db.add(BundleItem(bundle_id=bundle.id, vertical=i.vertical, ref=i.ref, qty=i.qty, label=i.label, value_paise=i.value_paise, sort_order=i.sort_order))


@router.get("/bundles", response_model=list[BundleAdminOut], summary="All bundles (for the admin list view)")
def list_bundles(db: Session = Depends(get_db)) -> list[BundleAdminOut]:
    rows = db.scalars(select(Bundle).order_by(Bundle.created_at.desc())).all()
    return [bundle_admin_out(b) for b in rows]


@router.post("/bundles", response_model=BundleAdminOut, status_code=status.HTTP_201_CREATED, summary="Create a bundle with its items")
def create_bundle(body: BundleIn, db: Session = Depends(get_db)) -> BundleAdminOut:
    b = Bundle(name=body.name, price_paise=body.price_paise, start_at=body.start_at, end_at=body.end_at, daily_cap=body.daily_cap, active=body.active)
    db.add(b)
    db.flush()
    _replace_items(db, b, body.items)
    db.commit()
    db.refresh(b)
    return bundle_admin_out(b)


@router.patch("/bundles/{bundle_id}", response_model=BundleAdminOut, summary="Edit price/dates/daily cap/on-off, optionally replacing all items")
def patch_bundle(bundle_id: uuid.UUID, body: BundlePatch, db: Session = Depends(get_db)) -> BundleAdminOut:
    b = db.get(Bundle, bundle_id)
    if not b:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Bundle not found")
    for field in ("name", "price_paise", "start_at", "end_at", "daily_cap", "active"):
        value = getattr(body, field)
        if value is not None:
            setattr(b, field, value)
    if body.items is not None:
        _replace_items(db, b, body.items)
    db.commit()
    db.refresh(b)
    return bundle_admin_out(b)


@router.get("/orders", response_model=list[OrderOut], summary="Bundle orders, newest first — fresh-food legs here need manual dispatch; failed legs need a manual fix")
def list_orders(db: Session = Depends(get_db)) -> list[OrderOut]:
    rows = db.scalars(select(BundleOrder).order_by(BundleOrder.created_at.desc()).limit(200)).all()
    return [order_out(o) for o in rows]


@router.patch("/sub-orders/{sub_order_id}", response_model=OrderOut, summary="Advance a fresh-food leg's status, or record a manual fix note on a failed leg")
def patch_sub_order(sub_order_id: uuid.UUID, body: SubOrderPatch, db: Session = Depends(get_db)) -> OrderOut:
    sub = db.get(BundleSubOrder, sub_order_id)
    if not sub:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sub-order not found")
    legal = SUB_STATUSES_FRESH_FOOD if sub.vertical == "fresh_food" else SUB_STATUSES_LINKED
    if body.status not in legal:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"'{body.status}' isn't a valid status for a {sub.vertical} leg")
    sub.status = body.status
    if body.note is not None:
        sub.note = body.note
    sub.updated_at = utcnow()
    db.commit()
    order = db.get(BundleOrder, sub.bundle_order_id)
    db.refresh(order)
    return order_out(order)
